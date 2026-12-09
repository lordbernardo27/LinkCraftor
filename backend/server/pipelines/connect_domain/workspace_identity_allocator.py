"""F20.2 ? Read-only workspace identity candidate selection.

This module does not reserve identities or provide concurrency safety.
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import json
import re


class WorkspaceIdentityConflict(ValueError):
    pass


def _canonical_domain(value: str) -> str:
    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.coordinator import (
        _normalize_domain,
    )
    return _normalize_domain(value)


def _legacy_id(domain: str) -> str:
    slug = re.sub(
        r"[^a-z0-9]+", "_", domain.lower()
    ).strip("_")
    return "ws_" + slug


def _records(root: Path):
    paths = [
        *sorted((root / "workspaces").glob(
            "*/workspace_profile.json"
        )),
        *sorted((root / "workspaces").glob(
            "*/workspace_identity_claim.json"
        )),
        *sorted(root.glob("workspace_ws_*.json")),
        *sorted((root / "live_domains").glob(
            "live_domain_ws_*.json"
        )),
    ]

    for path in paths:
        try:
            value = json.loads(
                path.read_text(encoding="utf-8-sig")
            )
        except (OSError, ValueError, UnicodeError) as exc:
            raise WorkspaceIdentityConflict(
                "Unreadable identity record"
            ) from exc

        if not isinstance(value, dict):
            raise WorkspaceIdentityConflict(
                "Invalid identity record"
            )

        ws = value.get("workspace_id")
        domain = value.get("domain")

        if not isinstance(ws, str) or not re.fullmatch(
            r"ws_[a-z0-9_]+", ws
        ):
            raise WorkspaceIdentityConflict(
                "Invalid stored workspace ID"
            )

        try:
            domain = _canonical_domain(domain)
        except Exception as exc:
            raise WorkspaceIdentityConflict(
                "Invalid stored domain"
            ) from exc

        if path.name in (
            "workspace_profile.json",
            "workspace_identity_claim.json",
        ):
            expected = path.parent.name
        elif path.name.startswith("live_domain_"):
            expected = path.stem[len("live_domain_"):]
        else:
            expected = path.stem[len("workspace_"):]

        if ws != expected:
            raise WorkspaceIdentityConflict(
                "Stored workspace ID/path mismatch"
            )

        yield ws, domain


def select_workspace_id(
    domain: str,
    data_root: Path,
) -> str:
    """Select an ID; caller must separately lock and reserve it."""
    domain = _canonical_domain(domain)
    root = Path(data_root)

    owners = {}
    domain_ids = set()

    for ws, owner in _records(root):
        if owner == domain:
            require_legacy_workspace_not_tenant_owned_v1(
                workspace_id=ws,
                data_root=root,
            )
        previous = owners.setdefault(ws, owner)

        if previous != owner:
            raise WorkspaceIdentityConflict(
                "Conflicting workspace ownership"
            )

        if owner == domain:
            domain_ids.add(ws)

    if len(domain_ids) > 1:
        # A3.2_9_7_14_11_CANONICAL_PROFILE_REPAIR
        # Historical records cannot override one established
        # workspace profile. Other authoritative claims still
        # cause an identity conflict.
        profiles = [
            ws for ws in sorted(domain_ids)
            if (root / "workspaces" / ws /
                "workspace_profile.json").is_file()
        ]

        if len(profiles) == 1:
            canonical = profiles[0]
            historical = domain_ids - {canonical}

            competing_authority = any(
                (root / "workspaces" / ws /
                 "workspace_identity_claim.json").exists()
                or
                (root / "live_domains" /
                 f"live_domain_{ws}.json").exists()
                for ws in historical
            )

            if not competing_authority:
                return canonical

        raise WorkspaceIdentityConflict(
            "Domain has multiple existing workspace IDs"
        )

    if domain_ids:
        return next(iter(domain_ids))

    legacy = _legacy_id(domain)
    digest = sha256(domain.encode("utf-8")).hexdigest()

    candidates = [
        legacy,
        "ws_" + digest,
    ]

    for candidate in candidates:
        owner = owners.get(candidate)

        if owner is not None:
            continue

        if (root / "workspaces" / candidate).exists():
            continue

        if (root / f"workspace_{candidate}.json").exists():
            continue

        if (
            root / "live_domains"
            / f"live_domain_{candidate}.json"
        ).exists():
            continue

        if len(candidate) <= 256:
            return candidate

    raise WorkspaceIdentityConflict(
        "No unoccupied workspace ID candidate"
    )


def build_tenant_workspace_identity_v1(
    *,
    tenant_id: str,
    domain: str,
) -> str:
    """Derive a stable workspace identity from tenant and domain.

    Identity derivation is not customer authentication.
    The tenant identity must originate from the trusted
    customer authorization boundary.
    """

    import hashlib
    import json

    if (
        not isinstance(tenant_id, str)
        or not tenant_id
        or tenant_id != tenant_id.strip()
        or len(tenant_id) > 512
        or any(
            ord(character) < 32
            or ord(character) == 127
            for character in tenant_id
        )
    ):
        raise WorkspaceIdentityConflict(
            "Invalid canonical tenant identity"
        )

    canonical_domain = _canonical_domain(domain)

    if not canonical_domain:
        raise WorkspaceIdentityConflict(
            "Invalid canonical domain"
        )

    identity = {
        "version": "tenant_workspace_identity_v1",
        "tenant_id": tenant_id,
        "domain": canonical_domain,
    }

    encoded = json.dumps(
        identity,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")

    return (
        "ws_tenant_"
        + hashlib.sha256(encoded).hexdigest()
    )


def require_legacy_workspace_not_tenant_owned_v1(
    *,
    workspace_id: str,
    data_root: Path,
) -> None:
    """Prevent the legacy domain-only pathway from reusing
    tenant-scoped private workspaces.
    """

    import json

    if workspace_id.startswith("ws_tenant_"):
        raise WorkspaceIdentityConflict(
            "Tenant workspace requires customer authorization"
        )

    root = Path(data_root)

    directory = root / "workspaces" / workspace_id

    for name in (
        "workspace_identity_claim.json",
        "workspace_profile.json",
    ):

        path = directory / name

        if not path.exists():
            continue

        try:

            document = json.loads(
                path.read_text(encoding="utf-8-sig")
            )

        except (OSError, ValueError) as exc:

            raise WorkspaceIdentityConflict(
                "Workspace ownership evidence unavailable"
            ) from exc

        if not isinstance(document, dict):

            raise WorkspaceIdentityConflict(
                "Invalid workspace ownership evidence"
            )

        if (
            "tenant_id" in document
            or document.get("ownership_scope")
                == "tenant"
        ):

            raise WorkspaceIdentityConflict(
                "Tenant workspace requires customer authorization"
            )

"""F20.2 ? Atomic local workspace identity reservation.

Shared-filesystem implementation. Production wiring is separate.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import os

from backend.server.pipelines.connect_domain.workspace_identity_allocator import (
    select_workspace_id,
    _canonical_domain,
    _legacy_id,
    _records,
    WorkspaceIdentityConflict,
)
from backend.server.pipelines.connect_domain.workspace_identity_lock import (
    workspace_identity_lock,
)


def reserve_workspace_identity(
    domain: str,
    data_root: Path,
    *,
    expected_workspace_id: str | None = None,
) -> str:
    """Select and reserve a workspace ID under one identity lock."""

    root = Path(data_root)
    canonical = _canonical_domain(domain)

    with workspace_identity_lock(root):
        workspace_id = select_workspace_id(canonical, root)

        if (
            expected_workspace_id is not None
            and expected_workspace_id != workspace_id
        ):
            raise WorkspaceIdentityConflict(
                "Supplied workspace ID differs from "
                "the canonical domain identity"
            )

        # Fail closed if an unowned legacy directory may
        # represent an interrupted reservation.
        legacy_id = _legacy_id(canonical)
        legacy_dir = root / "workspaces" / legacy_id

        if workspace_id != legacy_id and legacy_dir.exists():
            records = list(_records(root))
            legacy_owned = any(
                ws == legacy_id for ws, owner in records
            )
            domain_owned = any(
                owner == canonical for ws, owner in records
            )

            if not legacy_owned and not domain_owned:
                raise WorkspaceIdentityConflict(
                    "Unresolved workspace identity directory; "
                    "reconciliation required before reservation"
                )

        owners = {
            ws: owner
            for ws, owner in _records(root)
            if ws == workspace_id
        }

        if workspace_id in owners:
            if owners[workspace_id] != canonical:
                raise WorkspaceIdentityConflict(
                    "Existing workspace belongs to another domain"
                )
            return workspace_id

        directory = root / "workspaces" / workspace_id

        # Exclusive directory creation is the initial filesystem claim.
        try:
            directory.mkdir(parents=True, exist_ok=False)
        except FileExistsError as exc:
            raise WorkspaceIdentityConflict(
                "Workspace reservation directory already exists"
            ) from exc

        profile_path = directory / "workspace_identity_claim.json"
        temporary = directory / ".workspace_identity_claim.reserving"

        now = datetime.now(timezone.utc).isoformat()

        profile = {
            "schema_version": "workspace_identity_claim_v1",
            "workspace_id": workspace_id,
            "domain": canonical,
            "claimed_at": now,
        }

        try:
            with temporary.open(
                "x", encoding="utf-8"
            ) as handle:
                json.dump(
                    profile,
                    handle,
                    ensure_ascii=False,
                    indent=2,
                )
                handle.flush()
                os.fsync(handle.fileno())

            os.replace(temporary, profile_path)

        except Exception:
            # Leave the directory occupied on failure.
            # An incomplete claim must not be silently reused.
            raise

        return workspace_id


def reserve_tenant_workspace_identity_v1(
    *,
    tenant_id: str,
    domain: str,
    data_root: Path,
    expected_workspace_id: str | None = None,
) -> str:
    """Internal tenant-aware identity reservation.

    The caller must already have established authoritative
    tenant permission. This function does not authenticate
    the caller or authorize customer access.

    No legacy workspace is automatically adopted.
    """

    import json
    import os

    from pathlib import Path
    from datetime import datetime, timezone

    from backend.server.pipelines.connect_domain.workspace_identity_allocator import (
        build_tenant_workspace_identity_v1,
        _canonical_domain,
        WorkspaceIdentityConflict,
    )

    from backend.server.pipelines.connect_domain.workspace_identity_lock import (
        workspace_identity_lock,
    )

    canonical = _canonical_domain(domain)

    workspace_id = build_tenant_workspace_identity_v1(
        tenant_id=tenant_id,
        domain=canonical,
    )

    if (
        expected_workspace_id is not None
        and expected_workspace_id != workspace_id
    ):

        raise WorkspaceIdentityConflict(
            "Supplied workspace ID differs from tenant identity"
        )

    root = Path(data_root).resolve()

    workspace_root = (
        root / "workspaces"
    ).resolve()

    directory = workspace_root / workspace_id

    claim_path = (
        directory / "workspace_identity_claim.json"
    )

    profile_path = (
        directory / "workspace_profile.json"
    )

    def require_owner(document):

        if (
            not isinstance(document, dict)
            or document.get("workspace_id")
                != workspace_id
            or document.get("tenant_id")
                != tenant_id
            or document.get("domain")
                != canonical
            or document.get("ownership_scope")
                != "tenant"
        ):

            raise WorkspaceIdentityConflict(
                "Persisted tenant workspace ownership mismatch"
            )

    def read_document(path):

        try:

            return json.loads(
                path.read_text(encoding="utf-8-sig")
            )

        except (OSError, ValueError) as exc:

            raise WorkspaceIdentityConflict(
                "Tenant ownership evidence unavailable"
            ) from exc

    with workspace_identity_lock(root):

        if (
            directory.is_symlink()
            or directory.resolve().parent
                != workspace_root
        ):

            raise WorkspaceIdentityConflict(
                "Unsafe tenant workspace directory"
            )

        if directory.exists():

            if (
                not directory.is_dir()
                or not claim_path.is_file()
                or claim_path.is_symlink()
            ):

                raise WorkspaceIdentityConflict(
                    "Unresolved tenant workspace reservation"
                )

            claim = read_document(claim_path)

            require_owner(claim)

            if claim.get("schema_version") != (
                "workspace_identity_claim_v1"
            ):

                raise WorkspaceIdentityConflict(
                    "Unsupported tenant ownership claim"
                )

            if profile_path.exists():

                if profile_path.is_symlink():

                    raise WorkspaceIdentityConflict(
                        "Unsafe tenant workspace profile"
                    )

                require_owner(
                    read_document(profile_path)
                )

            return workspace_id

        # Never reuse a legacy or independently occupied
        # workspace identity.

        if (
            (root / f"workspace_{workspace_id}.json").exists()
            or (
                root / "live_domains"
                / f"live_domain_{workspace_id}.json"
            ).exists()
        ):

            raise WorkspaceIdentityConflict(
                "Tenant workspace identity already occupied"
            )

        try:

            directory.mkdir(
                parents=True,
                exist_ok=False,
            )

        except FileExistsError as exc:

            raise WorkspaceIdentityConflict(
                "Tenant workspace reservation conflict"
            ) from exc

        temporary = (
            directory
            / ".workspace_identity_claim.reserving"
        )

        document = {
            "schema_version":
                "workspace_identity_claim_v1",
            "ownership_scope": "tenant",
            "identity_version":
                "tenant_workspace_identity_v1",
            "workspace_id": workspace_id,
            "tenant_id": tenant_id,
            "domain": canonical,
            "claimed_at":
                datetime.now(timezone.utc).isoformat(),
        }

        try:

            with temporary.open(
                "x",
                encoding="utf-8",
            ) as handle:

                json.dump(
                    document,
                    handle,
                    ensure_ascii=False,
                    sort_keys=True,
                    indent=2,
                )

                handle.flush()

                os.fsync(handle.fileno())

            os.replace(
                temporary,
                claim_path,
            )

            require_owner(
                read_document(claim_path)
            )

        except Exception:

            # Preserve incomplete reservations for
            # explicit reconciliation. Never adopt them
            # silently or assign them to another tenant.

            raise

        return workspace_id

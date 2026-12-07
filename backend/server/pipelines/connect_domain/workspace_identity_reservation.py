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

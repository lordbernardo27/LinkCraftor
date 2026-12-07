"""F20.4 ? Read-only canonical workspace ownership boundary."""

from pathlib import Path

from backend.server.pipelines.connect_domain.workspace_identity_allocator import (
    WorkspaceIdentityConflict,
    _canonical_domain,
    _records,
    select_workspace_id,
)
from backend.server.pipelines.connect_domain.workspace_identity_lock import (
    workspace_identity_lock,
)


def require_workspace_identity_owner(
    workspace_id: str,
    domain: str,
    data_root: Path,
) -> str:
    root = Path(data_root)

    try:
        canonical = _canonical_domain(domain)
    except Exception as exc:
        raise WorkspaceIdentityConflict(
            "Invalid workspace ownership domain"
        ) from exc

    if not isinstance(workspace_id, str) or not workspace_id:
        raise WorkspaceIdentityConflict(
            "Missing workspace identity"
        )

    with workspace_identity_lock(root):
        selected = select_workspace_id(canonical, root)

        if selected != workspace_id:
            raise WorkspaceIdentityConflict(
                "Workspace ID/domain ownership mismatch"
            )

        if not any(
            ws == workspace_id and owner == canonical
            for ws, owner in _records(root)
        ):
            raise WorkspaceIdentityConflict(
                "Workspace has no established ownership record"
            )

    return canonical

"""Internal authorized read-only recovery composition.

The trusted service layer supplies authorization, the existing
workflow repository, and the canonical job-store configuration.
No submission or worker activation occurs here.
"""

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from .submission_recovery_authorized import (
    inspect_authorized_connect_domain_recovery,
)
from .submission_recovery_job_reader import (
    load_verified_jobs_snapshot,
)


def inspect_connect_domain_persisted_recovery(
    *,
    workflow_id: str,
    workspace_id: str,
    mappings: tuple[Any, ...],
    execution_key_builder: Callable[..., str],
    workflow_repository: Any,
    workflow_not_found_error: type[Exception],
    canonical_jobs_reader: Callable[[], Mapping[str, Any]],
    canonical_jobs_path: Path,
    authorize_workspace: Callable[[str], bool],
) -> Any:
    """Authorize first; then inspect verified persisted evidence."""

    def verified_reader() -> Mapping[str, Any]:
        return load_verified_jobs_snapshot(
            store_path=canonical_jobs_path,
            canonical_reader=canonical_jobs_reader,
        )

    return inspect_authorized_connect_domain_recovery(
        workflow_id=workflow_id,
        workspace_id=workspace_id,
        mappings=mappings,
        execution_key_builder=execution_key_builder,
        workflow_repository=workflow_repository,
        workflow_not_found_error=workflow_not_found_error,
        jobs_reader=verified_reader,
        authorize_workspace=authorize_workspace,
    )

"""Fail-closed internal boundary for Connect Domain recovery.

Authorization is supplied by the existing trusted service layer.
This module does not create an endpoint or grant workspace access.
"""

from collections.abc import Callable, Mapping
from typing import Any

from .submission_recovery_integration import (
    inspect_connect_domain_recovery,
)


def inspect_authorized_connect_domain_recovery(
    *,
    workflow_id: str,
    workspace_id: str,
    mappings: tuple[Any, ...],
    execution_key_builder: Callable[..., str],
    workflow_repository: Any,
    workflow_not_found_error: type[Exception],
    jobs_reader: Callable[[], Mapping[str, Any]],
    authorize_workspace: Callable[[str], bool],
) -> Any:
    """Authorize first, then inspect read-only evidence."""

    if (
        not isinstance(workspace_id, str)
        or not workspace_id.strip()
        or workspace_id != workspace_id.strip()
    ):
        raise ValueError("Canonical workspace_id required")

    if not callable(authorize_workspace):
        raise PermissionError(
            "Trusted workspace authorization is required"
        )

    # Only explicit True grants access. False, None, missing
    # authorization, and exceptions never reach either reader.
    permitted = authorize_workspace(workspace_id)

    if permitted is not True:
        raise PermissionError(
            "Workspace recovery inspection is not authorized"
        )

    return inspect_connect_domain_recovery(
        workflow_id=workflow_id,
        workspace_id=workspace_id,
        mappings=mappings,
        execution_key_builder=execution_key_builder,
        workflow_repository=workflow_repository,
        workflow_not_found_error=workflow_not_found_error,
        jobs_reader=jobs_reader,
    )

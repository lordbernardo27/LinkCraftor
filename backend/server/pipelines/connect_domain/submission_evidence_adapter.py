"""Internal read-only Connect Domain submission evidence adapter.

The caller supplies existing canonical read authorities and trusted
expected job contracts. No endpoint, retry, submission or mutation.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from backend.server.pipelines.connect_domain.submission_evidence import (
    SubmissionEvidenceResult,
    classify_submission_evidence,
)


def inspect_persisted_submission(
    *,
    workflow_id: str,
    workspace_id: str,
    workflow_repository: Any,
    jobs_reader: Callable[[], Mapping[str, Any]],
    expected_jobs_by_stage: Mapping[str, Mapping[str, Any]],
    workflow_not_found_error: type[Exception],
) -> SubmissionEvidenceResult:
    """Read persisted evidence; classify without changing runtime state."""

    if not isinstance(workflow_id, str) or not workflow_id.strip():
        raise ValueError("Canonical workflow_id is required")
    if not isinstance(workspace_id, str) or not workspace_id.strip():
        raise ValueError("Canonical workspace_id is required")
    if not callable(jobs_reader):
        raise TypeError("jobs_reader must be callable")
    if (
        not isinstance(workflow_not_found_error, type)
        or not issubclass(workflow_not_found_error, Exception)
    ):
        raise TypeError("A precise workflow not-found exception is required")

    load = getattr(workflow_repository, "load_workflow_record", None)
    if not callable(load):
        raise TypeError("Canonical workflow reader is required")

    workflow_present = False
    workflow_workspace_id = None

    try:
        record = load(workflow_id)
    except workflow_not_found_error:
        record = None

    if record is not None:
        workflow = getattr(record, "workflow", None)
        if workflow is None:
            raise ValueError("Workflow record is malformed")

        if getattr(workflow, "workflow_id", None) != workflow_id:
            raise ValueError("Persisted workflow identity mismatch")

        workflow_workspace_id = getattr(
            workflow, "workspace_id", None
        )
        if workflow_workspace_id != workspace_id:
            raise ValueError("Persisted workflow workspace mismatch")

        workflow_present = True

    jobs = jobs_reader()

    if not isinstance(jobs, Mapping):
        raise TypeError("Canonical job reader returned invalid data")

    return classify_submission_evidence(
        workflow_present=workflow_present,
        workflow_workspace_id=workflow_workspace_id,
        workspace_id=workspace_id,
        expected_jobs_by_stage=expected_jobs_by_stage,
        jobs=jobs,
    )

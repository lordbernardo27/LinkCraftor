"""
C09-W4: canonical execution evidence to Execution Metrics adapter.

No job claiming, worker execution, persistence or metric emission authority.
"""
from __future__ import annotations

from backend.server.runtime.execution_engine.execution_evidence_state_handoff import (
    ObservabilityHandoff,
)
from backend.server.runtime.observability.execution_metrics import (
    ExecutionMetricSnapshot,
)


class ExecutionEvidenceMetricAdapterError(ValueError):
    pass


def build_execution_metric_snapshot_from_handoff_v1(
    *,
    handoff: ObservabilityHandoff,
    allowed_job_ids: frozenset[str],
) -> ExecutionMetricSnapshot:
    if (
        type(allowed_job_ids) is not frozenset
        or not allowed_job_ids
        or any(
            type(job_id) is not str or not job_id.strip()
            for job_id in allowed_job_ids
        )
    ):
        raise ExecutionEvidenceMetricAdapterError(
            "Explicit nonempty authorized job scope required."
        )

    if not isinstance(handoff, ObservabilityHandoff):
        raise ExecutionEvidenceMetricAdapterError(
            "Canonical ObservabilityHandoff required."
        )

    if handoff.observability_required is not True:
        raise ExecutionEvidenceMetricAdapterError(
            "Observability authority is missing."
        )

    if handoff.event_name != "phase6.execution_state_handoff":
        raise ExecutionEvidenceMetricAdapterError(
            "Unexpected execution event."
        )

    job_id = handoff.job_id
    if type(job_id) is not str or job_id not in allowed_job_ids:
        raise ExecutionEvidenceMetricAdapterError(
            "Execution job is outside authorized scope."
        )

    execution_id = handoff.execution_id
    if type(execution_id) is not str or not execution_id.strip():
        raise ExecutionEvidenceMetricAdapterError(
            "Canonical execution ID missing."
        )

    from collections.abc import Mapping
    if not isinstance(handoff.attributes, Mapping):
        raise ExecutionEvidenceMetricAdapterError(
            "Invalid handoff attributes."
        )

    attributes = handoff.attributes
    attempt = attributes.get("attempt_number")
    if type(attempt) is not int or attempt < 1:
        raise ExecutionEvidenceMetricAdapterError(
            "Invalid canonical attempt number."
        )

    state = attributes.get("execution_state")
    if type(state) is not str or not state.strip():
        raise ExecutionEvidenceMetricAdapterError(
            "Canonical execution state missing."
        )
    state = state.strip().upper()

    outcome = attributes.get("outcome")
    if outcome is not None:
        if type(outcome) is not str or not outcome.strip():
            raise ExecutionEvidenceMetricAdapterError(
                "Invalid execution outcome."
            )
        outcome = outcome.strip().upper()

    outcomes = {"SUCCEEDED", "FAILED", "CANCELLED", "SUSPENDED"}
    if outcome is not None and outcome not in outcomes:
        raise ExecutionEvidenceMetricAdapterError(
            "Unsupported execution outcome."
        )

    if outcome is not None and state in outcomes and state != outcome:
        raise ExecutionEvidenceMetricAdapterError(
            "Contradictory execution state and outcome."
        )

    worker_id = attributes.get("worker_id")
    instance_id = attributes.get("worker_instance_id")
    lease_id = attributes.get("lease_id")

    for name, value in (
        ("worker_id", worker_id),
        ("worker_instance_id", instance_id),
        ("lease_id", lease_id),
    ):
        if value is not None and (
            type(value) is not str or not value.strip()
        ):
            raise ExecutionEvidenceMetricAdapterError(
                name + " must be valid string or None."
            )

    return ExecutionMetricSnapshot(
        execution_id=execution_id,
        job_id=job_id,
        attempt_number=attempt,
        workspace_id=None,
        orchestration_id=None,
        worker_id=worker_id,
        worker_instance_id=instance_id,
        lease_id=lease_id,
        state=state,
        duration_ms=None,
        handler_duration_ms=None,
        retry_count=None,
        succeeded=(outcome == "SUCCEEDED") if outcome else None,
        failed=(outcome == "FAILED") if outcome else None,
        cancelled=(outcome == "CANCELLED") if outcome else None,
    )


__all__ = [
    "ExecutionEvidenceMetricAdapterError",
    "build_execution_metric_snapshot_from_handoff_v1",
]

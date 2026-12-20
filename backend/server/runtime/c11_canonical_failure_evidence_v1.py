"""Read-only recovery routing from verified canonical worker terminal results.

This module does not authorize claims, retries, restarts or state mutation.
"""
from __future__ import annotations

from backend.server.orchestration.models import JOB_STATUS_FAILED
from backend.server.runtime.reliability.failure_classification_containment import (
    FailureRetryability,
    RuntimeFailureDomain,
    RuntimeFailureEvidence,
    RuntimeFailureIdentity,
    RuntimeFailureScope,
    RuntimeFailureSeverity,
    evaluate_failure_containment,
)
from backend.server.runtime.reliability.recovery_coordination import RecoveryCoordinationEvidence


def recovery_evidence_from_canonical_worker(*, result=None, error=None) -> RecoveryCoordinationEvidence:
    """Classify observed facts only; avoid inventing execution/fence identities."""
    if result is not None and error is not None:
        raise ValueError("Provide exactly one failure source")
    if result is not None:
        if not isinstance(result, dict) or not (
            result.get("schema_version") == "universal_runtime_worker_result_v1"
            and result.get("worker_status") == "FAILED"
            and result.get("job_claimed") is True
            and result.get("terminal_status") == JOB_STATUS_FAILED
            and result.get("canonical_job_id_preserved") is True
        ):
            raise ValueError("Verified canonical persisted FAILED result required")
        job_id = result.get("job_id")
        if type(job_id) is not str or not job_id.strip():
            raise ValueError("Canonical job identity is required")
        worker_id = result.get("worker_id")
        if worker_id != "universal_runtime_worker_v1":
            raise ValueError("Canonical worker identity mismatch")
        evidence = RuntimeFailureEvidence(
            failure_code="canonical_runtime_dispatch_failed",
            message="Canonical worker reported persisted FAILED terminal job state.",
            domain=RuntimeFailureDomain.HANDLER,
            severity=RuntimeFailureSeverity.ERROR,
            scope=RuntimeFailureScope.JOB,
            retryability=FailureRetryability.UNKNOWN,
            identity=RuntimeFailureIdentity(job_id=job_id, worker_id=worker_id),
            source_component="universal_runtime_worker_v1",
            source_reference=job_id,
        )
    elif isinstance(error, Exception):
        # The poll-loop exception does not prove a job was claimed, nor
        # whether execution, queue, authorization or persistence failed.
        evidence = RuntimeFailureEvidence(
            failure_code="worker_poll_loop_exception_unclassified",
            message="Worker polling loop exited on an unclassified exception.",
            domain=RuntimeFailureDomain.UNKNOWN,
            severity=RuntimeFailureSeverity.ERROR,
            scope=RuntimeFailureScope.WORKER,
            retryability=FailureRetryability.UNKNOWN,
            identity=RuntimeFailureIdentity(worker_id="universal_runtime_worker_v1"),
            source_component="universal_runtime_worker_service",
            source_reference="universal_runtime_worker_v1",
        )
    else:
        raise ValueError("Canonical worker failure evidence required")
    return RecoveryCoordinationEvidence(
        containment_decision=evaluate_failure_containment(evidence),
        source_reference=evidence.source_reference,
    )
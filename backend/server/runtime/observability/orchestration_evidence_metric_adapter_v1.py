"""C09-W5: scoped qualification of canonical orchestration metrics."""
from backend.server.runtime.universal_orchestration.run_identity import (
    UniversalOrchestrationRunIdentity,
)
from backend.server.runtime.observability.orchestration_metrics import (
    OrchestrationMetricSnapshot,
)

class OrchestrationMetricEvidenceError(ValueError):
    pass

def qualify_orchestration_metric_snapshot_v1(
    *,
    identity: UniversalOrchestrationRunIdentity,
    snapshot: OrchestrationMetricSnapshot,
    job_id: str,
    allowed_job_ids: frozenset[str],
) -> OrchestrationMetricSnapshot:
    if type(identity) is not UniversalOrchestrationRunIdentity:
        raise OrchestrationMetricEvidenceError("Canonical run identity required.")

    if not isinstance(snapshot, OrchestrationMetricSnapshot):
        raise OrchestrationMetricEvidenceError("Canonical snapshot required.")

    if (
        type(allowed_job_ids) is not frozenset
        or not allowed_job_ids
        or any(type(x) is not str or not x.strip()
               for x in allowed_job_ids)
    ):
        raise OrchestrationMetricEvidenceError(
            "Explicit valid authorized job scope required."
        )

    if type(job_id) is not str or not job_id.strip():
        raise OrchestrationMetricEvidenceError("Job identity missing.")

    if job_id not in allowed_job_ids:
        raise OrchestrationMetricEvidenceError("Unauthorized job.")

    if job_id not in identity.job_ids:
        raise OrchestrationMetricEvidenceError(
            "Job does not belong to orchestration."
        )

    if snapshot.orchestration_id != identity.orchestration_run_id:
        raise OrchestrationMetricEvidenceError(
            "Orchestration identity mismatch."
        )

    if snapshot.workspace_id != identity.workspace_id:
        raise OrchestrationMetricEvidenceError(
            "Workspace identity mismatch."
        )

    if type(snapshot.state) is not str or not snapshot.state.strip():
        raise OrchestrationMetricEvidenceError(
            "Orchestration state unavailable."
        )

    return snapshot

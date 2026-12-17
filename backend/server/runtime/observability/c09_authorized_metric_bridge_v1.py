"""C09 observation-only W4/W5 emission bridge."""
from backend.server.runtime.observability.execution_metrics import (
    emit_execution_metrics,
)
from backend.server.runtime.observability.orchestration_metrics import (
    emit_orchestration_metrics,
)
from backend.server.runtime.observability.execution_evidence_metric_adapter_v1 import (
    build_execution_metric_snapshot_from_handoff_v1,
)
from backend.server.runtime.observability.orchestration_evidence_metric_adapter_v1 import (
    qualify_orchestration_metric_snapshot_v1,
)

def emit_authorized_execution_metrics_v1(
    *, handoff, allowed_job_ids, sink
):
    snapshot = build_execution_metric_snapshot_from_handoff_v1(
        handoff=handoff,
        allowed_job_ids=allowed_job_ids,
    )
    return emit_execution_metrics(
        snapshot=snapshot,
        sink=sink,
        sink_reference="c09_authorized_metric_bridge_v1",
    )

def emit_authorized_orchestration_metrics_v1(
    *, identity, snapshot, job_id, allowed_job_ids, sink
):
    qualified = qualify_orchestration_metric_snapshot_v1(
        identity=identity,
        snapshot=snapshot,
        job_id=job_id,
        allowed_job_ids=allowed_job_ids,
    )
    return emit_orchestration_metrics(
        snapshot=qualified,
        sink=sink,
        sink_reference="c09_authorized_metric_bridge_v1",
    )

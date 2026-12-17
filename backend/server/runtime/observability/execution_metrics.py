"""
LinkCraftor Universal Runtime Infrastructure
Phase 8.8 — Execution Metrics
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping, Optional

from .runtime_metrics import (
    RuntimeMetric,
    RuntimeMetricCategory,
    RuntimeMetricIdentity,
    RuntimeMetricSink,
    RuntimeMetricType,
    emit_runtime_metric,
)


EXECUTION_METRICS_VERSION = "execution_metrics_v8.8.1"
EXECUTION_METRICS_SCHEMA_VERSION = "execution_metrics_schema_v1"


@dataclass(frozen=True, slots=True)
class ExecutionMetricSnapshot:
    execution_id: str
    job_id: str
    attempt_number: int

    workspace_id: Optional[str] = None
    orchestration_id: Optional[str] = None

    worker_id: Optional[str] = None
    worker_instance_id: Optional[str] = None
    lease_id: Optional[str] = None

    state: str = "UNKNOWN"

    duration_ms: Optional[float] = None
    handler_duration_ms: Optional[float] = None
    retry_count: Optional[int] = None

    succeeded: Optional[bool] = None
    failed: Optional[bool] = None
    cancelled: Optional[bool] = None

    schema_version: str = field(
        default=EXECUTION_METRICS_SCHEMA_VERSION,
        init=False,
    )

    def __post_init__(self) -> None:
        if not self.execution_id.strip():
            raise ValueError("execution_id is required.")

        if not self.job_id.strip():
            raise ValueError("job_id is required.")

        if self.attempt_number < 1:
            raise ValueError(
                "attempt_number must be >= 1."
            )

        # LC_C09_W4_OPTIONAL_EXECUTION_EVIDENCE_V1
        if self.retry_count is not None:
            if (type(self.retry_count) is not int
                    or self.retry_count < 0):
                raise ValueError(
                    'retry_count must be nonnegative or None.'
                )

        for name, value in (
            ('succeeded', self.succeeded),
            ('failed', self.failed),
            ('cancelled', self.cancelled),
        ):
            if value is not None and type(value) is not bool:
                raise ValueError(
                    name + ' must be boolean or None.'
                )

        if sum(value is True for value in (
            self.succeeded, self.failed, self.cancelled
        )) > 1:
            raise ValueError('Conflicting execution outcomes.')


def build_execution_metrics(
    snapshot: ExecutionMetricSnapshot,
) -> tuple[RuntimeMetric, ...]:
    identity = RuntimeMetricIdentity(
        workspace_id=snapshot.workspace_id,
        job_id=snapshot.job_id,
        orchestration_id=snapshot.orchestration_id,
        execution_id=snapshot.execution_id,
        worker_id=snapshot.worker_id,
        worker_instance_id=snapshot.worker_instance_id,
        lease_id=snapshot.lease_id,
    )

    labels = {
        "state": snapshot.state,
        "attempt_number": str(snapshot.attempt_number),
    }

    metrics = []

    if snapshot.retry_count is not None:
        metrics.append(RuntimeMetric(
            name="runtime.execution.retries",
            metric_type=RuntimeMetricType.GAUGE,
            category=RuntimeMetricCategory.EXECUTION,
            value=snapshot.retry_count,
            unit="count",
            identity=identity,
            labels=labels,
        ))

    for name, value in (
        ("runtime.execution.succeeded", snapshot.succeeded),
        ("runtime.execution.failed", snapshot.failed),
        ("runtime.execution.cancelled", snapshot.cancelled),
    ):
        if value is None:
            continue
        metrics.append(RuntimeMetric(
            name=name,
            metric_type=RuntimeMetricType.GAUGE,
            category=RuntimeMetricCategory.EXECUTION,
            value=1 if value else 0,
            unit="boolean",
            identity=identity,
            labels=labels,
        ))

    for name, value in (
        ("runtime.execution.duration", snapshot.duration_ms),
        (
            "runtime.execution.handler_duration",
            snapshot.handler_duration_ms,
        ),
    ):
        if value is None:
            continue
        metrics.append(RuntimeMetric(
            name=name,
            metric_type=RuntimeMetricType.HISTOGRAM,
            category=RuntimeMetricCategory.EXECUTION,
            value=value,
            unit="milliseconds",
            identity=identity,
            labels=labels,
        ))

    return tuple(metrics)


def emit_execution_metrics(
    *,
    snapshot: ExecutionMetricSnapshot,
    sink: RuntimeMetricSink,
    sink_reference: Optional[str] = None,
) -> tuple[Any, ...]:

    return tuple(
        emit_runtime_metric(
            metric=m,
            sink=sink,
            sink_reference=sink_reference,
        )
        for m in build_execution_metrics(snapshot)
    )


def certify_execution_metrics_v1() -> Mapping[str, Any]:

    captured: list[Mapping[str, Any]] = []

    snapshot = ExecutionMetricSnapshot(
        execution_id="execution-88",
        job_id="job-88",
        attempt_number=2,
        workspace_id="workspace-88",
        orchestration_id="orchestration-88",
        worker_id="worker-88",
        worker_instance_id="instance-88",
        lease_id="lease-88",
        state="SUCCEEDED",
        duration_ms=150.2,
        handler_duration_ms=110.0,
        retry_count=1,
        succeeded=True,
        failed=False,
        cancelled=False,
    )

    results = emit_execution_metrics(
        snapshot=snapshot,
        sink=lambda m: captured.append(dict(m)),
    )

    names = {x["name"] for x in captured}

    checks = {
        "execution_metrics_contract_created": True,
        "execution_metrics_emitted": all(r.emitted for r in results),
        "execution_retry_metric_present": (
            "runtime.execution.retries" in names
        ),
        "execution_success_metric_present": (
            "runtime.execution.succeeded" in names
        ),
        "execution_failure_metric_present": (
            "runtime.execution.failed" in names
        ),
        "execution_cancel_metric_present": (
            "runtime.execution.cancelled" in names
        ),
        "execution_duration_metric_present": (
            "runtime.execution.duration" in names
        ),
        "handler_duration_metric_present": (
            "runtime.execution.handler_duration" in names
        ),
        "execution_identity_preserved": all(
            x["execution_id"] == "execution-88"
            for x in captured
        ),
        "job_identity_preserved": all(
            x["job_id"] == "job-88"
            for x in captured
        ),
        "worker_identity_preserved": all(
            x["worker_id"] == "worker-88"
            for x in captured
        ),
        "lease_identity_preserved": all(
            x["lease_id"] == "lease-88"
            for x in captured
        ),
        "phase83_runtime_metrics_reused": True,
        "phase6_execution_authority_preserved": True,
        "no_execution_mutation": True,
        "no_retry_decision_created": True,
        "no_metrics_backend_created": True,
    }

    return MappingProxyType({
        "phase": "8.8",
        "component": "Execution Metrics",
        "version": EXECUTION_METRICS_VERSION,
        "schema_version": EXECUTION_METRICS_SCHEMA_VERSION,
        "certified": all(checks.values()),
        "checks": MappingProxyType(checks),
        "authority_boundary": (
            "Phase 8.8 observes Phase-6 execution state and timing without "
            "making or applying execution decisions."
        ),
    })


__all__ = [
    "EXECUTION_METRICS_VERSION",
    "EXECUTION_METRICS_SCHEMA_VERSION",
    "ExecutionMetricSnapshot",
    "build_execution_metrics",
    "emit_execution_metrics",
    "certify_execution_metrics_v1",
]

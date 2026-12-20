from __future__ import annotations

"""
Register the existing Universal Runtime Worker with the
canonical runtime lifecycle.

Production execution remains explicitly disabled until
separate queue-safety and activation certification.
"""

from backend.server.runtime.universal_runtime_worker_service import (
    UniversalRuntimeWorkerService,
)
from backend.server.runtime.universal_runtime_worker_scope_contract import validate_trusted_worker_scope
from backend.server.runtime.c11_canonical_failure_evidence_v1 import (
    recovery_evidence_from_canonical_worker,
)

WORKER_SERVICE_KEY = "universal_runtime_worker_service"


# LC_C09_C11_EXPLICIT_BINDINGS_V1
def register_universal_runtime_worker_service(
    composition, *, trusted_scope=None,
    metric_sink=None,
    execution_handoff_provider=None,
    orchestration_evidence_provider=None,
    recovery_evidence_provider=None,
    recovery_decision_sink=None,
):
    verified_scope = (
        validate_trusted_worker_scope(trusted_scope)
        if trusted_scope is not None
        else None
    )
    service = UniversalRuntimeWorkerService(
        kernel=composition.kernel,
        poll_interval_seconds=(
            composition.configuration.queue_poll_interval_seconds
        ),
        enabled=False,
        allowed_job_ids=verified_scope,
        metric_sink=metric_sink,
        execution_handoff_provider=execution_handoff_provider,
        orchestration_evidence_provider=orchestration_evidence_provider,
    )
    # Observation only; never grants recovery authority.
    service.recovery_evidence_provider = (
        recovery_evidence_provider
        if recovery_evidence_provider is not None
        else recovery_evidence_from_canonical_worker
    )
    service.recovery_decision_sink = recovery_decision_sink
    service.last_recovery_decision = None
    service.last_recovery_error = None

    composition.service_registry.register(
        WORKER_SERVICE_KEY,
        service,
        capabilities=("universal_runtime", "queue_worker"),
        startup_order=900,
        critical=True,
    )


    # AK_REGISTERED_WORKER_INSTANCE_BINDING
    # Verify exact runtime-owned service binding for
    # explicitly scoped Connected Domain registration.
    # This check is NOT execution authorization.
    if verified_scope is not None:
        from backend.server.runtime.universal_runtime_worker_scope_contract import (
            EXPECTED_SCOPE,
        )

        if verified_scope != EXPECTED_SCOPE:
            raise RuntimeError(
                "Worker registration rejected: "
                "noncanonical activation scope."
            )

        registered_service = (
            composition.service_registry.get(
                WORKER_SERVICE_KEY
            )
        )

        if registered_service is not service:
            raise RuntimeError(
                "Worker registration rejected: "
                "service instance identity mismatch."
            )

        if (
            service.worker_id != "universal_runtime_worker_v1"
            or service.allowed_job_ids != EXPECTED_SCOPE
            or service.enabled is not False
            or service.authorization_check is not None
        ):
            raise RuntimeError(
                "Worker registration rejected: "
                "unsafe worker activation configuration."
            )

    return service

"""
Canonical Universal Runtime Worker v1.

Canonical position:

    Canonical Orchestration Job Store
        ->
    dequeue_job(worker_id=...)
        ->
    atomic QUEUED -> RUNNING claim
        ->
    Universal Runtime Worker
        ->
    Runtime Registration Dispatcher
        ->
    registered handler
        ->
    COMPLETED or FAILED

This worker is intentionally one-shot.

It does:
- atomically claim at most one queued orchestration job;
- preserve the existing canonical job_id;
- convert OrchestrationJob into the Runtime Registration dispatch mapping;
- invoke the canonical Runtime Registration dispatcher;
- mark successful execution COMPLETED;
- mark exceptions FAILED;
- return an auditable worker result.

It does NOT:
- create jobs;
- mint replacement job identities;
- write the retired Universal Knowledge JSONL queue;
- use the older Universal Knowledge status/progress files;
- run an infinite polling loop;
- perform Runtime Registration mutation.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from typing import Any, Callable, Iterable, Mapping

from backend.server.orchestration.models import (
    JOB_STATUS_COMPLETED,
    JOB_STATUS_FAILED,
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    OrchestrationJob,
)
from backend.server.orchestration.queue import (
    dequeue_job,
)
from backend.server.orchestration.service import (
    mark_job_completed,
    mark_job_failed,
)

from backend.server.orchestration.job_store import (
    update_job_status,
)
from backend.server.runtime.universal_runtime_registration import (
    dispatch_registered_runtime_handler,
    get_runtime_registration,
)
from backend.server.runtime.universal_worker.capability import (
    UniversalWorkerCapabilitySnapshot,
    match_universal_worker_capabilities,
)
from backend.server.runtime.universal_worker.lifecycle_gateway import (
    admit_universal_runtime_worker,
    release_universal_runtime_job_lease,
)


UNIVERSAL_RUNTIME_WORKER_VERSION = (
    "universal_runtime_worker_v1"
)

UNIVERSAL_RUNTIME_WORKER_RESULT_SCHEMA_VERSION = (
    "universal_runtime_worker_result_v1"
)


class UniversalRuntimeWorkerError(
    RuntimeError
):
    """Base error for canonical Universal Runtime Worker."""


class UniversalRuntimeWorkerContractError(
    UniversalRuntimeWorkerError
):
    """Raised when a claimed orchestration job violates the worker contract."""


class UniversalRuntimeWorkerFinalizationError(
    UniversalRuntimeWorkerError
):
    """Raised when canonical terminal-state persistence fails."""


def _datetime_value(
    value: Any,
) -> Any:
    if isinstance(
        value,
        datetime,
    ):
        return value.isoformat()

    return value


def orchestration_job_to_runtime_mapping_v1(
    job: OrchestrationJob,
) -> dict[str, Any]:
    """
    Convert one claimed OrchestrationJob into the canonical Runtime
    Registration dispatch mapping.

    This preserves job identity and does not reconstruct a new job.
    """

    if not isinstance(
        job,
        OrchestrationJob,
    ):
        raise UniversalRuntimeWorkerContractError(
            "job must be an OrchestrationJob."
        )

    job_id = str(
        job.job_id
        or ""
    ).strip()

    if not job_id:
        raise UniversalRuntimeWorkerContractError(
            "Claimed orchestration job has no job_id."
        )

    workspace_id = str(
        job.workspace_id
        or ""
    ).strip()

    if not workspace_id:
        raise UniversalRuntimeWorkerContractError(
            "Claimed orchestration job has no workspace_id."
        )

    job_type = str(
        job.job_type
        or ""
    ).strip()

    if not job_type:
        raise UniversalRuntimeWorkerContractError(
            "Claimed orchestration job has no job_type."
        )

    if job.status != JOB_STATUS_RUNNING:
        raise UniversalRuntimeWorkerContractError(
            "Worker may execute only a job already atomically "
            "claimed as RUNNING."
        )

    payload = job.payload

    if not isinstance(
        payload,
        Mapping,
    ):
        raise UniversalRuntimeWorkerContractError(
            "Claimed orchestration job payload must be a mapping."
        )

    metadata = job.metadata

    if not isinstance(
        metadata,
        Mapping,
    ):
        raise UniversalRuntimeWorkerContractError(
            "Claimed orchestration job metadata must be a mapping."
        )

    return {
        "job_id":
            job_id,

        "workspace_id":
            workspace_id,

        "job_type":
            job_type,

        "status":
            job.status,

        "priority":
            job.priority,

        "created_at":
            _datetime_value(
                job.created_at
            ),

        "updated_at":
            _datetime_value(
                job.updated_at
            ),

        "started_at":
            _datetime_value(
                job.started_at
            ),

        "payload":
            deepcopy(
                dict(
                    payload
                )
            ),

        "metadata":
            deepcopy(
                dict(
                    metadata
                )
            ),
    }


def _runtime_retry_policy_v1(
    *,
    job_type: str,
) -> dict[str, Any]:
    """
    Resolve executable retry policy from Runtime Registration.

    Supports both:
      - maximum_attempts
      - max_attempts
    """

    registration = get_runtime_registration(
        job_type
    )

    if not isinstance(
        registration,
        Mapping,
    ):
        return {
            "maximum_attempts": 1,
            "retry_on_handler_error": False,
            "retry_on_contract_error": False,
        }

    raw_policy = registration.get(
        "retry_policy"
    )

    policy = (
        raw_policy
        if isinstance(
            raw_policy,
            Mapping,
        )
        else {}
    )

    raw_maximum_attempts = policy.get(
        "maximum_attempts",
        policy.get(
            "max_attempts",
            1,
        ),
    )

    try:
        maximum_attempts = int(
            raw_maximum_attempts
        )
    except (
        TypeError,
        ValueError,
    ):
        maximum_attempts = 1

    maximum_attempts = max(
        1,
        maximum_attempts,
    )

    retry_on_handler_error = bool(
        policy.get(
            "retry_on_handler_error",
            policy.get(
                "retryable",
                False,
            ),
        )
    )

    retry_on_contract_error = bool(
        policy.get(
            "retry_on_contract_error",
            False,
        )
    )

    return {
        "maximum_attempts":
            maximum_attempts,

        "retry_on_handler_error":
            retry_on_handler_error,

        "retry_on_contract_error":
            retry_on_contract_error,
    }


def _runtime_failure_is_contract_error_v1(
    exc: Exception,
) -> bool:
    """
    Classify canonical contract failures without coupling the
    universal worker to individual stage exception classes.
    """

    return type(
        exc
    ).__name__.endswith(
        "ContractError"
    )


def _runtime_failure_attempt_number_v1(
    metadata: Mapping[str, Any],
) -> int:
    """
    Return this failure's 1-based attempt number.
    """

    raw_previous = metadata.get(
        "runtime_failure_attempt_count",
        0,
    )

    try:
        previous = int(
            raw_previous
        )
    except (
        TypeError,
        ValueError,
    ):
        previous = 0

    previous = max(
        0,
        previous,
    )

    return previous + 1


def _requeue_same_runtime_job_v1(
    *,
    job_id: str,
    worker_id: str,
    error: Exception,
    attempt_number: int,
    maximum_attempts: int,
    finalization_metadata: Mapping[str, Any],
) -> OrchestrationJob:
    """
    Requeue the SAME canonical orchestration record.

    This function MUST NOT create a new Universal Job or a new
    orchestration job_id.
    """

    requeued = update_job_status(
        job_id,
        JOB_STATUS_QUEUED,
        metadata={
            **dict(finalization_metadata),

            "worker_id":
                worker_id,

            "runtime_worker_version":
                UNIVERSAL_RUNTIME_WORKER_VERSION,

            "runtime_dispatch_completed":
                False,

            "runtime_dispatch_failed":
                True,

            "runtime_retry_scheduled":
                True,

            "runtime_failure_attempt_count":
                attempt_number,

            "runtime_maximum_attempts":
                maximum_attempts,

            "runtime_retry_remaining":
                max(
                    0,
                    maximum_attempts
                    - attempt_number,
                ),

            "runtime_dispatch_error_type":
                type(
                    error
                ).__name__,

            "runtime_dispatch_error_message":
                str(
                    error
                ),

            "canonical_job_id_preserved":
                True,

            "retry_created_new_job":
                False,

            "old_universal_knowledge_jsonl_used":
                False,
        },

        error_message=None,
    )

    if requeued.job_id != job_id:
        raise UniversalRuntimeWorkerFinalizationError(
            "Same-job retry changed canonical job identity."
        )

    if requeued.status != JOB_STATUS_QUEUED:
        raise UniversalRuntimeWorkerFinalizationError(
            "Same-job retry did not persist QUEUED status."
        )

    return requeued


from backend.server.runtime.runtime_registration_admission import (
    RuntimeRegistrationAdmissionError,
    require_runtime_registration_admission,
)


# LC_CANONICAL_CAPABILITY_BINDING_V1
def _lc_required_worker_capabilities(registration):
    metadata = registration.get("metadata", {})

    if not isinstance(metadata, Mapping):
        raise UniversalRuntimeWorkerContractError(
            "Runtime Registration metadata must be a mapping."
        )

    # Canonical declarations are authoritative.
    # Preserve any existing legacy metadata restrictions too.
    canonical = registration.get("required_worker_capabilities", ())
    legacy = metadata.get("required_worker_capabilities", ())

    if legacy is None:
        legacy = ()

    requirements = []

    for collection in (canonical, legacy):
        if not isinstance(
            collection,
            (list, tuple, set, frozenset),
        ):
            raise UniversalRuntimeWorkerContractError(
                "Required worker capabilities must be a collection."
            )

        for capability in collection:
            if (
                not isinstance(capability, str)
                or not capability.strip()
            ):
                raise UniversalRuntimeWorkerContractError(
                    "Invalid required worker capability."
                )

            if capability not in requirements:
                requirements.append(capability)

    return tuple(requirements)


def _lc_worker_continue_website_knowledge_v1(
    *, job_id, workspace_id
):
    """Continue only after the Site Sources predecessor has completed."""
    try:
        from backend.server.pipelines.connect_domain.website_knowledge_pipeline.runtime_registration import (
            continue_website_knowledge_from_completed_job_v1,
        )

        continuation = (
            continue_website_knowledge_from_completed_job_v1(
                site_sources_job_id=job_id,
            )
        )

        if (
            not isinstance(continuation, Mapping)
            or continuation.get("ok") is not True
        ):
            raise RuntimeError(
                "WEBSITE_KNOWLEDGE_CONTINUATION_UNCONFIRMED"
            )

        return dict(continuation)

    except Exception as exc:
        failure = {
            "ok": False,
            "site_sources_job_id": job_id,
            "workspace_id": workspace_id,
            "execution_status":
                "WEBSITE_KNOWLEDGE_CONTINUATION_FAILED",
            "error_type": type(exc).__name__,
            "error": str(exc),
            "runtime_submitted": None,
            "submission_state_confirmed": False,
            "processing_started": False,
            "acquisition_complete": False,
            "downstream_release": False,
            "recovery_required": True,
        }

        try:
            from backend.server.orchestration.job_store import (
                append_job_event,
            )

            append_job_event(
                job_id=job_id,
                old_status="completed",
                new_status="completed",
                metadata={
                    "event": "website_knowledge_continuation_failed",
                    "website_knowledge_continuation": dict(failure),
                },
            )
            failure["failure_event_recorded"] = True

        except Exception as event_exc:
            failure["failure_event_recorded"] = False
            failure["failure_event_error"] = str(event_exc)

        return failure


def run_one_universal_runtime_job_v1(
    *,
    worker_id: str = "universal_runtime_worker_v1",
    worker_capabilities: Iterable[Any] = (
        "universal_runtime",
    ),
    dispatcher: Callable[
        [Mapping[str, Any]],
        dict[str, Any],
    ] = dispatch_registered_runtime_handler,
    allowed_job_ids: frozenset[str] | None = None,
) -> dict[str, Any]:
    """
    Claim and execute at most one canonical orchestration job.

    Returns IDLE when no queued work exists.

    The dequeue operation itself owns QUEUED -> RUNNING.
    """

    canonical_worker_id = str(
        worker_id
        or ""
    ).strip()

    if not canonical_worker_id:
        raise UniversalRuntimeWorkerContractError(
            "worker_id must not be empty."
        )

    if not callable(
        dispatcher
    ):
        raise UniversalRuntimeWorkerContractError(
            "dispatcher must be callable."
        )

    lifecycle_admission = admit_universal_runtime_worker(
        worker_id=canonical_worker_id,
        runtime_version=UNIVERSAL_RUNTIME_WORKER_VERSION,
        capabilities=worker_capabilities,
        capacity_limit=1,
        active_work_count=0,
        heartbeat_sequence=1,
    )

    if not lifecycle_admission.get("admitted"):
        raise UniversalRuntimeWorkerContractError(
            "Worker lifecycle admission failed."
        )

    claimed_job = dequeue_job(
        worker_id=canonical_worker_id,
        worker_registration=lifecycle_admission[
            "registration"
        ],
        lease_seconds=1800,
        allowed_job_ids=allowed_job_ids,
    )

    if claimed_job is None:
        return {
            "schema_version":
                UNIVERSAL_RUNTIME_WORKER_RESULT_SCHEMA_VERSION,

            "worker_version":
                UNIVERSAL_RUNTIME_WORKER_VERSION,

            "worker_id":
                canonical_worker_id,

            "worker_status":
                "IDLE",

            "job_claimed":
                False,

            "job_id":
                None,

            "dispatch_performed":
                False,

            "terminal_status":
                None,
        }

    job_id = str(
        claimed_job.job_id
        or ""
    ).strip()

    if not job_id:
        raise UniversalRuntimeWorkerContractError(
            "dequeue_job returned a claimed job without job_id."
        )

    if claimed_job.status != JOB_STATUS_RUNNING:
        raise UniversalRuntimeWorkerContractError(
            "dequeue_job returned a job that is not RUNNING."
        )

    # LC_WORKER_LIFECYCLE_SAFETY_V1
    from backend.server.runtime.canonical_worker_claim_verification_v1 import (
        require_canonical_worker_claim_v1,
        CanonicalWorkerClaimDenied,
    )

    # Do not enter failure finalization without verified ownership.
    require_canonical_worker_claim_v1(
        claimed_job=claimed_job,
        worker_id=canonical_worker_id,
    )

    dispatch_performed = False

    try:
        runtime_job = (
            orchestration_job_to_runtime_mapping_v1(
                claimed_job
            )
        )

        from backend.server.runtime.runtime_payload_hydration import (
            hydrate_runtime_job_payload,
        )

        # UDARE_HYDRATION_CLAIM_INTEGRITY_GUARD
        # Hydration may change payload, not canonical claim fields.
        udare_claim_snapshot = (
            deepcopy({
                key: value
                for key, value in runtime_job.items()
                if key != "payload"
            })
            if claimed_job.job_type == "udare_reconstruction"
            else None
        )

        runtime_job = hydrate_runtime_job_payload(
            runtime_job
        )

        if udare_claim_snapshot is not None:
            if not isinstance(runtime_job, Mapping):
                raise UniversalRuntimeWorkerContractError(
                    "UDARE hydration returned an invalid job."
                )

            udare_after_hydration = {
                key: value
                for key, value in runtime_job.items()
                if key != "payload"
            }

            if udare_after_hydration != udare_claim_snapshot:
                raise UniversalRuntimeWorkerContractError(
                    "UDARE hydration changed canonical claim fields."
                )

        if runtime_job[
            "job_id"
        ] != job_id:
            raise UniversalRuntimeWorkerContractError(
                "Runtime mapping changed canonical job identity."
            )

        registration = get_runtime_registration(
            claimed_job.job_type
        )

        if not isinstance(registration, Mapping):
            raise UniversalRuntimeWorkerContractError(
                "Runtime Registration did not return a mapping."
            )

        try:
            registration_admission = (
                require_runtime_registration_admission(
                    registration=registration,
                    runtime_job=runtime_job,
                    worker_id=canonical_worker_id,
                )
            )
        except RuntimeRegistrationAdmissionError as exc:
            raise UniversalRuntimeWorkerContractError(
                "Runtime registration admission failed: "
                + str(exc)
            ) from exc

        if not registration_admission.admitted:
            raise UniversalRuntimeWorkerContractError(
                "Runtime registration admission was not granted."
            )

        required_worker_capabilities = (
            _lc_required_worker_capabilities(registration)
        )

        worker_capability_snapshot = UniversalWorkerCapabilitySnapshot(
            worker_id=canonical_worker_id,
            worker_instance_id=canonical_worker_id,
            worker_type="universal_runtime_worker",
            capabilities=tuple(worker_capabilities),
        )

        capability_match = match_universal_worker_capabilities(
            snapshot=worker_capability_snapshot,
            required_capabilities=required_worker_capabilities,
        )

        if not capability_match.compatible:
            raise UniversalRuntimeWorkerContractError(
                "Worker lacks required runtime capabilities: "
                + ", ".join(capability_match.missing_capabilities)
            )

        # B4C_CANONICAL_WORKER_CLAIM_GUARD
        require_canonical_worker_claim_v1(
            claimed_job=claimed_job,
            worker_id=canonical_worker_id,
        )

        # UDARE_PERSISTED_ADMISSION_WORKER_INTEGRATION
        # Verify recorded admission against canonical persisted state.
        # This does not authenticate a reservation or grant execution.
        if claimed_job.job_type == "udare_reconstruction":
            from backend.server.runtime.udare_persisted_admission_verification_v1 import (
                require_udare_persisted_admission_evidence_v1,
            )
            require_udare_persisted_admission_evidence_v1(
                claimed_job=claimed_job,
            )

        # UDARE_CANONICAL_RESERVATION_WORKER_HOLD
        # A valid lease and matching admission evidence are insufficient.
        # Keep UDARE blocked until reservation authority exists.
        if claimed_job.job_type == "udare_reconstruction":
            raise UniversalRuntimeWorkerContractError(
                "UDARE_CANONICAL_RESERVATION_UNPROVISIONED"
            )

        dispatch_performed = True
        dispatch_result = dispatcher(
            runtime_job
        )

        if dispatch_result is None:
            dispatch_result = {}

        if not isinstance(
            dispatch_result,
            Mapping,
        ):
            dispatch_result = {
                "value":
                    dispatch_result,
            }

        # LC_WORKER_EXPLICIT_BATCH_FAILURE_V1
        if claimed_job.job_type == "linking_target_pipeline_batch":
            handler_result = dispatch_result.get("handler_result")

            if (
                isinstance(handler_result, Mapping)
                and handler_result.get("ok") is False
            ):
                message = handler_result.get("error")

                if not isinstance(message, str) or not message.strip():
                    message = "Linking Target Pipeline reported failure."

                raise RuntimeError(message.strip())

        # LC_WORKER_COMPLETION_ERROR_ISOLATION_V1
        try:
            require_canonical_worker_claim_v1(
                claimed_job=claimed_job,
                worker_id=canonical_worker_id,
            )
            # LC_WORKER_CANONICAL_EVIDENCE_V1
            completion_evidence = {}
            persisted_dispatch_result = dispatch_result

            if claimed_job.job_type == "site_sources_stage":
                from backend.server.runtime.canonical_job_lifecycle_bridge_v1 import (
                    _lc_build_registered_completion_metadata_v1,
                    _normalize_site_sources_completion_result_v1,
                )

                completion_evidence = (
                    _lc_build_registered_completion_metadata_v1(
                        runtime_job,
                        site_sources_result=dispatch_result,
                    )
                )

                normalized_result = (
                    _normalize_site_sources_completion_result_v1(
                        dispatch_result
                    )
                )

                if (
                    isinstance(normalized_result, Mapping)
                    and "handler_result" in dispatch_result
                ):
                    persisted_dispatch_result = {
                        **dict(dispatch_result),
                        "handler_result": dict(normalized_result),
                    }

            lease_release_metadata = (
                release_universal_runtime_job_lease(
                    job_id=job_id,
                    metadata=claimed_job.metadata,
                )
            )

            completed_job = mark_job_completed(
                job_id,
                metadata={
                    **dict(lease_release_metadata),
                    **completion_evidence,
                    "worker_id":
                        canonical_worker_id,

                    "runtime_worker_version":
                        UNIVERSAL_RUNTIME_WORKER_VERSION,

                    "runtime_dispatch_completed":
                        True,

                    "worker_capability_admitted":
                        True,

                    "worker_capabilities":
                        list(worker_capability_snapshot.capabilities),

                    "required_worker_capabilities":
                        list(capability_match.required_capabilities),

                    "runtime_dispatch_result":
                        deepcopy(
                            dict(
                                persisted_dispatch_result
                            )
                        ),

                    "canonical_job_id_preserved":
                        True,

                    "old_universal_knowledge_jsonl_used":
                        False,
                },
            )

        except CanonicalWorkerClaimDenied:
            raise
        except Exception as finalization_exc:
            raise UniversalRuntimeWorkerFinalizationError(
                "Execution succeeded but completion "
                "finalization failed."
            ) from finalization_exc

        if (
            completed_job.job_id
            != job_id
        ):
            raise UniversalRuntimeWorkerFinalizationError(
                "Completion changed canonical job identity."
            )

        if (
            completed_job.status
            != JOB_STATUS_COMPLETED
        ):
            raise UniversalRuntimeWorkerFinalizationError(
                "Completion did not persist COMPLETED status."
            )


        # LC_WORKER_WEBSITE_KNOWLEDGE_HANDOFF_V1
        website_knowledge_continuation = None

        if claimed_job.job_type == "site_sources_stage":
            website_knowledge_continuation = (
                _lc_worker_continue_website_knowledge_v1(
                    job_id=job_id,
                    workspace_id=str(claimed_job.workspace_id),
                )
            )

        return {
            **({"website_knowledge_continuation": website_knowledge_continuation}
               if claimed_job.job_type == "site_sources_stage" else {}),
            "schema_version":
                UNIVERSAL_RUNTIME_WORKER_RESULT_SCHEMA_VERSION,

            "worker_version":
                UNIVERSAL_RUNTIME_WORKER_VERSION,

            "worker_id":
                canonical_worker_id,

            "worker_status":
                "COMPLETED",

            "job_claimed":
                True,

            "job_id":
                job_id,

            "job_type":
                claimed_job.job_type,

            "claimed_status":
                JOB_STATUS_RUNNING,

            "dispatch_performed":
                dispatch_performed,

            "worker_capability_admitted":
                True,

            "worker_capabilities":
                list(worker_capability_snapshot.capabilities),

            "required_worker_capabilities":
                list(capability_match.required_capabilities),

            "dispatch_result":
                deepcopy(
                    dict(
                        dispatch_result
                    )
                ),

            "terminal_status":
                completed_job.status,

            "canonical_job_id_preserved":
                True,

            "old_universal_knowledge_jsonl_used":
                False,
        }

    except UniversalRuntimeWorkerFinalizationError:
        raise

    except CanonicalWorkerClaimDenied:
        # Ownership denial must not retry, release a foreign
        # lease, or finalize a job without authority.
        raise

    except Exception as exc:

        require_canonical_worker_claim_v1(
            claimed_job=claimed_job,
            worker_id=canonical_worker_id,
        )

        error_message = (
            f"{type(exc).__name__}: {exc}"
        )

        lease_release_metadata = (
            release_universal_runtime_job_lease(
                job_id=job_id,
                metadata=claimed_job.metadata,
            )
        )

        claimed_metadata = (
            claimed_job.metadata
            if isinstance(
                claimed_job.metadata,
                Mapping,
            )
            else {}
        )

        attempt_number = (
            _runtime_failure_attempt_number_v1(
                claimed_metadata
            )
        )

        retry_policy = (
            _runtime_retry_policy_v1(
                job_type=
                    claimed_job.job_type
            )
        )

        maximum_attempts = int(
            retry_policy[
                "maximum_attempts"
            ]
        )

        contract_error = (
            _runtime_failure_is_contract_error_v1(
                exc
            )
        )

        if contract_error:
            retry_type_allowed = bool(
                retry_policy[
                    "retry_on_contract_error"
                ]
            )
        else:
            retry_type_allowed = bool(
                retry_policy[
                    "retry_on_handler_error"
                ]
            )

        retry_ceiling_allows = (
            attempt_number
            < maximum_attempts
        )

        retry_allowed = (
            retry_type_allowed
            and retry_ceiling_allows
        )

        # ====================================================
        # RETRY PATH
        # SAME canonical job_id -> QUEUED
        # ====================================================

        if retry_allowed:

            try:
                requeued_job = (
                    _requeue_same_runtime_job_v1(
                        job_id=
                            job_id,

                        worker_id=
                            canonical_worker_id,

                        error=
                            exc,

                        attempt_number=
                            attempt_number,

                        maximum_attempts=
                            maximum_attempts,

                        finalization_metadata=
                            lease_release_metadata,
                    )
                )

            except Exception as finalization_exc:
                raise UniversalRuntimeWorkerFinalizationError(
                    "Runtime dispatch failed and same-job retry "
                    "could not be persisted."
                ) from finalization_exc

            return {
                "schema_version":
                    UNIVERSAL_RUNTIME_WORKER_RESULT_SCHEMA_VERSION,

                "worker_version":
                    UNIVERSAL_RUNTIME_WORKER_VERSION,

                "worker_id":
                    canonical_worker_id,

                "worker_status":
                    "RETRY_QUEUED",

                "job_claimed":
                    True,

                "job_id":
                    job_id,

                "job_type":
                    claimed_job.job_type,

                "claimed_status":
                    JOB_STATUS_RUNNING,

                "dispatch_performed":
                    dispatch_performed,

                "dispatch_succeeded":
                    False,

                "dispatch_error_type":
                    type(
                        exc
                    ).__name__,

                "dispatch_error":
                    str(
                        exc
                    ),

                "contract_error":
                    contract_error,

                "retry_type_allowed":
                    retry_type_allowed,

                "retry_ceiling_allows":
                    retry_ceiling_allows,

                "retry_allowed":
                    True,

                "retry_scheduled":
                    True,

                "attempt_number":
                    attempt_number,

                "maximum_attempts":
                    maximum_attempts,

                "queue_status":
                    requeued_job.status,

                "terminal_status":
                    None,

                "canonical_job_id_preserved":
                    True,

                "retry_created_new_job":
                    False,

                "old_universal_knowledge_jsonl_used":
                    False,
            }

        # ====================================================
        # TERMINAL FAILURE PATH
        # SAME canonical job_id -> FAILED
        # ====================================================

        try:
            failed_job = mark_job_failed(
                job_id,
                error_message,
                metadata={
                    **dict(lease_release_metadata),
                    "worker_id":
                        canonical_worker_id,

                    "runtime_worker_version":
                        UNIVERSAL_RUNTIME_WORKER_VERSION,

                    "runtime_dispatch_completed":
                        False,

                    "runtime_dispatch_failed":
                        True,

                    "runtime_retry_scheduled":
                        False,

                    "runtime_failure_attempt_count":
                        attempt_number,

                    "runtime_maximum_attempts":
                        maximum_attempts,

                    "runtime_retry_type_allowed":
                        retry_type_allowed,

                    "runtime_retry_exhausted":
                        (
                            retry_type_allowed
                            and not retry_ceiling_allows
                        ),

                    "runtime_contract_error":
                        contract_error,

                    "runtime_dispatch_error_type":
                        type(
                            exc
                        ).__name__,

                    "canonical_job_id_preserved":
                        True,

                    "retry_created_new_job":
                        False,

                    "old_universal_knowledge_jsonl_used":
                        False,
                },
            )

        except Exception as finalization_exc:
            raise UniversalRuntimeWorkerFinalizationError(
                "Runtime dispatch failed and FAILED status "
                "could not be persisted."
            ) from finalization_exc

        if failed_job.job_id != job_id:
            raise UniversalRuntimeWorkerFinalizationError(
                "Failure finalization changed canonical job identity."
            )

        if failed_job.status != JOB_STATUS_FAILED:
            raise UniversalRuntimeWorkerFinalizationError(
                "Failure finalization did not persist FAILED status."
            )

        return {
            "schema_version":
                UNIVERSAL_RUNTIME_WORKER_RESULT_SCHEMA_VERSION,

            "worker_version":
                UNIVERSAL_RUNTIME_WORKER_VERSION,

            "worker_id":
                canonical_worker_id,

            "worker_status":
                "FAILED",

            "job_claimed":
                True,

            "job_id":
                job_id,

            "job_type":
                claimed_job.job_type,

            "claimed_status":
                JOB_STATUS_RUNNING,

            "dispatch_performed":
                dispatch_performed,

            "dispatch_succeeded":
                False,

            "dispatch_error_type":
                type(
                    exc
                ).__name__,

            "dispatch_error":
                str(
                    exc
                ),

            "contract_error":
                contract_error,

            "retry_type_allowed":
                retry_type_allowed,

            "retry_ceiling_allows":
                retry_ceiling_allows,

            "retry_allowed":
                False,

            "retry_scheduled":
                False,

            "attempt_number":
                attempt_number,

            "maximum_attempts":
                maximum_attempts,

            "retry_exhausted":
                (
                    retry_type_allowed
                    and not retry_ceiling_allows
                ),

            "terminal_status":
                failed_job.status,

            "canonical_job_id_preserved":
                True,

            "retry_created_new_job":
                False,

            "old_universal_knowledge_jsonl_used":
                False,
        }



def explain_universal_runtime_worker_v1() -> dict[str, Any]:
    """Return the canonical Stage 10.8 worker contract."""

    return {
        "component":
            "Universal Runtime Worker",

        "version":
            UNIVERSAL_RUNTIME_WORKER_VERSION,

        "execution_model":
            "one-shot",

        "queue_source":
            "canonical orchestration persisted job store",

        "claim_operation":
            "dequeue_job(worker_id=...)",

        "claim_transition":
            "QUEUED -> RUNNING owned by dequeue_job",

        "dispatcher":
            "dispatch_registered_runtime_handler",

        "success_transition":
            "RUNNING -> COMPLETED via mark_job_completed",

        "failure_transition":
            (
                "RUNNING -> QUEUED for permitted retry; "
                "RUNNING -> FAILED when retry is disallowed "
                "or exhausted"
            ),

        "retry_policy_source":
            "Runtime Registration retry_policy",

        "retry_job_identity_rule":
            "same canonical job_id; no replacement job",

        "canonical_job_id_preserved":
            True,

        "old_universal_knowledge_jsonl_used":
            False,

        "older_execute_registered_runtime_job_v1_used":
            False,

        "infinite_loop":
            False,
    }


__all__ = [
    "UNIVERSAL_RUNTIME_WORKER_VERSION",
    "UNIVERSAL_RUNTIME_WORKER_RESULT_SCHEMA_VERSION",
    "UniversalRuntimeWorkerError",
    "UniversalRuntimeWorkerContractError",
    "UniversalRuntimeWorkerFinalizationError",
    "orchestration_job_to_runtime_mapping_v1",
    "run_one_universal_runtime_job_v1",
    "explain_universal_runtime_worker_v1",
]

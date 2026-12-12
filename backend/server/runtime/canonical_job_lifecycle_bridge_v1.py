"""Canonical job lifecycle bridge for Universal Runtime.

Reuses the existing orchestration job store.
Does not create, claim, enqueue or authorize jobs.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from backend.server.orchestration import service as orchestration


class CanonicalJobLifecycleError(RuntimeError):
    pass


def _require_running_job(
    job: Mapping[str, Any],
) -> str:
    if not isinstance(job, Mapping):
        raise CanonicalJobLifecycleError(
            "Universal Runtime job mapping required."
        )

    identities = {}

    for field in ("job_id", "workspace_id", "job_type"):
        value = job.get(field)

        if not isinstance(value, str) or not value.strip():
            raise CanonicalJobLifecycleError(
                f"Missing canonical job identity: {field}"
            )

        identities[field] = value.strip()

    job_id = identities["job_id"]

    snapshot = orchestration.get_orchestration_job(job_id)

    if not isinstance(snapshot, Mapping):
        raise CanonicalJobLifecycleError(
            "Canonical orchestration job does not exist."
        )

    persisted = snapshot.get("job")

    if not isinstance(persisted, Mapping):
        raise CanonicalJobLifecycleError(
            "Canonical orchestration record is invalid."
        )

    for field, expected in identities.items():
        if persisted.get(field) != expected:
            raise CanonicalJobLifecycleError(
                f"Canonical job identity mismatch: {field}"
            )

    if persisted.get("status") != "running":
        raise CanonicalJobLifecycleError(
            "Job must already be claimed and RUNNING."
        )

    return job_id


def begin_registered_job_v1(
    job: Mapping[str, Any],
) -> Any:
    job_id = _require_running_job(job)

    return orchestration.update_orchestration_progress(
        job_id=job_id,
        progress_percent=10.0,
        current_step="runtime_registration_dispatch",
        progress_message="Registered handler execution started.",
    )



def _lc_build_registered_completion_metadata_v1(
    job: Mapping[str, Any],
    *,
    site_sources_result: Any = None,
) -> Any:

    job_id = _require_running_job(job)

    metadata = {
        "runtime_registration_dispatch": "completed",
    }

    # Only the Site Sources completion path receives
    # the additional inventory revision evidence.
    #
    # Missing or malformed evidence does not establish
    # Website Knowledge acquisition eligibility.

    if job.get("job_type") == "site_sources_stage":

        receipt = {
            "evidence_available": False,
            "inventory_persisted": False,
            "inventory_fingerprint": None,
        }

        site_sources_result = (
            _normalize_site_sources_completion_result_v1(
                site_sources_result
            )
        )

        if isinstance(site_sources_result, Mapping):

            fingerprint = site_sources_result.get(
                "knowledge_inventory_fingerprint"
            )

            valid_fingerprint = (
                isinstance(fingerprint, str)
                and len(fingerprint) == 64
                and all(
                    char in "0123456789abcdef"
                    for char in fingerprint
                )
            )

            payload = job.get("payload")

            result_identity_valid = (
                isinstance(payload, Mapping)
                and isinstance(
                    job.get("workspace_id"), str
                )
                and bool(job.get("workspace_id"))
                and isinstance(payload.get("domain"), str)
                and bool(payload.get("domain"))
                and site_sources_result.get(
                    "workspace_id"
                ) == job.get("workspace_id")
                and site_sources_result.get(
                    "domain"
                ) == payload.get("domain")
            )

            if (
                result_identity_valid
                and site_sources_result.get("ok") is not False
                and site_sources_result.get(
                    "persisted"
                ) is True
                and site_sources_result.get(
                    "knowledge_inventory_persisted"
                ) is True
                and valid_fingerprint
            ):

                receipt = {
                    "evidence_available": True,
                    "workspace_id": site_sources_result[
                        "workspace_id"
                    ],
                    "domain": site_sources_result["domain"],
                    "site_sources_job_id": job_id,
                    "inventory_persisted": True,
                    "inventory_fingerprint": fingerprint,
                }

        metadata[
            "website_knowledge_inventory_evidence"
        ] = receipt

    return metadata


def complete_registered_job_v1(
    job: Mapping[str, Any],
    *,
    site_sources_result: Any = None,
) -> Any:
    metadata = _lc_build_registered_completion_metadata_v1(
        job, site_sources_result=site_sources_result
    )
    return orchestration.mark_job_completed(
        job_id=job['job_id'], metadata=metadata,
    )


def fail_registered_job_v1(
    job: Mapping[str, Any],
    *,
    error_message: str,
) -> Any:
    job_id = _require_running_job(job)

    if not isinstance(error_message, str):
        raise CanonicalJobLifecycleError(
            "Failure message must be a string."
        )

    message = error_message.strip()

    if not message:
        raise CanonicalJobLifecycleError(
            "Failure message cannot be empty."
        )

    return orchestration.mark_job_failed(
        job_id=job_id,
        error_message=message,
        metadata={
            "runtime_registration_dispatch": "failed",
        },
    )


def _normalize_site_sources_completion_result_v1(result):
    """Normalize the canonical dispatcher result.

    This is internal result normalization, not execution
    authorization or authentication of external evidence.
    """

    from collections.abc import Mapping

    if not isinstance(result, Mapping):
        return None

    # Preserve the existing direct-result interface.
    if "handler_result" not in result:

        if any(
            key in result
            for key in (
                "handled",
                "dispatch_mode",
                "handler_ref",
            )
        ):
            return None

        return result

    expected_handler = (
        "backend.server.pipelines.connect_domain."
        "linking_target_pipeline.site_sources.stage:"
        "execute_site_sources_stage"
    )

    if (
        result.get("handled") is not True
        or result.get("dispatch_mode")
            != "universal_runtime_registration"
        or result.get("job_type")
            != "site_sources_stage"
        or result.get("handler_ref")
            != expected_handler
    ):
        return None

    handler_result = result.get("handler_result")

    if not isinstance(handler_result, Mapping):
        return None

    if "value" not in handler_result:
        return handler_result

    if set(handler_result) != {"value"}:
        return None

    from backend.server.pipelines.connect_domain.linking_target_pipeline.site_sources.stage import (
        SiteSourcesStageResult,
    )

    value = handler_result["value"]

    if type(value) is not SiteSourcesStageResult:
        return None

    normalized = value.to_dict()

    if not isinstance(normalized, Mapping):
        return None

    return normalized

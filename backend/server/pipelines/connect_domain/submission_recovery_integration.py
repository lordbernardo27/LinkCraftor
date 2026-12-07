"""Internal, non-mutating Connect Domain recovery inspection.

Canonical mappings, execution-key authority and storage readers
must be supplied by a trusted, authorized internal caller.

This module never loads runtime registrations, submits jobs,
retries failed work, or marks a connection completed.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from backend.server.pipelines.connect_domain.submission_contracts import (
    build_expected_submission_contracts,
)
from backend.server.pipelines.connect_domain.submission_predecessors import (
    verify_predecessor_jobs,
    verify_linear_predecessor_chain,
)
from backend.server.pipelines.connect_domain.submission_evidence_adapter import (
    inspect_persisted_submission,
)
from backend.server.pipelines.connect_domain.submission_evidence import (
    classify_submission_evidence,
)


STAGE_ORDER = (
    "connect_domain",
    "site_sources",
    "url_cleaner",
    "site_pages",
    "live_domain_target_pool",
    "active_target_set",
)


@dataclass(frozen=True)
class RecoveryInspectionResult:
    state: str
    verified_job_ids: tuple[str, ...]
    missing_stages: tuple[str, ...]
    classification: str | None = None
    connection_completed: bool = False


def inspect_connect_domain_recovery(
    *,
    workflow_id: str,
    workspace_id: str,
    mappings: tuple[Any, ...],
    execution_key_builder: Callable[..., str],
    workflow_repository: Any,
    workflow_not_found_error: type[Exception],
    jobs_reader: Callable[[], Mapping[str, Any]],
) -> RecoveryInspectionResult:
    """Inspect submitted-job evidence; never mutate runtime state."""

    if (
        not isinstance(workflow_id, str)
        or not workflow_id.strip()
        or workflow_id != workflow_id.strip()
    ):
        raise ValueError("Canonical workflow_id required")

    if (
        not isinstance(workspace_id, str)
        or not workspace_id.strip()
        or workspace_id != workspace_id.strip()
    ):
        raise ValueError("Canonical workspace_id required")

    if not isinstance(mappings, tuple):
        raise TypeError("Mappings must be a tuple")

    if tuple(
        getattr(mapping, "stage_id", None)
        for mapping in mappings
    ) != STAGE_ORDER:
        raise ValueError("Incorrect six-stage Connect Domain order")

    if not callable(execution_key_builder):
        raise TypeError("Canonical execution-key builder required")

    if not callable(jobs_reader):
        raise TypeError("Canonical jobs reader required")

    if (
        not isinstance(workflow_not_found_error, type)
        or not issubclass(workflow_not_found_error, Exception)
    ):
        raise TypeError("Precise workflow not-found error required")

    if not callable(
        getattr(workflow_repository, "load_workflow_record", None)
    ):
        raise TypeError("Canonical workflow repository required")

    identities = {}
    seen_keys = set()

    for mapping in mappings:
        stage_id = mapping.stage_id
        request = getattr(mapping, "creation_request", None)

        if request is None:
            raise ValueError("Canonical creation request missing")

        if getattr(mapping, "workflow_id", None) != workflow_id:
            raise ValueError("Mapping workflow identity mismatch")

        if request.workspace_id != workspace_id:
            raise ValueError("Mapping workspace identity mismatch")

        if (
            request.pipeline != "connect_domain"
            or request.job_type != stage_id + "_stage"
            or request.stage != stage_id
        ):
            raise ValueError("Canonical stage identity mismatch")

        key = execution_key_builder(mapping=mapping)

        if not isinstance(key, str) or not key.strip():
            raise ValueError("Missing canonical execution key")

        if key in seen_keys:
            raise ValueError("Duplicate canonical execution key")

        seen_keys.add(key)

        identities[stage_id] = {
            "idempotency_key": key,
            "workspace_id": workspace_id,
            "job_type": request.job_type,
            "pipeline": request.pipeline,
            "stage": request.stage,
        }

    # One injected canonical job snapshot.
    jobs = jobs_reader()

    if not isinstance(jobs, Mapping):
        raise TypeError("Invalid canonical job snapshot")

    verified = verify_predecessor_jobs(
        expected_identity_by_stage=identities,
        jobs=jobs,
    )

    dependencies = verify_linear_predecessor_chain(
        stage_order=STAGE_ORDER,
        expected_identity_by_stage=identities,
        jobs=jobs,
    )

    verified_ids = tuple(
        verified[stage]
        for stage in STAGE_ORDER
        if verified[stage] is not None
    )

    missing = tuple(
        stage
        for stage in STAGE_ORDER
        if verified[stage] is None
    )

    # A missing predecessor means we cannot construct
    # an authoritative complete dependency contract.
    # This is an unverified state, not a failed connection.
    if any(
        dependencies[stage] is None
        for stage in STAGE_ORDER
    ):
        # The job snapshot is incomplete. Check the canonical
        # workflow record before assigning a recovery state.
        try:
            record = workflow_repository.load_workflow_record(
                workflow_id
            )
        except workflow_not_found_error:
            workflow_present = False
        else:
            workflow = getattr(record, "workflow", None)

            if (
                workflow is None
                or getattr(workflow, "workflow_id", None)
                != workflow_id
                or getattr(workflow, "workspace_id", None)
                != workspace_id
            ):
                raise ValueError(
                    "Persisted workflow identity mismatch"
                )

            workflow_present = True

        if not workflow_present:
            classification = (
                "uncertain" if verified_ids else "no_workflow"
            )
        elif verified_ids:
            # Use the canonical classifier for all present jobs.
            present_mappings = tuple(
                mapping
                for mapping in mappings
                if verified[mapping.stage_id] is not None
            )
            present_dependencies = {
                stage: dependencies[stage]
                for stage in STAGE_ORDER
                if verified[stage] is not None
            }
            present_contracts = build_expected_submission_contracts(
                mappings=present_mappings,
                workspace_id=workspace_id,
                execution_key_builder=execution_key_builder,
                dependency_job_ids_by_stage=present_dependencies,
            )
            evidence = classify_submission_evidence(
                workflow_present=True,
                workspace_id=workspace_id,
                workflow_workspace_id=workspace_id,
                expected_jobs_by_stage=present_contracts,
                jobs=jobs,
            )

            # The predecessor verifier already excludes properly
            # audited, quarantined invalid-dependency records.
            # Any remaining cancelled job is not clean partial
            # submission evidence.
            unaudited_cancelled = False
            for stage in STAGE_ORDER:
                job_id = verified[stage]
                if job_id is None:
                    continue
                raw_job = jobs[job_id]
                status = (
                    raw_job.get("status")
                    if isinstance(raw_job, Mapping)
                    else getattr(raw_job, "status", None)
                )
                if str(status or "").strip().lower() == "cancelled":
                    unaudited_cancelled = True
                    break

            classification = (
                "partial_submission"
                if (
                    evidence.classification == "complete_submission"
                    and not unaudited_cancelled
                )
                else "conflict"
            )
        else:
            classification = "workflow_only"

        return RecoveryInspectionResult(
            state="classified",
            verified_job_ids=verified_ids,
            missing_stages=missing,
            classification=classification,
        )

    expected = build_expected_submission_contracts(
        mappings=mappings,
        workspace_id=workspace_id,
        execution_key_builder=execution_key_builder,
        dependency_job_ids_by_stage=dependencies,
    )

    # The existing adapter reads the workflow record and
    # receives our previously loaded job snapshot.
    evidence = inspect_persisted_submission(
        workflow_id=workflow_id,
        workspace_id=workspace_id,
        workflow_repository=workflow_repository,
        workflow_not_found_error=workflow_not_found_error,
        jobs_reader=lambda: jobs,
        expected_jobs_by_stage=expected,
    )

    return RecoveryInspectionResult(
        state="classified",
        verified_job_ids=verified_ids,
        missing_stages=missing,
        classification=evidence.classification,
    )

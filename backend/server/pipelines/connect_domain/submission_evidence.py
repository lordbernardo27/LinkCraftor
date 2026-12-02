"""Read-only Connect Domain submission evidence classifier.

Expected job contracts are supplied by a trusted canonical
runtime-mapping authority. This module does not generate them,
access persistence, submit jobs, or transition workflows.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, is_dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class SubmissionEvidenceResult:
    classification: str
    expected_stages: int
    matched_stages: tuple[str, ...]
    missing_stages: tuple[str, ...]
    conflicts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "classification": self.classification,
            "expected_stages": self.expected_stages,
            "matched_stages": list(self.matched_stages),
            "missing_stages": list(self.missing_stages),
            "conflicts": list(self.conflicts),
            "connection_completed": False,
        }


def _document(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        return dict(value)
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    attributes = getattr(value, "__dict__", None)
    return dict(attributes) if isinstance(attributes, Mapping) else {}


def _text(value: Any) -> str:
    return str(value if value is not None else "").strip()


def _expected_contracts(
    contracts: Mapping[str, Mapping[str, Any]],
) -> dict[str, dict[str, Any]]:
    if not isinstance(contracts, Mapping) or not contracts:
        raise ValueError("Expected job contracts must be a nonempty mapping")

    required = (
        "idempotency_key",
        "workspace_id",
        "job_type",
        "pipeline",
        "stage",
        "dependency_job_ids",
    )

    normalized = {}
    keys = set()

    for stage_id, contract in contracts.items():
        if not isinstance(stage_id, str) or not stage_id.strip():
            raise ValueError("Invalid stage identity")
        if not isinstance(contract, Mapping):
            raise ValueError("Expected job contract must be a mapping")

        item = {}
        for field in required[:-1]:
            value = contract.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid expected field: " + field)
            item[field] = value.strip()

        dependencies = contract.get("dependency_job_ids")
        if not isinstance(dependencies, (tuple, list)):
            raise ValueError("Expected dependencies must be a list or tuple")
        if (
            any(not isinstance(x, str) or not x.strip() for x in dependencies)
            or len(set(dependencies)) != len(dependencies)
        ):
            raise ValueError("Invalid expected dependencies")

        item["dependency_job_ids"] = tuple(dependencies)

        key = item["idempotency_key"]
        if key in keys:
            raise ValueError("Duplicate expected execution key")

        keys.add(key)
        normalized[stage_id] = item

    return normalized


def _canonical(job: Mapping[str, Any]) -> dict[str, Any]:
    metadata = job.get("metadata")
    metadata = metadata if isinstance(metadata, Mapping) else {}

    projection = metadata.get("universal_runtime_submission")
    projection = projection if isinstance(projection, Mapping) else {}

    record = projection.get("canonical_job")
    return dict(record) if isinstance(record, Mapping) else {}


def _quarantined(job: Mapping[str, Any], job_id: str) -> bool:
    metadata = job.get("metadata")
    metadata = metadata if isinstance(metadata, Mapping) else {}
    quarantine = metadata.get("runtime_recovery_quarantine")
    quarantine = quarantine if isinstance(quarantine, Mapping) else {}

    return (
        _text(job.get("status")).lower() == "cancelled"
        and quarantine.get("state") == "quarantined"
        and quarantine.get("reason") == "invalid_canonical_dependency"
        and _text(quarantine.get("job_id")) == job_id
    )


def classify_submission_evidence(
    *,
    workflow_present: bool,
    workspace_id: str,
    expected_jobs_by_stage: Mapping[str, Mapping[str, Any]],
    jobs: Mapping[str, Any],
    workflow_workspace_id: str | None = None,
) -> SubmissionEvidenceResult:
    """Classify supplied evidence without mutation or job submission."""

    if not isinstance(workflow_present, bool):
        raise TypeError("workflow_present must be boolean")
    if not isinstance(jobs, Mapping):
        raise TypeError("jobs must be a mapping")

    workspace_id = _text(workspace_id)
    if not workspace_id:
        raise ValueError("workspace_id is required")

    expected = _expected_contracts(expected_jobs_by_stage)
    stages = tuple(expected)
    conflicts = []
    matched = []

    if any(
        item["workspace_id"] != workspace_id
        for item in expected.values()
    ):
        raise ValueError("Expected contract workspace mismatch")

    # Ignore unrelated jobs in the shared canonical store.
    relevant = {stage: [] for stage in stages}
    keys = {
        item["idempotency_key"]: stage
        for stage, item in expected.items()
    }

    for stored_id, raw in jobs.items():
        job = _document(raw)
        canonical = _canonical(job)
        stage = keys.get(canonical.get("idempotency_key"))
        if stage is None:
            continue

        job_id = _text(job.get("job_id") or stored_id)
        if _quarantined(job, job_id):
            continue

        relevant[stage].append((job_id, job, canonical))

    has_relevant_jobs = any(relevant.values())

    if not workflow_present:
        return SubmissionEvidenceResult(
            classification="uncertain" if has_relevant_jobs else "no_workflow",
            expected_stages=len(stages),
            matched_stages=(),
            missing_stages=stages,
            conflicts=(
                ("jobs_without_verified_workflow",)
                if has_relevant_jobs else ()
            ),
        )

    if workflow_workspace_id != workspace_id:
        conflicts.append("workflow_workspace_identity_mismatch")

    for stage_id, matches in relevant.items():
        if len(matches) > 1:
            conflicts.append("duplicate_execution_key:" + stage_id)
            continue

        if not matches:
            continue

        job_id, job, canonical = matches[0]
        contract = expected[stage_id]

        mismatches = []

        if not job_id:
            mismatches.append("job_id")

        if _text(job.get("workspace_id")) != workspace_id:
            mismatches.append("job_workspace_id")

        if _text(job.get("job_type")) != contract["job_type"]:
            mismatches.append("job_type")

        for field in (
            "workspace_id",
            "job_type",
            "pipeline",
            "stage",
            "idempotency_key",
        ):
            if _text(canonical.get(field)) != contract[field]:
                mismatches.append(field)

        dependencies = canonical.get("dependency_job_ids")

        if not isinstance(dependencies, (list, tuple)):
            mismatches.append("dependency_job_ids_missing")
        elif (
            any(not isinstance(x, str) or not x.strip() for x in dependencies)
            or len(set(dependencies)) != len(dependencies)
            or tuple(dependencies) != contract["dependency_job_ids"]
        ):
            mismatches.append("dependency_job_ids")

        if _text(job.get("status")).lower() not in {
            "pending", "queued", "running",
            "completed", "failed", "cancelled",
        }:
            mismatches.append("job_status")

        if mismatches:
            conflicts.append(
                "canonical_identity_mismatch:"
                + stage_id + ":" + ",".join(mismatches)
            )
        else:
            matched.append(stage_id)

    missing = tuple(stage for stage in stages if stage not in matched)

    if conflicts:
        classification = "conflict"
    elif not matched:
        classification = "workflow_only"
    elif missing:
        classification = "partial_submission"
    else:
        classification = "complete_submission"

    return SubmissionEvidenceResult(
        classification=classification,
        expected_stages=len(stages),
        matched_stages=tuple(matched),
        missing_stages=missing,
        conflicts=tuple(conflicts),
    )

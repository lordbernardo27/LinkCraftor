"""Read-only verification of persisted predecessor job identities.

This helper verifies existing job records against trusted
canonical execution keys. It neither submits nor repairs jobs.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, is_dataclass
from typing import Any


def _document(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        return dict(value)
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    attrs = getattr(value, "__dict__", None)
    return dict(attrs) if isinstance(attrs, Mapping) else {}


def verify_predecessor_jobs(
    *,
    expected_identity_by_stage: Mapping[str, Mapping[str, str]],
    jobs: Mapping[str, Any],
) -> dict[str, str | None]:
    """Return verified job IDs, or None for missing stage evidence.

    Expected stage identities must originate from the trusted
    canonical runtime mapping and execution-key authorities.
    """

    if not isinstance(expected_identity_by_stage, Mapping):
        raise TypeError("Expected identities must be a mapping")

    if not expected_identity_by_stage:
        raise ValueError("Expected identities cannot be empty")

    if not isinstance(jobs, Mapping):
        raise TypeError("Jobs must be a mapping")

    required = (
        "idempotency_key",
        "workspace_id",
        "job_type",
        "pipeline",
        "stage",
    )

    verified = {}
    seen_keys = set()

    for stage_id, expected in expected_identity_by_stage.items():
        if not isinstance(stage_id, str) or not stage_id.strip():
            raise ValueError("Invalid expected stage")

        if not isinstance(expected, Mapping):
            raise ValueError("Invalid expected identity")

        if any(
            not isinstance(expected.get(field), str)
            or not expected[field].strip()
            for field in required
        ):
            raise ValueError("Incomplete expected identity")

        key = expected["idempotency_key"]

        if key in seen_keys:
            raise ValueError("Duplicate expected execution key")

        seen_keys.add(key)
        matches = []

        for stored_id, raw in jobs.items():
            job = _document(raw)
            metadata = job.get("metadata")
            metadata = metadata if isinstance(metadata, Mapping) else {}

            projection = metadata.get("universal_runtime_submission")
            projection = (
                projection if isinstance(projection, Mapping) else {}
            )

            canonical = projection.get("canonical_job")
            canonical = canonical if isinstance(canonical, Mapping) else {}

            if canonical.get("idempotency_key") != key:
                continue

            job_id = job.get("job_id")
            if (
                not isinstance(job_id, str)
                or not job_id.strip()
                or job_id != stored_id
            ):
                raise ValueError(
                    "Persisted job identity mismatch: " + stage_id
                )

            quarantine = metadata.get("runtime_recovery_quarantine")
            quarantine = (
                quarantine if isinstance(quarantine, Mapping) else {}
            )

            if (
                str(job.get("status") or "").lower() == "cancelled"
                and quarantine.get("state") == "quarantined"
                and quarantine.get("reason") == "invalid_canonical_dependency"
                and quarantine.get("job_id") == job_id
            ):
                continue

            if any(
                canonical.get(field) != expected[field]
                for field in required
            ):
                raise ValueError(
                    "Canonical job identity mismatch: " + stage_id
                )

            if (
                job.get("workspace_id") != expected["workspace_id"]
                or job.get("job_type") != expected["job_type"]
            ):
                raise ValueError(
                    "Persisted job fields mismatch: " + stage_id
                )

            dependencies = canonical.get("dependency_job_ids")
            if (
                not isinstance(dependencies, (list, tuple))
                or any(
                    not isinstance(value, str) or not value.strip()
                    for value in dependencies
                )
                or len(dependencies) != len(set(dependencies))
            ):
                raise ValueError(
                    "Invalid persisted dependency evidence: " + stage_id
                )

            matches.append(job_id)

        if len(matches) > 1:
            raise ValueError(
                "Duplicate persisted execution key: " + stage_id
            )

        verified[stage_id] = matches[0] if matches else None

    return verified


def verify_linear_predecessor_chain(
    *,
    stage_order: tuple[str, ...],
    expected_identity_by_stage: Mapping[str, Mapping[str, str]],
    jobs: Mapping[str, Any],
) -> dict[str, tuple[str, ...] | None]:
    """Verify persisted linear job dependencies without mutations.

    None means the required predecessor has not been verified.
    A tuple contains dependency IDs verified from persisted jobs.
    """

    if (
        not isinstance(stage_order, tuple)
        or not stage_order
        or any(
            not isinstance(stage, str) or not stage.strip()
            for stage in stage_order
        )
        or len(stage_order) != len(set(stage_order))
    ):
        raise ValueError("Invalid linear stage order")

    if set(stage_order) != set(expected_identity_by_stage):
        raise ValueError("Stage order differs from expected identities")

    verified = verify_predecessor_jobs(
        expected_identity_by_stage=expected_identity_by_stage,
        jobs=jobs,
    )

    actual_ids = [
        job_id for job_id in verified.values()
        if job_id is not None
    ]

    if len(actual_ids) != len(set(actual_ids)):
        raise ValueError("One job cannot represent multiple stages")

    dependencies_by_stage = {}

    for index, stage in enumerate(stage_order):
        current_id = verified[stage]

        if index == 0:
            required_dependencies = ()
        else:
            previous_id = verified[stage_order[index - 1]]
            required_dependencies = (
                (previous_id,) if previous_id is not None else None
            )

        if current_id is None:
            dependencies_by_stage[stage] = required_dependencies
            continue

        if required_dependencies is None:
            raise ValueError(
                "Persisted job has no verified predecessor: " + stage
            )

        document = _document(jobs[current_id])
        metadata = document.get("metadata")
        metadata = metadata if isinstance(metadata, Mapping) else {}

        projection = metadata.get("universal_runtime_submission")
        projection = (
            projection if isinstance(projection, Mapping) else {}
        )

        canonical = projection.get("canonical_job")
        canonical = canonical if isinstance(canonical, Mapping) else {}

        actual_dependencies = canonical.get("dependency_job_ids")

        if (
            not isinstance(actual_dependencies, (tuple, list))
            or tuple(actual_dependencies) != required_dependencies
        ):
            raise ValueError(
                "Persisted predecessor chain mismatch: " + stage
            )

        dependencies_by_stage[stage] = required_dependencies

    return dependencies_by_stage

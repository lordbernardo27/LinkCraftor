"""Canonical expected-job contract construction for F04.

Consumes trusted runtime mappings and a canonical execution-key
builder. Does not read storage, create jobs, or submit work.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any


def build_expected_submission_contracts(
    *,
    mappings: tuple[Any, ...],
    workspace_id: str,
    execution_key_builder: Callable[..., str],
    dependency_job_ids_by_stage: Mapping[str, tuple[str, ...]],
) -> dict[str, dict[str, Any]]:
    """Construct expected identities from canonical runtime mappings.

    Dependency IDs must already be independently verified.
    Never invent missing predecessor job identities.
    """
    if not isinstance(workspace_id, str) or not workspace_id.strip():
        raise ValueError("workspace_id is required")

    if not isinstance(mappings, tuple) or not mappings:
        raise ValueError("Canonical mappings must be a nonempty tuple")

    if not callable(execution_key_builder):
        raise TypeError("Canonical execution-key builder is required")

    if not isinstance(dependency_job_ids_by_stage, Mapping):
        raise TypeError("Dependency identities must be a mapping")

    expected = {}
    keys = set()

    for mapping in mappings:
        stage_id = getattr(mapping, "stage_id", None)
        request = getattr(mapping, "creation_request", None)

        if not isinstance(stage_id, str) or not stage_id.strip():
            raise ValueError("Invalid canonical stage identity")

        if stage_id in expected:
            raise ValueError("Duplicate canonical stage")

        if request is None:
            raise ValueError("Canonical creation request missing")

        if request.workspace_id != workspace_id:
            raise ValueError("Canonical workspace mismatch")

        if request.pipeline != "connect_domain":
            raise ValueError("Unexpected pipeline")

        for name in ("job_type", "stage"):
            value = getattr(request, name, None)
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid canonical field: " + name)

        if stage_id not in dependency_job_ids_by_stage:
            raise ValueError(
                "Verified dependencies unavailable for " + stage_id
            )

        dependencies = dependency_job_ids_by_stage[stage_id]

        if not isinstance(dependencies, (list, tuple)):
            raise ValueError("Invalid dependency contract")

        if (
            any(not isinstance(x, str) or not x.strip()
                for x in dependencies)
            or len(set(dependencies)) != len(dependencies)
        ):
            raise ValueError("Invalid dependency job identities")

        key = execution_key_builder(mapping=mapping)

        if not isinstance(key, str) or not key.strip():
            raise ValueError("Canonical execution key missing")

        if key in keys:
            raise ValueError("Duplicate canonical execution key")

        keys.add(key)

        expected[stage_id] = {
            "idempotency_key": key,
            "workspace_id": workspace_id,
            "job_type": request.job_type,
            "pipeline": request.pipeline,
            "stage": request.stage,
            "dependency_job_ids": tuple(dependencies),
        }

    if set(dependency_job_ids_by_stage) != set(expected):
        raise ValueError("Unexpected dependency stage identities")

    return expected

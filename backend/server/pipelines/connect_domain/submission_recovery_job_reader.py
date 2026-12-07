"""Fail-closed integrity guard for persisted recovery job evidence."""

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any
import json


def load_verified_jobs_snapshot(
    *,
    store_path: Path,
    canonical_reader: Callable[[], Mapping[str, Any]],
) -> Mapping[str, Any]:
    """Validate raw persisted records before trusting canonical output.

    This function never creates, changes or submits jobs.
    """

    if not isinstance(store_path, Path):
        raise TypeError("A canonical job-store Path is required")

    if not callable(canonical_reader):
        raise TypeError("Canonical job reader is required")

    try:
        before = store_path.read_bytes()
    except OSError as error:
        raise ValueError(
            "Persisted job store is unavailable"
        ) from error

    try:
        raw = json.loads(before)
    except (UnicodeError, ValueError) as error:
        raise ValueError(
            "Persisted job store cannot be decoded"
        ) from error

    if not isinstance(raw, dict):
        raise ValueError("Job store must contain an object")

    if any(
        not isinstance(job_id, str)
        or not job_id.strip()
        or not isinstance(record, dict)
        for job_id, record in raw.items()
    ):
        raise ValueError(
            "Job store contains malformed job records"
        )

    canonical = canonical_reader()

    if not isinstance(canonical, Mapping):
        raise ValueError(
            "Canonical reader returned invalid job collection"
        )

    if set(canonical) != set(raw):
        raise ValueError(
            "Canonical job reader omitted or added records"
        )

    try:
        after = store_path.read_bytes()
    except OSError as error:
        raise ValueError(
            "Job store became unavailable during inspection"
        ) from error

    if before != after:
        raise ValueError(
            "Job store changed during recovery inspection"
        )

    return canonical

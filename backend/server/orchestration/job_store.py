from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional
from uuid import uuid4

from .models import (
    JOB_STATUS_COMPLETED,
    JOB_STATUS_CANCELLED,
    JOB_STATUS_FAILED,
    VALID_JOB_STATUSES,
    JobStatusEvent,
    OrchestrationJob,
    utc_now,
)


DATA_DIR = Path("backend/server/data/orchestration")
JOBS_FILE = DATA_DIR / "jobs.json"
EVENTS_FILE = DATA_DIR / "job_events.json"

# A3.2 - Shared orchestration persistence transaction boundary.
import os as _store_os
import time as _store_time
import tempfile as _store_tempfile
import threading as _store_threading
from functools import wraps as _store_wraps

_STORE_THREAD_LOCK = _store_threading.RLock()
_STORE_THREAD_STATE = _store_threading.local()

def _job_store_transaction(function):
    @_store_wraps(function)
    def wrapped(*args, **kwargs):
        with _STORE_THREAD_LOCK:
            depth = getattr(_STORE_THREAD_STATE, "depth", 0)
            if depth:
                _STORE_THREAD_STATE.depth = depth + 1
                try:
                    return function(*args, **kwargs)
                finally:
                    _STORE_THREAD_STATE.depth -= 1

            _ensure_dir()
            lock_path = DATA_DIR / ".jobs.lock"
            deadline = _store_time.monotonic() + 15.0

            with lock_path.open("a+b") as handle:
                handle.seek(0, 2)
                if handle.tell() == 0:
                    handle.write(b"\\0")
                    handle.flush()

                acquired = False
                try:
                    while not acquired:
                        try:
                            if _store_os.name == "nt":
                                import msvcrt
                                handle.seek(0)
                                msvcrt.locking(
                                    handle.fileno(),
                                    msvcrt.LK_NBLCK,
                                    1,
                                )
                            else:
                                import fcntl
                                fcntl.flock(
                                    handle.fileno(),
                                    fcntl.LOCK_EX |
                                    fcntl.LOCK_NB,
                                )
                            acquired = True
                        except OSError:
                            if _store_time.monotonic() >= deadline:
                                raise TimeoutError(
                                    "Canonical job store lock timeout"
                                )
                            _store_time.sleep(0.05)

                    _STORE_THREAD_STATE.depth = 1
                    try:
                        return function(*args, **kwargs)
                    finally:
                        _STORE_THREAD_STATE.depth = 0
                finally:
                    if acquired:
                        if _store_os.name == "nt":
                            import msvcrt
                            handle.seek(0)
                            msvcrt.locking(
                                handle.fileno(),
                                msvcrt.LK_UNLCK,
                                1,
                            )
                        else:
                            import fcntl
                            fcntl.flock(
                                handle.fileno(),
                                fcntl.LOCK_UN,
                            )
    return wrapped


def _ensure_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _read_json(path: Path, default: Any) -> Any:
    _ensure_dir()
    if not path.exists():
        return default
    try:
        import orjson
        return orjson.loads(path.read_bytes())
    except (OSError, UnicodeError, orjson.JSONDecodeError) as exc:
        raise ValueError(
            f"Existing orchestration JSON cannot be read: {path}"
        ) from exc


def _write_json(path: Path, data: Any) -> None:
    _ensure_dir()
    content = json.dumps(
        data, indent=2, ensure_ascii=False,
        default=_json_default,
    )
    temporary = None
    try:
        with _store_tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=path.name + ".",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            handle.write(content)
            handle.flush()
            _store_os.fsync(handle.fileno())
        _store_os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _parse_datetime(value: Any) -> Optional[datetime]:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except Exception:
        return None


def _job_from_dict(data: Dict[str, Any]) -> OrchestrationJob:
    return OrchestrationJob(
        job_id=str(data.get("job_id", "")),
        workspace_id=str(data.get("workspace_id", "")),
        job_type=str(data.get("job_type", "")),
        status=str(data.get("status", "queued")),
        priority=int(data.get("priority", 5)),
        created_at=_parse_datetime(data.get("created_at")) or utc_now(),
        updated_at=_parse_datetime(data.get("updated_at")) or utc_now(),
        payload=data.get("payload") or {},
        metadata=data.get("metadata") or {},
        assigned_worker_id=data.get("assigned_worker_id"),
        progress_percent=float(data.get("progress_percent", 0.0)),
        current_step=str(data.get("current_step", "")),
        total_steps=int(data.get("total_steps", 0)),
        processed_count=int(data.get("processed_count", 0)),
        failed_count=int(data.get("failed_count", 0)),
        warning_count=int(data.get("warning_count", 0)),

        total_documents=int(data.get("total_documents", 0)),
        processed_documents=int(data.get("processed_documents", 0)),
        failed_documents=int(data.get("failed_documents", 0)),
        skipped_documents=int(data.get("skipped_documents", 0)),

        current_document_id=str(data.get("current_document_id", "")),
        current_document_name=str(data.get("current_document_name", "")),

        progress_message=str(data.get("progress_message", "")),
        started_at=_parse_datetime(data.get("started_at")),
        completed_at=_parse_datetime(data.get("completed_at")),
        error_message=data.get("error_message"),
    )


def load_jobs() -> Dict[str, OrchestrationJob]:
    raw = _read_json(JOBS_FILE, {})
    if not isinstance(raw, dict):
        raise ValueError("Canonical job store must contain an object")
    return {
        job_id: _job_from_dict(item)
        for job_id, item in raw.items()
        if isinstance(item, dict)
    }


@_job_store_transaction
def save_jobs(jobs: Dict[str, OrchestrationJob]) -> None:
    _write_json(JOBS_FILE, {job_id: asdict(job) for job_id, job in jobs.items()})


def get_job(job_id: str) -> Optional[OrchestrationJob]:
    return load_jobs().get(job_id)


@_job_store_transaction
def create_job(
    workspace_id: str,
    job_type: str,
    payload: Optional[Dict[str, Any]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    priority: int = 5,
    *,
    job_id: Optional[str] = None,
) -> OrchestrationJob:
    """Persist one orchestration job.

    ``job_id`` is optional for backward compatibility.

    When omitted, this function preserves the historical orchestration
    behaviour and allocates a local ``job_*`` identity.

    When supplied, the caller owns the canonical job identity.  This is the
    ingress required by Universal Job / Runtime Registration integrations:
    the orchestration layer MUST persist that exact identity rather than
    minting a second job ID.
    """
    jobs = load_jobs()

    canonical_job_id = str(
        job_id
        or f"job_{uuid4().hex[:16]}"
    ).strip()

    if not canonical_job_id:
        raise ValueError(
            "job_id must be a non-empty string when supplied"
        )

    existing = jobs.get(
        canonical_job_id
    )

    if existing is not None:
        raise ValueError(
            "Job already exists: "
            + canonical_job_id
        )

    # Enforce uniqueness for jobs carrying a canonical
    # Universal Runtime execution idempotency key.
    incoming_projection = (
        metadata.get("universal_runtime_submission", {})
        if isinstance(metadata, dict) else {}
    )
    incoming_canonical = (
        incoming_projection.get("canonical_job", {})
        if isinstance(incoming_projection, dict) else {}
    )
    incoming_key = (
        incoming_canonical.get("idempotency_key")
        if isinstance(incoming_canonical, dict) else None
    )

    if incoming_key is not None:
        if not isinstance(incoming_key, str) or not incoming_key.strip():
            raise ValueError("Invalid canonical idempotency key")

        for persisted in jobs.values():
            stored_metadata = persisted.metadata
            if not isinstance(stored_metadata, dict):
                continue
            projection = stored_metadata.get(
                "universal_runtime_submission", {}
            )
            if not isinstance(projection, dict):
                continue
            canonical = projection.get("canonical_job", {})
            if not isinstance(canonical, dict):
                continue
            if canonical.get("idempotency_key") == incoming_key:
                raise ValueError(
                    "Canonical idempotency conflict: "
                    + str(persisted.job_id)
                )

    job = OrchestrationJob(
        job_id=canonical_job_id,
        workspace_id=workspace_id,
        job_type=job_type,
        payload=payload or {},
        metadata=metadata or {},
        priority=priority,
    )

    jobs[
        canonical_job_id
    ] = job

    save_jobs(
        jobs
    )

    append_job_event(
        canonical_job_id,
        "none",
        job.status,
        {
            "reason": "job_created",
            "caller_supplied_job_id": (
                job_id is not None
            ),
        },
    )

    return job


@_job_store_transaction
def update_job_status(
    job_id: str,
    new_status: str,
    metadata: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None,
) -> OrchestrationJob:
    if new_status not in VALID_JOB_STATUSES:
        raise ValueError(f"Invalid job status: {new_status}")

    jobs = load_jobs()
    if job_id not in jobs:
        raise KeyError(f"Job not found: {job_id}")

    job = jobs[job_id]
    old_status = job.status
    # TERMINAL_STATE_SAFETY_V1
    if old_status in (
        JOB_STATUS_COMPLETED,
        JOB_STATUS_FAILED,
        JOB_STATUS_CANCELLED,
    ):
        if new_status == old_status:
            # LC_COMPLETION_EVENT_RECOVERY_V1
            if new_status == JOB_STATUS_COMPLETED:
                saved_metadata = (
                    job.metadata if isinstance(job.metadata, dict)
                    else {}
                )
                receipt = saved_metadata.get(
                    '_lc_completion_event_recovery_v1'
                )
                if isinstance(receipt, dict):
                    prior_status = receipt.get('old_status')
                    event_metadata = receipt.get('event_metadata')
                    if (
                        prior_status in VALID_JOB_STATUSES
                        and prior_status != JOB_STATUS_COMPLETED
                        and isinstance(event_metadata, dict)
                    ):
                        existing = list_job_events(job_id)
                        if not any(
                            isinstance(e, dict)
                            and e.get('old_status') == prior_status
                            and e.get('new_status') == JOB_STATUS_COMPLETED
                            for e in existing
                        ):
                            append_job_event(
                                job_id, prior_status,
                                JOB_STATUS_COMPLETED,
                                event_metadata,
                            )
            return job
        raise ValueError(
            f"Terminal job cannot transition: "
            f"{old_status} -> {new_status}"
        )


    # UDARE_CANONICAL_STORE_RUNNING_GUARD
    if job.job_type == "udare_reconstruction" and new_status == "running":
        raise PermissionError("UDARE_DIRECT_STORE_RUNNING_DENIED")

    # LC_SINGLE_SAVE_COMPLETION_V1
    if new_status == JOB_STATUS_COMPLETED:
        job.progress_percent = 100.0
    job.status = new_status
    job.updated_at = utc_now()

    normalized_metadata = (
        dict(metadata)
        if isinstance(
            metadata,
            dict,
        )
        else {}
    )

    if normalized_metadata:

        existing_metadata = (
            job.metadata
            if isinstance(
                job.metadata,
                dict,
            )
            else {}
        )

        job.metadata = {
            **existing_metadata,
            **normalized_metadata,
        }

    if error_message:
        job.error_message = error_message

        if new_status == JOB_STATUS_FAILED:
            job.progress_percent = min(
                job.progress_percent,
                99.0,
            )

    if new_status == JOB_STATUS_COMPLETED:
        # Persist the evidence required for interrupted-event repair.
        job.metadata = {
            **(job.metadata if isinstance(job.metadata, dict) else {}),
            '_lc_completion_event_recovery_v1': {
                'old_status': old_status,
                'event_metadata': dict(normalized_metadata),
            },
        }

    jobs[job_id] = job

    save_jobs(
        jobs
    )

    append_job_event(
        job_id,
        old_status,
        new_status,
        normalized_metadata,
    )

    return job



# UDARE_QUEUE_ORIGIN_SCOPE_V1
# Application-level queue-call guard; NOT OS-process authentication.
from contextlib import contextmanager as _udare_contextmanager
from contextvars import ContextVar as _UDAREContextVar

_udare_queue_origin = _UDAREContextVar(
    "udare_queue_origin_job_id",
    default=None,
)

@_udare_contextmanager
def _udare_queue_claim_scope(job_id: str):
    if not isinstance(job_id, str) or not job_id:
        raise PermissionError("UDARE_INVALID_QUEUE_SCOPE")
    token = _udare_queue_origin.set(job_id)
    try:
        yield
    finally:
        _udare_queue_origin.reset(token)


@_job_store_transaction
def _claim_udare_running_from_queue(
    job_id: str,
    *,
    metadata: Dict[str, Any],
) -> OrchestrationJob:
    """
    Atomically enforce UDARE workspace capacity and persist a claim.

    This is not an independently authenticated execution grant.
    """
    from .models import JOB_STATUS_RUNNING, JOB_STATUS_QUEUED
    from backend.server.runtime.universal_runtime_registration import (
        get_runtime_registration,
    )
    from backend.server.runtime.runtime_registration_execution_policy import (
        evaluate_runtime_registration_queue_candidate,
        RuntimeRegistrationQueueAction,
    )

    if (
        not isinstance(metadata, dict)
        or metadata.get("claimed_by_dequeue") is not True
        or not isinstance(metadata.get("worker_id"), str)
        or not metadata["worker_id"].strip()
    ):
        raise PermissionError("UDARE_CLAIM_METADATA_INCOMPLETE")

    if _udare_queue_origin.get() != job_id:
        raise PermissionError("UDARE_QUEUE_ORIGIN_REQUIRED")

    jobs = load_jobs()
    candidate = jobs.get(job_id)

    if candidate is None:
        raise KeyError(f"Job not found: {job_id}")

    if candidate.job_type != "udare_reconstruction":
        raise PermissionError("UDARE_CLAIM_WRONG_JOB_TYPE")

    if candidate.status != JOB_STATUS_QUEUED:
        raise PermissionError("UDARE_CLAIM_NOT_QUEUED")

    # UDARE_SIGNED_CLAIM_AUTHORITY_V1
    # Validate independently signed job-specific permission.
    from backend.server.runtime.security.udare_signed_claim_authority_v1 import (
        require_signed_udare_claim_authority,
    )
    require_signed_udare_claim_authority(
        job=candidate,
        worker_id=metadata["worker_id"],
    )

    try:
        registration = get_runtime_registration(
            "udare_reconstruction"
        )
        decision = evaluate_runtime_registration_queue_candidate(
            candidate=candidate,
            existing_jobs=tuple(jobs.values()),
            registration=registration,
        )
    except Exception as exc:
        raise PermissionError(
            "UDARE_CANONICAL_ADMISSION_UNVERIFIED"
        ) from exc

    if decision.action is not RuntimeRegistrationQueueAction.CLAIM:
        raise PermissionError("UDARE_CANONICAL_CAPACITY_DENIED")

    previous_status = candidate.status
    candidate.status = JOB_STATUS_RUNNING
    candidate.updated_at = utc_now()
    candidate.metadata = {
        **(
            candidate.metadata
            if isinstance(candidate.metadata, dict)
            else {}
        ),
        **dict(metadata),
    }

    jobs[job_id] = candidate
    save_jobs(jobs)
    append_job_event(
        job_id,
        previous_status,
        JOB_STATUS_RUNNING,
        dict(metadata),
    )
    return candidate


@_job_store_transaction
def update_job_progress(
    job_id: str,
    progress_percent: float,
    metadata: Optional[Dict[str, Any]] = None,
    current_step: Optional[str] = None,
    progress_message: Optional[str] = None,
    total_steps: Optional[int] = None,
    processed_count: Optional[int] = None,
    failed_count: Optional[int] = None,
    warning_count: Optional[int] = None,
    total_documents: Optional[int] = None,
    processed_documents: Optional[int] = None,
    failed_documents: Optional[int] = None,
    skipped_documents: Optional[int] = None,
    current_document_id: Optional[str] = None,
    current_document_name: Optional[str] = None,
) -> OrchestrationJob:
    jobs = load_jobs()
    if job_id not in jobs:
        raise KeyError(f"Job not found: {job_id}")

    job = jobs[job_id]
    # TERMINAL_PROGRESS_SAFETY_V1
    if job.status in (
        JOB_STATUS_COMPLETED,
        JOB_STATUS_FAILED,
        JOB_STATUS_CANCELLED,
    ):
        raise ValueError(
            f"Terminal job progress is immutable: {job.status}"
        )

    job.progress_percent = max(0.0, min(100.0, float(progress_percent)))
    job.updated_at = utc_now()

    if current_step is not None:
        job.current_step = str(current_step)

    if progress_message is not None:
        job.progress_message = str(progress_message)

    if total_steps is not None:
        job.total_steps = max(0, int(total_steps))

    if processed_count is not None:
        job.processed_count = max(0, int(processed_count))

    if failed_count is not None:
        job.failed_count = max(0, int(failed_count))

    if warning_count is not None:
        job.warning_count = max(0, int(warning_count))

    if total_documents is not None:
        job.total_documents = max(0, int(total_documents))

    if processed_documents is not None:
        job.processed_documents = max(0, int(processed_documents))

    if failed_documents is not None:
        job.failed_documents = max(0, int(failed_documents))

    if skipped_documents is not None:
        job.skipped_documents = max(0, int(skipped_documents))

    if current_document_id is not None:
        job.current_document_id = str(current_document_id)

    if current_document_name is not None:
        job.current_document_name = str(current_document_name)

    if metadata:
        job.metadata.update(metadata)

    jobs[job_id] = job
    save_jobs(jobs)
    return job


@_job_store_transaction
def append_job_event(
    job_id: str,
    old_status: str,
    new_status: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> JobStatusEvent:
    events = _read_json(EVENTS_FILE, {})
    if not isinstance(events, dict):
        events = {}

    event = JobStatusEvent(
        event_id=f"evt_{uuid4().hex[:16]}",
        job_id=job_id,
        old_status=old_status,
        new_status=new_status,
        metadata=metadata or {},
    )

    events.setdefault(job_id, [])
    events[job_id].append(asdict(event))
    _write_json(EVENTS_FILE, events)
    return event


def list_job_events(job_id: str) -> List[Dict[str, Any]]:
    events = _read_json(EVENTS_FILE, {})
    if not isinstance(events, dict):
        return []
    return events.get(job_id, [])


@_job_store_transaction
def reconcile_completed_job_events_v1(*, allowed_job_ids: frozenset[str]) -> Dict[str, Any]:
    """Repair missing completion events without altering job state.

    Only jobs containing the canonical B-G2 recovery receipt
    are eligible. Existing completion events are never rewritten.
    The canonical job store remains authoritative.
    """
    # LC_B_G2_STARTUP_EVENT_RECONCILIATION_V1
    # LC_C11_SCOPED_COMPLETION_RECONCILIATION_V1
    if (
        not isinstance(allowed_job_ids, frozenset)
        or not allowed_job_ids
        or not all(
            isinstance(job_id, str) and bool(job_id.strip())
            for job_id in allowed_job_ids
        )
    ):
        raise PermissionError(
            'Authorized nonempty allowed_job_ids required for reconciliation'
        )

    jobs = load_jobs()
    if not isinstance(jobs, Mapping):
        raise ValueError("Canonical job store is not a mapping")

    summary = {
        "completed_jobs_checked": 0,
        "completion_events_restored": 0,
        "existing_completion_events": 0,
        "unmarked_completed_jobs": 0,
    }

    for job_id in sorted(jobs):
        if job_id not in allowed_job_ids:
            continue
        job = jobs[job_id]

        if getattr(job, "status", None) != JOB_STATUS_COMPLETED:
            continue

        summary["completed_jobs_checked"] += 1

        metadata = getattr(job, "metadata", {})
        metadata = metadata if isinstance(metadata, dict) else {}

        receipt = metadata.get(
            "_lc_completion_event_recovery_v1"
        )

        if not isinstance(receipt, dict):
            summary["unmarked_completed_jobs"] += 1
            continue

        old_status = receipt.get("old_status")
        event_metadata = receipt.get("event_metadata")

        if (
            old_status not in VALID_JOB_STATUSES
            or old_status == JOB_STATUS_COMPLETED
            or not isinstance(event_metadata, dict)
        ):
            raise ValueError(
                "Invalid completion-event recovery receipt: "
                + str(job_id)
            )

        existing = list_job_events(job_id)

        if not isinstance(existing, list):
            raise ValueError(
                "Invalid completion-event history: "
                + str(job_id)
            )

        found = any(
            isinstance(item, dict)
            and item.get("job_id") == job_id
            and item.get("old_status") == old_status
            and item.get("new_status") == JOB_STATUS_COMPLETED
            for item in existing
        )

        if found:
            summary["existing_completion_events"] += 1
            continue

        append_job_event(
            job_id=job_id,
            old_status=old_status,
            new_status=JOB_STATUS_COMPLETED,
            metadata=dict(event_metadata),
        )

        summary["completion_events_restored"] += 1

    return summary

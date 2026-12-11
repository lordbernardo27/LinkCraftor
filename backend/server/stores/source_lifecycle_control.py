from __future__ import annotations

import json
import hashlib
import os
import tempfile
import threading
from contextlib import contextmanager
from functools import wraps
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


LIFECYCLE_CONTROL_SCHEMA_VERSION = "source_lifecycle_control_v1"

DATA_ROOT = Path(__file__).resolve().parents[1] / "data"
LIFECYCLE_CONTROL_DIR = DATA_ROOT / "source_lifecycle_controls"
PURGE_LEDGER_DIR = DATA_ROOT / "source_purge_ledgers"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_ws(workspace_id: str) -> str:
    return (workspace_id or "default").strip().replace("/", "_").replace("\\", "_")


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise ValueError(
            f"Existing persisted JSON is unreadable or invalid: {path}"
        ) from exc

    if isinstance(default, dict):
        if not isinstance(data, dict):
            raise ValueError(
                f"Existing persisted JSON must be an object: {path}"
            )
        for field in ("sources", "events", "purges"):
            if field in default:
                if not isinstance(data.get(field), type(default[field])):
                    raise ValueError(
                        f"Invalid persisted JSON field {field}: {path}"
                    )

    return data


def _sync_directory_metadata_v1(directory: Path) -> None:
    """Synchronize POSIX directory metadata.

    Windows uses write-through publication instead.
    Physical storage durability requires separate certification.
    """
    if os.name == "nt":
        return

    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    fd = os.open(directory, flags)

    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _replace_file_with_durability_v1(
    source: Path,
    destination: Path,
) -> None:
    """Publish a same-directory replacement."""
    source = Path(source)
    destination = Path(destination)

    if source.parent.resolve() != destination.parent.resolve():
        raise ValueError(
            "DURABLE_REPLACEMENT_REQUIRES_SAME_DIRECTORY"
        )

    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        move = ctypes.WinDLL(
            "kernel32",
            use_last_error=True,
        ).MoveFileExW

        move.argtypes = [
            wintypes.LPCWSTR,
            wintypes.LPCWSTR,
            wintypes.DWORD,
        ]
        move.restype = wintypes.BOOL

        MOVEFILE_REPLACE_EXISTING = 0x1
        MOVEFILE_WRITE_THROUGH = 0x8

        if not move(
            str(source),
            str(destination),
            MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH,
        ):
            raise ctypes.WinError(ctypes.get_last_error())

    else:
        source.replace(destination)
        _sync_directory_metadata_v1(destination.parent)


def _retire_transaction_journal_v1(path: Path) -> None:
    """Retire a verified transaction journal."""
    path = Path(path)

    if os.name == "nt":
        import uuid

        retired = path.with_name(
            "." + path.name + "." + uuid.uuid4().hex + ".retired"
        )

        _replace_file_with_durability_v1(path, retired)

        retired.unlink()

    else:
        path.unlink()
        _sync_directory_metadata_v1(path.parent)


def _write_json(path: Path, data: Any) -> Path:
    missing_directories = []
    parent = path.parent

    while not parent.exists():
        missing_directories.append(parent)
        parent = parent.parent

    path.parent.mkdir(parents=True, exist_ok=True)

    for directory in reversed(missing_directories):
        _sync_directory_metadata_v1(directory.parent)
    payload = json.dumps(
        data,
        indent=2,
        ensure_ascii=False,
    ).encode("utf-8")

    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    tmp = Path(temporary_name)

    try:
        with os.fdopen(fd, "wb") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())

        # Windows may temporarily deny replacement while another
        # process holds a file handle. Retry only WinError 32.
        for attempt in range(5):
            try:
                _replace_file_with_durability_v1(tmp, path)
                break
            except PermissionError as exc:
                if (
                    os.name != "nt"
                    or getattr(exc, "winerror", None) != 32
                    or attempt == 4
                ):
                    raise
                import time
                time.sleep(0.05 * (attempt + 1))
    finally:
        tmp.unlink(missing_ok=True)

    return path



_LIFECYCLE_LOCKS_GUARD = threading.Lock()
_LIFECYCLE_LOCKS = {}
_LIFECYCLE_LOCK_STATE = threading.local()


@contextmanager
def lifecycle_transaction_lock(workspace_id: str):
    """Serialize lifecycle transactions for one workspace.

    Uses a reentrant thread lock plus a local-filesystem process lock.
    The lock file is persistent and must not be unlinked after use.
    """
    registry_path = lifecycle_control_path(workspace_id)
    lock_path = registry_path.with_name(registry_path.name + ".lock")
    key = str(lock_path.resolve())

    with _LIFECYCLE_LOCKS_GUARD:
        thread_lock = _LIFECYCLE_LOCKS.get(key)
        if thread_lock is None:
            thread_lock = threading.RLock()
            _LIFECYCLE_LOCKS[key] = thread_lock

    with thread_lock:
        active = getattr(_LIFECYCLE_LOCK_STATE, "active", None)
        if active is None:
            active = set()
            _LIFECYCLE_LOCK_STATE.active = active

        if key in active:
            yield
            return

        lock_path.parent.mkdir(parents=True, exist_ok=True)

        with open(lock_path, "a+b") as handle:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(
                    handle.fileno(),
                    msvcrt.LK_LOCK,
                    1,
                )

                if lock_path.stat().st_size == 0:
                    handle.seek(0)
                    handle.write(b"\0")
                    handle.flush()
            else:
                import fcntl
                fcntl.flock(
                    handle.fileno(),
                    fcntl.LOCK_EX,
                )

            active.add(key)
            try:
                yield
            finally:
                active.remove(key)

                if os.name == "nt":
                    handle.seek(0)
                    msvcrt.locking(
                        handle.fileno(),
                        msvcrt.LK_UNLCK,
                        1,
                    )
                else:
                    fcntl.flock(
                        handle.fileno(),
                        fcntl.LOCK_UN,
                    )


def _lifecycle_mutation(function):
    """Lock a complete keyword-scoped lifecycle mutation."""
    @wraps(function)
    def protected(*args, **kwargs):
        if "workspace_id" not in kwargs:
            raise TypeError(
                "Lifecycle mutation requires keyword workspace_id."
            )

        with lifecycle_transaction_lock(kwargs["workspace_id"]):
            return function(*args, **kwargs)

    return protected


def _event_id(*parts: str) -> str:
    raw = "|".join(str(p or "") for p in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def lifecycle_control_path(workspace_id: str) -> Path:
    ws = _safe_ws(workspace_id)
    return LIFECYCLE_CONTROL_DIR / ws / f"source_lifecycle_control_{ws}.json"


def purge_ledger_path(workspace_id: str) -> Path:
    ws = _safe_ws(workspace_id)
    return PURGE_LEDGER_DIR / ws / f"source_purge_ledger_{ws}.json"


def load_lifecycle_control(workspace_id: str) -> Dict[str, Any]:
    path = lifecycle_control_path(workspace_id)
    return _read_json(path, {
        "schema_version": LIFECYCLE_CONTROL_SCHEMA_VERSION,
        "workspace_id": _safe_ws(workspace_id),
        "sources": {},
        "events": [],
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
    })


def save_lifecycle_control(workspace_id: str, registry: Dict[str, Any]) -> Path:
    """Commit lifecycle state and independently verify persisted bytes."""
    registry["updated_at"] = _now_iso()
    path = lifecycle_control_path(workspace_id)

    expected_payload = json.dumps(
        registry,
        indent=2,
        ensure_ascii=False,
    ).encode("utf-8")

    _write_json(path, registry)

    if not path.is_file():
        raise OSError("LIFECYCLE_REGISTRY_COMMIT_MISSING")

    if path.read_bytes() != expected_payload:
        raise OSError("LIFECYCLE_REGISTRY_COMMIT_UNVERIFIED")

    return path


def _source_key(source_type: str, source_id: str) -> str:
    return f"{source_type or 'unknown'}::{source_id or 'unknown'}"


def _record_event(
    registry: Dict[str, Any],
    *,
    event_type: str,
    source_type: str,
    source_id: str,
    document_ids: List[str] | None = None,
    reason: str = "",
    metadata: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    event = {
        "event_id": _event_id(event_type, source_type, source_id, _now_iso()),
        "event_type": event_type,
        "source_type": source_type,
        "source_id": source_id,
        "document_ids": document_ids or [],
        "reason": reason,
        "metadata": metadata or {},
        "created_at": _now_iso(),
    }
    registry.setdefault("events", []).append(event)
    return event


@_lifecycle_mutation
def register_or_update_source(
    *,
    workspace_id: str,
    source_type: str,
    source_id: str,
    source_name: str = "",
    document_ids: List[str] | None = None,
    metadata: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    registry = load_lifecycle_control(workspace_id)
    key = _source_key(source_type, source_id)
    document_ids = _validate_source_document_membership_v1(registry=registry, source_key=key, document_ids=document_ids)

    existing = registry.setdefault("sources", {}).get(key, {})
    if isinstance(existing, dict) and existing:
        if (
            existing.get("status") in ("disconnected", "deleted")
            or existing.get("physical_delete_pending_explicit_purge")
            is True
        ):
            raise ValueError(
                "Registration cannot reactivate a disconnected "
                "or deleted source. Explicit restoration is required."
            )

    record = {
        **existing,
        "source_key": key,
        "source_type": source_type,
        "source_id": source_id,
        "source_name": source_name or existing.get("source_name", ""),
        "status": "active",
        "document_ids": sorted(set((existing.get("document_ids") or []) + (document_ids or []))),
        "metadata": {
            **(existing.get("metadata") or {}),
            **(metadata or {}),
        },
        "updated_at": _now_iso(),
    }

    record.setdefault("created_at", _now_iso())
    registry["sources"][key] = record

    event = _record_event(
        registry,
        event_type="source_registered_or_updated",
        source_type=source_type,
        source_id=source_id,
        document_ids=document_ids or [],
        metadata=metadata or {},
    )

    save_lifecycle_control(workspace_id, registry)

    return {"ok": True, "source": record, "event": event}


@_lifecycle_mutation
def disconnect_source(
    *,
    workspace_id: str,
    source_type: str,
    source_id: str,
    reason: str = "",
) -> Dict[str, Any]:
    registry = load_lifecycle_control(workspace_id)
    key = _source_key(source_type, source_id)

    source = registry.setdefault("sources", {}).setdefault(key, {
        "source_key": key,
        "source_type": source_type,
        "source_id": source_id,
        "source_name": "",
        "document_ids": [],
        "metadata": {},
        "created_at": _now_iso(),
    })

    source["status"] = "disconnected"
    source["sync_allowed"] = False
    source["preserve_history"] = True
    source["active_semantic_processing"] = False
    source["semantic_processing_authorized"] = False
    source["semantic_authorization_status"] = "REVOKED"
    source["authorization_status"] = "REVOKED"
    source["workspace_authorized"] = False
    source["updated_at"] = _now_iso()

    event = _record_event(
        registry,
        event_type="source_disconnected",
        source_type=source_type,
        source_id=source_id,
        document_ids=source.get("document_ids", []),
        reason=reason,
        metadata={
            "delete_uucd": False,
            "delete_body_files": False,
            "preserve_snapshots": True,
            "prevent_future_sync": True,
        },
    )

    save_lifecycle_control(workspace_id, registry)
    return {"ok": True, "source": source, "event": event}


@_lifecycle_mutation
def editor_delete_source(
    *,
    workspace_id: str,
    source_type: str,
    source_id: str,
    document_ids: List[str] | None = None,
    reason: str = "",
) -> Dict[str, Any]:
    registry = load_lifecycle_control(workspace_id)
    key = _source_key(source_type, source_id)
    document_ids = _validate_source_document_membership_v1(registry=registry, source_key=key, document_ids=document_ids)

    source = registry.setdefault("sources", {}).setdefault(key, {
        "source_key": key,
        "source_type": source_type,
        "source_id": source_id,
        "source_name": "",
        "document_ids": document_ids or [],
        "metadata": {},
        "created_at": _now_iso(),
    })

    if document_ids:
        source["document_ids"] = sorted(set((source.get("document_ids") or []) + document_ids))

    source["status"] = "deleted"
    source["sync_allowed"] = False
    source["active_semantic_processing"] = False
    source["semantic_processing_authorized"] = False
    source["semantic_authorization_status"] = "REVOKED"
    source["authorization_status"] = "REVOKED"
    source["workspace_authorized"] = False
    source["physical_delete_pending_explicit_purge"] = True
    source["updated_at"] = _now_iso()

    event = _record_event(
        registry,
        event_type="editor_delete",
        source_type=source_type,
        source_id=source_id,
        document_ids=source.get("document_ids", []),
        reason=reason,
        metadata={
            "remove_from_active_semantic_processing": True,
            "physical_delete": False,
            "requires_explicit_purge_for_destruction": True,
        },
    )

    save_lifecycle_control(workspace_id, registry)
    return {"ok": True, "source": source, "event": event}


@_lifecycle_mutation
def update_source_version(*, workspace_id: str, source_type: str, source_id: str, document_ids: List[str] | None=None, snapshot_id: str='', asset_version_id: str='', content_hash: str='', reason: str='') -> Dict[str, Any]:
    registry = load_lifecycle_control(workspace_id)
    key = _source_key(source_type, source_id)
    sources = registry.get('sources')
    if not isinstance(sources, dict):
        raise ValueError('INVALID_LIFECYCLE_SOURCE_REGISTRY')
    existing = sources.get(key)
    _protect_existing_source_version_permissions_v1(existing)
    plan = _plan_source_version_registration_v1(registry=registry, source_type=source_type, source_id=source_id, document_ids=document_ids, content_hash=content_hash, snapshot_id=snapshot_id, asset_version_id=asset_version_id)
    version_record = plan['version']
    if plan['action'] == 'REUSED':
        return {'ok': True, 'source': existing, 'event': None, 'version': version_record, 'version_action': 'REUSED', 'version_role': plan['version_role']}
    source = sources.setdefault(key, {'source_key': key, 'source_type': source_type, 'source_id': source_id, 'source_name': '', 'document_ids': [], 'metadata': {}, 'created_at': _now_iso()})
    source['document_ids'] = sorted(set((source.get('document_ids') or []) + version_record['document_ids']))
    versions = source.setdefault('versions', [])
    _require_current_version_metadata_alignment_v1(source, version_record)
    versions.append(version_record)
    source['status'] = 'active'
    source.setdefault('sync_allowed', True)
    source['latest_snapshot_id'] = version_record['snapshot_id']
    source['latest_asset_version_id'] = version_record['asset_version_id']
    source['version_status'] = 'VERSION_REGISTRY_ALIGNED'
    source['updated_at'] = _now_iso()
    _inspect_source_version_registry_v1(source)
    event = _record_event(registry, event_type='source_updated', source_type=source_type, source_id=source_id, document_ids=version_record['document_ids'], reason=reason, metadata=version_record)
    save_lifecycle_control(workspace_id, registry)
    return {'ok': True, 'source': source, 'event': event, 'version': version_record, 'version_action': 'VERSION_REGISTERED', 'version_role': 'CURRENT'}


@_lifecycle_mutation
def explicit_purge_source(
    *,
    workspace_id: str,
    source_type: str,
    source_id: str,
    reason: str = "",
) -> Dict[str, Any]:
    registry = load_lifecycle_control(workspace_id)
    key = _source_key(source_type, source_id)

    source = registry.get("sources", {}).get(key, {
        "source_key": key,
        "source_type": source_type,
        "source_id": source_id,
        "document_ids": [],
    })

    ledger_path = purge_ledger_path(workspace_id)
    ledger = _read_json(ledger_path, {
        "schema_version": "source_purge_ledger_v1",
        "workspace_id": _safe_ws(workspace_id),
        "purges": [],
    })

    for prior in ledger.get("purges", []):
        if not isinstance(prior, dict):
            raise ValueError(
                "Invalid purge ledger entry; refusing new purge."
            )
        if (
            prior.get("source_type") == source_type
            and prior.get("source_id") == source_id
            and prior.get("transaction_status") != "ABORTED"
        ):
            raise ValueError(
                "Existing legacy, pending, committed, or unrecognized "
                "purge history blocks another request for this source. "
                "Review source identity and lifecycle history first."
            )

    purge_event = {
        "purge_id": _event_id(
            "purge", workspace_id, source_type, source_id, _now_iso()
        ),
        "workspace_id": _safe_ws(workspace_id),
        "source_type": source_type,
        "source_id": source_id,
        "document_ids": source.get("document_ids", []),
        "reason": reason,
        "removes_uucd": True,
        "removes_body_files": True,
        "removes_lifecycle_records": True,
        "removes_asset_versions": True,
        "removes_snapshots": True,
        "removes_authorization_records": True,
        "created_at": _now_iso(),
        "transaction_status": "PENDING",
        "execution_authorized": False,
        "note": (
            "Purge intent only. Physical deletion is not authorized "
            "by this lifecycle transaction."
        ),
    }

    # Stage 1: Persist non-executable purge intent.
    ledger.setdefault("purges", []).append(purge_event)
    _write_json(ledger_path, ledger)

    # Stage 2: Persist the lifecycle-side change.
    registry.get("sources", {}).pop(key, None)

    _record_event(
        registry,
        event_type="explicit_purge_requested",
        source_type=source_type,
        source_id=source_id,
        document_ids=source.get("document_ids", []),
        reason=reason,
        metadata={
            **purge_event,
            "transaction_status": "LIFECYCLE_COMMITTED",
            "execution_authorized": False,
        },
    )

    save_lifecycle_control(workspace_id, registry)

    # Stage 3: Acknowledge the lifecycle commit in the ledger.
    # COMMITTED does not authorize physical document deletion.
    purge_event["transaction_status"] = "COMMITTED"
    _write_json(ledger_path, ledger)

    return {
        "ok": True,
        "purge_event": purge_event,
        "purge_ledger_path": str(ledger_path),
        "lifecycle_control_path": str(
            lifecycle_control_path(workspace_id)
        ),
    }


@_lifecycle_mutation
def reconcile_pending_purge_source(
    *,
    workspace_id: str,
    source_type: str,
    source_id: str,
) -> Dict[str, Any]:
    """Reconcile one pending purge without authorizing deletion."""
    registry = load_lifecycle_control(workspace_id)
    ledger_path = purge_ledger_path(workspace_id)

    ledger = _read_json(ledger_path, {
        "schema_version": "source_purge_ledger_v1",
        "workspace_id": _safe_ws(workspace_id),
        "purges": [],
    })

    entries = ledger["purges"]

    if any(not isinstance(entry, dict) for entry in entries):
        raise ValueError(
            "Invalid purge ledger entries; reconciliation refused."
        )

    pending = [
        entry for entry in entries
        if entry.get("source_type") == source_type
        and entry.get("source_id") == source_id
        and entry.get("transaction_status") == "PENDING"
    ]

    if len(pending) != 1:
        raise ValueError(
            "Exactly one pending purge is required for reconciliation."
        )

    entry = pending[0]
    purge_id = str(entry.get("purge_id") or "").strip()

    if not purge_id:
        raise ValueError("Pending purge has no valid purge ID.")

    if entry.get("workspace_id") != _safe_ws(workspace_id):
        raise ValueError("Pending purge workspace does not match.")

    if entry.get("execution_authorized") is not False:
        raise ValueError(
            "Pending purge has unsafe execution authorization."
        )

    key = _source_key(source_type, source_id)
    source = registry.get("sources", {}).get(key)
    source_present = isinstance(source, dict)

    matching_events = [
        event
        for event in registry.get("events", [])
        if isinstance(event, dict)
        and event.get("event_type") == "explicit_purge_requested"
        and event.get("source_type") == source_type
        and event.get("source_id") == source_id
        and isinstance(event.get("metadata"), dict)
        and event["metadata"].get("purge_id") == purge_id
    ]

    if source_present and not matching_events:
        # The lifecycle commit did not occur.
        # Preserve the source and its version history.
        final_status = "ABORTED"

    elif not source_present and len(matching_events) == 1:
        # The lifecycle commit occurred; acknowledge its ledger record.
        metadata = matching_events[0]["metadata"]

        if (
            metadata.get("transaction_status")
            != "LIFECYCLE_COMMITTED"
            or metadata.get("execution_authorized") is not False
        ):
            raise ValueError(
                "Lifecycle purge event has invalid commit evidence."
            )

        final_status = "COMMITTED"

    else:
        raise ValueError(
            "Ambiguous lifecycle/ledger state; manual review required."
        )

    entry["transaction_status"] = final_status
    entry["execution_authorized"] = False

    _write_json(ledger_path, ledger)

    return {
        "ok": True,
        "purge_id": purge_id,
        "transaction_status": final_status,
        "execution_authorized": False,
        "purge_ledger_path": str(ledger_path),
        "lifecycle_control_path": str(
            lifecycle_control_path(workspace_id)
        ),
    }


@_lifecycle_mutation
def authorize_source(
    *,
    workspace_id: str,
    source_type: str,
    source_id: str,
    authorization_basis: str,
    authorized_by: str = "system",
    reason: str = "",
) -> Dict[str, Any]:
    registry = load_lifecycle_control(workspace_id)
    key = _source_key(source_type, source_id)
    source = registry.get("sources", {}).get(key)

    if not isinstance(source, dict):
        raise ValueError("Source must be registered before authorization.")

    if source.get("status") != "active":
        raise ValueError("Only an active source may be authorized.")

    basis = str(authorization_basis or "").strip()
    if not basis:
        raise ValueError("authorization_basis is required.")

    now = _now_iso()
    source["authorization_status"] = "AUTHORIZED"
    source["workspace_authorized"] = True
    source["authorization_basis"] = basis
    source["authorized_by"] = str(authorized_by or "system")
    source["authorized_at"] = now
    source["updated_at"] = now

    event = _record_event(
        registry,
        event_type="source_authorized",
        source_type=source_type,
        source_id=source_id,
        document_ids=source.get("document_ids", []),
        reason=reason,
        metadata={
            "authorization_status": "AUTHORIZED",
            "workspace_authorized": True,
            "authorization_basis": basis,
            "authorized_by": source["authorized_by"],
        },
    )

    save_lifecycle_control(workspace_id, registry)
    return {"ok": True, "source": source, "event": event}


@_lifecycle_mutation
def authorize_semantic_processing(
    *,
    workspace_id: str,
    source_type: str,
    source_id: str,
    authorized_by: str = "system",
    reason: str = "",
) -> Dict[str, Any]:
    registry = load_lifecycle_control(workspace_id)
    key = _source_key(source_type, source_id)
    source = registry.get("sources", {}).get(key)

    if not isinstance(source, dict):
        raise ValueError("Source must be registered before semantic authorization.")

    if source.get("status") != "active":
        raise ValueError("Only an active source may enter semantic processing.")

    if source.get("authorization_status") != "AUTHORIZED":
        raise ValueError("Source authorization must be AUTHORIZED.")

    if source.get("workspace_authorized") is not True:
        raise ValueError("Workspace authorization must be verified.")

    if not str(source.get("latest_snapshot_id") or "").strip():
        raise ValueError("A valid source snapshot reference is required.")

    if not str(source.get("latest_asset_version_id") or "").strip():
        raise ValueError("A valid asset version reference is required.")

    if source.get("version_status") != "VERSION_REGISTRY_ALIGNED":
        raise ValueError("Version registry must be aligned.")

    now = _now_iso()
    source["active_semantic_processing"] = True
    source["semantic_processing_authorized"] = True
    source["semantic_authorization_status"] = "AUTHORIZED"
    source["semantic_authorized_by"] = str(authorized_by or "system")
    source["semantic_authorized_at"] = now
    source["updated_at"] = now

    event = _record_event(
        registry,
        event_type="semantic_processing_authorized",
        source_type=source_type,
        source_id=source_id,
        document_ids=source.get("document_ids", []),
        reason=reason,
        metadata={
            "semantic_processing_authorized": True,
            "semantic_authorization_status": "AUTHORIZED",
            "authorized_by": source["semantic_authorized_by"],
        },
    )

    save_lifecycle_control(workspace_id, registry)
    return {"ok": True, "source": source, "event": event}


def evaluate_source_semantic_readiness(*, workspace_id: str, source_type: str, source_id: str, document_id: str='', content_hash: str='') -> Dict[str, Any]:
    _, registry = _load_validated_lifecycle_registry_v1(
        workspace_id=workspace_id,
    )
    if registry is None:
        registry = {"sources": {}}
    return _evaluate_source_semantic_readiness_from_registry_v1(
        registry=registry, workspace_id=workspace_id,
        source_type=source_type, source_id=source_id,
        document_id=document_id, content_hash=content_hash,
    )


def _evaluate_source_semantic_readiness_from_registry_v1(*, registry, workspace_id: str, source_type: str, source_id: str, document_id: str='', content_hash: str='') -> Dict[str, Any]:
    key = _source_key(source_type, source_id)
    source = registry.get('sources', {}).get(key)
    reasons: List[str] = []
    version_role = 'UNRESOLVED'
    matched_snapshot_id = None
    matched_asset_version_id = None
    version_integrity_error = None
    if not isinstance(source, dict):
        reasons.append('SOURCE_NOT_REGISTERED')
        source = {}
    else:
        if source.get('status') != 'active':
            reasons.append('SOURCE_NOT_ACTIVE')
        if source.get('authorization_status') != 'AUTHORIZED':
            reasons.append('SOURCE_NOT_AUTHORIZED')
        if source.get('workspace_authorized') is not True:
            reasons.append('WORKSPACE_NOT_AUTHORIZED')
        if not str(source.get('latest_snapshot_id') or '').strip():
            reasons.append('SOURCE_SNAPSHOT_REFERENCE_MISSING')
        if not str(source.get('latest_asset_version_id') or '').strip():
            reasons.append('VERSION_ASSET_REFERENCE_MISSING')
        if source.get('version_status') != 'VERSION_REGISTRY_ALIGNED':
            reasons.append('VERSION_REGISTRY_NOT_ALIGNED')
        if source.get('active_semantic_processing') is not True:
            reasons.append('ACTIVE_SEMANTIC_PROCESSING_DISABLED')
        if source.get('semantic_processing_authorized') is not True:
            reasons.append('SEMANTIC_PROCESSING_NOT_AUTHORIZED')
        if source.get('semantic_authorization_status') != 'AUTHORIZED':
            reasons.append('SEMANTIC_AUTHORIZATION_NOT_AUTHORIZED')
        if document_id and document_id not in (source.get('document_ids') or []):
            reasons.append('DOCUMENT_NOT_REGISTERED_TO_SOURCE')
        try:
            inspected_versions = _inspect_source_version_registry_v1(source)
            if inspected_versions['latest'] is not None:
                _require_current_version_metadata_alignment_v1(source, inspected_versions['latest'])
            if inspected_versions['latest'] is None:
                reasons.append('CURRENT_SOURCE_VERSION_UNAVAILABLE')
            elif not document_id and (not content_hash):
                version_role = 'SOURCE_LEVEL'
            elif not document_id or not content_hash:
                reasons.append('EXACT_VERSION_IDENTITY_REQUIRED')
            else:
                resolved = resolve_source_version_v1(source, document_id=document_id, content_hash=content_hash)
                version_role = resolved['version_role']
                if resolved['matched'] is not True:
                    reasons.append('CONTENT_VERSION_NOT_REGISTERED')
                else:
                    matched_version = resolved['version']
                    matched_snapshot_id = matched_version['snapshot_id']
                    matched_asset_version_id = matched_version['asset_version_id']
                    if version_role != 'CURRENT':
                        reasons.append('HISTORICAL_SOURCE_VERSION')
        except (ValueError, TypeError) as exc:
            reasons.append('SOURCE_VERSION_INTEGRITY_INVALID')
            version_integrity_error = str(exc)
    eligible = len(reasons) == 0
    return {'schema_version': 'source_semantic_readiness_v1', 'workspace_id': _safe_ws(workspace_id), 'source_key': key, 'source_type': source_type, 'source_id': source_id, 'document_id': document_id, 'eligible': eligible, 'readiness_status': 'READY' if eligible else 'BLOCKED', 'reasons': reasons, 'source': source, 'version_role': version_role, 'snapshot_id': matched_snapshot_id, 'asset_version_id': matched_asset_version_id, 'version_integrity_error': version_integrity_error, 'is_current_version': version_role == 'CURRENT'}


def _load_validated_lifecycle_registry_v1(*, workspace_id):
    from backend.server.runtime.security.semantic_memory_canonical_record_ownership import validate_workspace_id
    import stat as _stat
    workspace_id = validate_workspace_id(workspace_id)
    path = lifecycle_control_path(workspace_id)
    lexical = Path(os.path.abspath(str(path)))
    root = Path(LIFECYCLE_CONTROL_DIR).resolve()
    if (lexical.resolve().parent != root / workspace_id
            or lexical.name != f"source_lifecycle_control_{workspace_id}.json"):
        raise ValueError("LIFECYCLE_REGISTRY_UNSAFE_PATH")
    for component in (lexical, *lexical.parents):
        junction = getattr(component, "is_junction", None)
        if component.is_symlink() or (callable(junction) and junction()):
            raise ValueError("LIFECYCLE_REGISTRY_UNSAFE_PATH")
        if component == component.parent:
            continue
        try:
            physical_stat = component.stat()
        except FileNotFoundError:
            continue
        if not any(entry.name == component.name for entry in component.parent.iterdir()):
            raise ValueError("LIFECYCLE_REGISTRY_UNSAFE_PATH")
        if _stat.S_ISREG(physical_stat.st_mode) and physical_stat.st_nlink != 1:
            raise ValueError("LIFECYCLE_REGISTRY_UNSAFE_PATH")
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return path, None
    except UnicodeError as exc:
        raise ValueError("LIFECYCLE_REGISTRY_INVALID") from exc
    except OSError as exc:
        raise RuntimeError("LIFECYCLE_REGISTRY_UNAVAILABLE") from exc
    try:
        registry = json.loads(raw)
    except (ValueError, UnicodeError) as exc:
        raise ValueError("LIFECYCLE_REGISTRY_INVALID") from exc
    if not isinstance(registry, dict):
        raise ValueError("LIFECYCLE_REGISTRY_INVALID")
    if type(registry.get("workspace_id")) is not str or registry["workspace_id"] != workspace_id:
        raise ValueError("LIFECYCLE_REGISTRY_OWNERSHIP_MISMATCH")
    if registry.get("schema_version") != LIFECYCLE_CONTROL_SCHEMA_VERSION:
        raise ValueError("LIFECYCLE_REGISTRY_SCHEMA_MISMATCH")
    records = registry.get("sources")
    if not isinstance(records, dict) or not isinstance(registry.get("events"), list):
        raise ValueError("LIFECYCLE_REGISTRY_INVALID")
    document_owners = {}
    for source_key, source in records.items():
        if not isinstance(source, dict):
            raise ValueError("LIFECYCLE_SOURCE_RECORD_INVALID")
        source_type, source_id = source.get("source_type"), source.get("source_id")
        if (type(source_type) is not str or not source_type or type(source_id) is not str or not source_id
                or source_key != _source_key(source_type, source_id) or source.get("source_key") != source_key):
            raise ValueError("LIFECYCLE_SOURCE_IDENTITY_MISMATCH")
        membership = source.get("document_ids", [])
        if (not isinstance(membership, list) or any(type(item) is not str or not item or item != item.strip() for item in membership)
                or len(set(membership)) != len(membership)):
            raise ValueError("LIFECYCLE_SOURCE_MEMBERSHIP_INVALID")
        for document_id in membership:
            if document_id in document_owners and document_owners[document_id] != source_key:
                raise ValueError("LIFECYCLE_DOCUMENT_OWNERSHIP_CONFLICT")
            document_owners[document_id] = source_key
    return path, registry


def assess_workspace_source_governance_v1(*, workspace_id):
    path, registry = _load_validated_lifecycle_registry_v1(
        workspace_id=workspace_id,
    )
    count_fields = ("registered_source_count", "active_source_count", "inactive_source_count",
                    "eligible_source_count", "ineligible_source_count", "current_version_count",
                    "historical_version_count", "registered_version_count", "invalid_version_source_count",
                    "unversioned_source_count")
    result = {"schema_version":"workspace_source_governance_assessment_v1", "workspace_id":workspace_id,
              "registry_status":"NOT_INITIALIZED", "registry_ref":None,
              **{key:None for key in count_fields}, "source_type_counts":{}, "source_status_counts":{},
              "readiness_reason_counts":{}, "integrity_findings":[], "assessment_scope":"SOURCE_LEVEL",
              "execution_authority_granted":False}
    if registry is None:
        return result
    records = registry['sources']
    result.update({key:0 for key in count_fields})
    result.update(registry_status="AVAILABLE", registry_ref=str(path), registered_source_count=len(records))
    def increment(container, key):
        container[key] = container.get(key, 0) + 1
    for source_key, source in records.items():
        source_type, source_id = source["source_type"], source["source_id"]
        status = source.get("status")
        if type(status) is not str or not status:
            raise ValueError("LIFECYCLE_SOURCE_STATUS_INVALID")
        increment(result["source_type_counts"], source_type)
        increment(result["source_status_counts"], status)
        result["active_source_count" if status == "active" else "inactive_source_count"] += 1
        readiness = _evaluate_source_semantic_readiness_from_registry_v1(registry=registry, workspace_id=workspace_id,
                                                                       source_type=source_type, source_id=source_id)
        result["eligible_source_count" if readiness["eligible"] is True else "ineligible_source_count"] += 1
        for reason in readiness["reasons"]:
            increment(result["readiness_reason_counts"], reason)
        versions = source.get("versions", [])
        if isinstance(versions, list):
            result["registered_version_count"] += len(versions)
        if readiness.get("version_integrity_error") is not None:
            result["invalid_version_source_count"] += 1
            result["integrity_findings"].append({"source_key":source_key,"code":"SOURCE_VERSION_INTEGRITY_INVALID",
                                                 "message":readiness["version_integrity_error"]})
            continue
        inspected = _inspect_source_version_registry_v1(source)
        if inspected["latest"] is None:
            result["unversioned_source_count"] += 1
        else:
            result["current_version_count"] += 1
            result["historical_version_count"] += len(inspected["versions"]) - 1
    return result

def explain_source_lifecycle_control_v1() -> Dict[str, Any]:
    return {
        "stage": "Verification 6F",
        "component": "Source Authorization + Lifecycle + Version Control",
        "schema_version": LIFECYCLE_CONTROL_SCHEMA_VERSION,
        "behaviors": [
            "register_or_update_source",
            "disconnect_source",
            "editor_delete_source",
            "update_source_version",
            "explicit_purge_source",
        ],
        "rules": {
            "disconnect_deletes_data": False,
            "editor_delete_deletes_data": False,
            "update_preserves_previous_versions": True,
            "explicit_purge_is_only_destructive_operation": True,
        },
        "next_stage": "Verification 6G — Universal Article Body Store",
    }

def evaluate_source_synchronization_readiness_v1(
    *,
    workspace_id: str,
    source_type: str,
    source_id: str,
) -> Dict[str, Any]:

    registry = load_lifecycle_control(workspace_id)

    key = _source_key(source_type, source_id)

    source = registry.get("sources", {}).get(key)

    reasons = []

    if not isinstance(source, dict):

        reasons.append("SOURCE_NOT_REGISTERED")
        source = {}

    else:

        if source.get("status") != "active":
            reasons.append("SOURCE_NOT_ACTIVE")

        if source.get("authorization_status") != "AUTHORIZED":
            reasons.append("SOURCE_NOT_AUTHORIZED")

        if source.get("workspace_authorized") is not True:
            reasons.append("WORKSPACE_NOT_AUTHORIZED")

        if source.get("sync_allowed") is not True:
            reasons.append("SOURCE_SYNCHRONIZATION_DISABLED")

        if source.get(
            "physical_delete_pending_explicit_purge"
        ) is True:

            reasons.append("SOURCE_PENDING_EXPLICIT_PURGE")

    eligible = not reasons

    return {
        "schema_version": "source_sync_readiness_v1",
        "workspace_id": _safe_ws(workspace_id),
        "source_key": key,
        "source_type": source_type,
        "source_id": source_id,
        "eligible": eligible,
        "readiness_status": (
            "READY" if eligible else "BLOCKED"
        ),
        "reasons": reasons,
    }


def _protect_existing_source_version_permissions_v1(
    source
):

    if source is None:
        return

    if not isinstance(source, dict):
        raise ValueError("Invalid existing source record.")

    if source.get("status") != "active":
        raise ValueError(
            "Version update cannot reactivate an inactive source."
        )

    if source.get(
        "physical_delete_pending_explicit_purge"
    ) is True:

        raise ValueError(
            "Version update prohibited for source pending purge."
        )

    established = bool(
        source.get("versions")
        or source.get("latest_snapshot_id")
        or source.get("latest_asset_version_id")
        or source.get("version_status")
        == "VERSION_REGISTRY_ALIGNED"
    )

    # Explicit denial must never be overridden.
    # Established sources must have valid permission.

    if (
        "sync_allowed" in source
        or established
    ) and source.get("sync_allowed") is not True:

        raise ValueError(
            "SOURCE_SYNCHRONIZATION_DISABLED"
        )

    if established:

        if source.get("authorization_status") != "AUTHORIZED":
            raise ValueError("SOURCE_NOT_AUTHORIZED")

        if source.get("workspace_authorized") is not True:
            raise ValueError("WORKSPACE_NOT_AUTHORIZED")

def _validate_version_content_hash_v1(content_hash):

    if (
        not isinstance(content_hash, str)
        or len(content_hash) != 64
        or any(
            character not in "0123456789abcdef"
            for character in content_hash
        )
    ):

        raise ValueError("INVALID_VERSION_CONTENT_HASH")

    return content_hash


def _validate_version_document_ids_v1(document_ids):

    if (
        not isinstance(document_ids, list)
        or not document_ids
        or any(
            not isinstance(value, str)
            or not value
            or value != value.strip()
            for value in document_ids
        )
    ):

        raise ValueError("INVALID_VERSION_DOCUMENT_MEMBERSHIP")

    if len(set(document_ids)) != len(document_ids):

        raise ValueError("DUPLICATE_VERSION_DOCUMENT_MEMBERSHIP")

    return sorted(document_ids)


def _validate_version_identity_v1(value, label):

    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or len(value) > 256
    ):

        raise ValueError("INVALID_" + label)

    return value


def _inspect_source_version_registry_v1(source):

    if not isinstance(source, dict):

        raise ValueError("INVALID_SOURCE_RECORD")

    versions = source.get("versions", [])

    if not isinstance(versions, list):

        raise ValueError("INVALID_SOURCE_VERSION_REGISTRY")

    snapshots = set()
    assets = set()
    hashes = set()
    documents = set()

    previous_timestamp = None

    for version in versions:

        if not isinstance(version, dict):

            raise ValueError("INVALID_SOURCE_VERSION_RECORD")

        timestamp = _validate_version_creation_timestamp_v1(
            version.get("created_at")
        )

        if previous_timestamp is not None and timestamp < previous_timestamp:
            raise ValueError("SOURCE_VERSION_CHRONOLOGY_CONFLICT")

        previous_timestamp = timestamp

        snapshot = _validate_version_identity_v1(
            version.get("snapshot_id"),
            "SNAPSHOT_ID"
        )

        asset = _validate_version_identity_v1(
            version.get("asset_version_id"),
            "ASSET_VERSION_ID"
        )

        content_hash = _validate_version_content_hash_v1(
            version.get("content_hash")
        )

        document_ids = _validate_version_document_ids_v1(
            version.get("document_ids")
        )

        if snapshot in snapshots:

            raise ValueError("DUPLICATE_SNAPSHOT_IDENTITY")

        if asset in assets:

            raise ValueError("DUPLICATE_ASSET_VERSION_IDENTITY")

        if content_hash in hashes:

            raise ValueError("AMBIGUOUS_CONTENT_VERSION")

        if documents.intersection(document_ids):

            raise ValueError(
                "DOCUMENT_REFERENCED_BY_MULTIPLE_VERSIONS"
            )

        snapshots.add(snapshot)
        assets.add(asset)
        hashes.add(content_hash)
        documents.update(document_ids)

    latest_snapshot = source.get("latest_snapshot_id")
    latest_asset = source.get("latest_asset_version_id")

    if not versions:

        if (
            latest_snapshot
            or latest_asset
            or source.get("version_status")
            == "VERSION_REGISTRY_ALIGNED"
        ):

            raise ValueError(
                "EMPTY_VERSION_REGISTRY_WITH_LATEST_REFERENCE"
            )

        return {
            "versions": versions,
            "latest": None,
        }

    matches = [
        version
        for version in versions
        if (
            version["snapshot_id"] == latest_snapshot
            and version["asset_version_id"] == latest_asset
        )
    ]

    if len(matches) != 1:

        raise ValueError("LATEST_VERSION_REFERENCE_CONFLICT")

    if matches[0] is not versions[-1]:

        raise ValueError("LATEST_VERSION_ORDER_CONFLICT")

    if source.get("version_status") != "VERSION_REGISTRY_ALIGNED":

        raise ValueError("VERSION_REGISTRY_NOT_ALIGNED")

    membership = source.get("document_ids")

    if (
        not isinstance(membership, list)
        or any(
            not isinstance(value, str)
            or not value
            for value in membership
        )
        or len(set(membership)) != len(membership)
        or not documents.issubset(set(membership))
    ):

        raise ValueError("SOURCE_VERSION_MEMBERSHIP_CONFLICT")

    return {
        "versions": versions,
        "latest": matches[0],
    }


def resolve_source_version_v1(
    source,
    *,
    document_id,
    content_hash,
):

    _validate_version_identity_v1(
        document_id,
        "DOCUMENT_ID"
    )

    _validate_version_content_hash_v1(content_hash)

    inspected = _inspect_source_version_registry_v1(
        source
    )

    matches = [
        version
        for version in inspected["versions"]
        if (
            version["content_hash"] == content_hash
            and document_id in version["document_ids"]
        )
    ]

    if len(matches) > 1:

        raise ValueError("AMBIGUOUS_SOURCE_VERSION")

    if not matches:

        return {
            "matched": False,
            "version": None,
            "version_role": "NOT_REGISTERED",
        }

    version = matches[0]

    return {
        "matched": True,
        "version": version,
        "version_role": (
            "CURRENT"
            if version is inspected["latest"]
            else "HISTORICAL"
        ),
    }


def _plan_source_version_registration_v1(
    *,
    registry,
    source_type,
    source_id,
    document_ids,
    content_hash,
    snapshot_id="",
    asset_version_id="",
):

    _validate_version_identity_v1(
        source_type,
        "SOURCE_TYPE"
    )

    _validate_version_identity_v1(
        source_id,
        "SOURCE_ID"
    )

    if source_type not in (
        "website",
        "uploaded_document",
    ):

        raise ValueError("UNSUPPORTED_VERSION_SOURCE_TYPE")

    document_ids = _validate_version_document_ids_v1(
        document_ids
    )

    content_hash = _validate_version_content_hash_v1(
        content_hash
    )

    if snapshot_id != "":

        _validate_version_identity_v1(
            snapshot_id,
            "SNAPSHOT_ID"
        )

    if asset_version_id != "":

        _validate_version_identity_v1(
            asset_version_id,
            "ASSET_VERSION_ID"
        )

    if not isinstance(registry, dict):

        raise ValueError("INVALID_LIFECYCLE_REGISTRY")

    sources = registry.get("sources")

    if not isinstance(sources, dict):

        raise ValueError("INVALID_LIFECYCLE_SOURCE_REGISTRY")

    key = _source_key(source_type, source_id)

    if key in sources and not isinstance(
        sources[key], dict
    ):

        raise ValueError("INVALID_EXISTING_SOURCE_RECORD")

    existing = sources.get(key)

    if existing is not None:

        if (
            existing.get("source_key") != key
            or existing.get("source_type") != source_type
            or existing.get("source_id") != source_id
        ):

            raise ValueError("SOURCE_VERSION_IDENTITY_CONFLICT")

    inspected = _inspect_source_version_registry_v1(
        existing if existing is not None else {}
    )

    versions = inspected["versions"]

    identical = [
        version for version in versions
        if (
            version["content_hash"] == content_hash
            and set(version["document_ids"])
            == set(document_ids)
        )
    ]

    if len(identical) > 1:

        raise ValueError("AMBIGUOUS_SOURCE_VERSION")

    reusable = identical[0] if identical else None

    if reusable is not None:

        if (
            snapshot_id
            and snapshot_id != reusable["snapshot_id"]
        ):

            raise ValueError("SNAPSHOT_IDENTITY_CONFLICT")

        if (
            asset_version_id
            and asset_version_id != reusable["asset_version_id"]
        ):

            raise ValueError("ASSET_VERSION_IDENTITY_CONFLICT")

        planned = reusable

    else:

        for version in versions:

            if version["content_hash"] == content_hash:

                raise ValueError(
                    "CONTENT_VERSION_MEMBERSHIP_CONFLICT"
                )

            if set(version["document_ids"]).intersection(
                document_ids
            ):

                raise ValueError(
                    "DOCUMENT_VERSION_CONTENT_CONFLICT"
                )

        planned = {
            "snapshot_id": (
                snapshot_id
                or _event_id(
                    "snapshot",
                    source_type,
                    source_id,
                    content_hash
                )
            ),
            "asset_version_id": (
                asset_version_id
                or _event_id(
                    "asset",
                    source_type,
                    source_id,
                    content_hash
                )
            ),
            "content_hash": content_hash,
            "document_ids": document_ids,
            "created_at": _now_iso(),
        }

    # Validate identity ownership across the loaded
    # workspace registry before any version mutation.

    for owner_key, owner in sources.items():

        if not isinstance(owner, dict):

            raise ValueError("INVALID_VERSION_OWNER")

        owner_versions = owner.get("versions", [])

        if not isinstance(owner_versions, list):

            raise ValueError("INVALID_VERSION_OWNER_REGISTRY")

        for version in owner_versions:

            if not isinstance(version, dict):

                raise ValueError("INVALID_VERSION_OWNER_RECORD")

            if (
                owner_key == key
                and version is reusable
            ):

                continue

            if (
                version.get("snapshot_id")
                == planned["snapshot_id"]
            ):

                raise ValueError("SNAPSHOT_IDENTITY_ALREADY_OWNED")

            if (
                version.get("asset_version_id")
                == planned["asset_version_id"]
            ):

                raise ValueError(
                    "ASSET_VERSION_IDENTITY_ALREADY_OWNED"
                )

            if owner_key != key:

                owner_documents = (
                    version.get("document_ids")
                )

                if not isinstance(owner_documents, list):

                    raise ValueError(
                        "INVALID_VERSION_OWNER_MEMBERSHIP"
                    )

                if set(owner_documents).intersection(
                    document_ids
                ):

                    raise ValueError(
                        "DOCUMENT_VERSION_OWNED_BY_ANOTHER_SOURCE"
                    )

    document_ids = _validate_source_document_membership_v1(registry=registry, source_key=key, document_ids=document_ids)
    if reusable is not None:

        return {
            "action": "REUSED",
            "version": reusable,
            "version_role": (
                "CURRENT"
                if reusable is inspected["latest"]
                else "HISTORICAL"
            ),
        }

    return {
        "action": "VERSION_REGISTERED",
        "version": planned,
        "version_role": "CURRENT",
    }


def _require_current_version_metadata_alignment_v1(source, version):
    """Reject stale version-specific metadata without inventing references."""
    metadata = source.get("metadata", {})

    if not isinstance(metadata, dict):
        raise ValueError("INVALID_SOURCE_VERSION_METADATA")

    binding_fields = (
        "content_ref",
        "body_ref",
    )

    has_refs = any(field in metadata for field in binding_fields)
    has_hash = "content_hash" in metadata

    if not has_hash and not has_refs:
        if metadata.get("registration_basis") == "persisted_and_verified_uucd":
            raise ValueError("SOURCE_VERSION_METADATA_BINDING_MISSING")
        return

    if not has_hash:
        raise ValueError("SOURCE_VERSION_METADATA_HASH_MISSING")

    digest = _validate_version_content_hash_v1(
        metadata["content_hash"]
    )

    if digest != version["content_hash"]:
        raise ValueError("SOURCE_VERSION_METADATA_HASH_CONFLICT")

    if has_refs or metadata.get("registration_basis") == "persisted_and_verified_uucd":
        for field in binding_fields:
            value = metadata.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError("SOURCE_VERSION_METADATA_REFERENCE_MISSING")


def _validate_version_creation_timestamp_v1(value):
    """Validate a timezone-aware version registration timestamp."""
    from datetime import datetime

    if not isinstance(value, str) or not value.strip():
        raise ValueError("INVALID_VERSION_CREATION_TIMESTAMP")

    try:
        timestamp = datetime.fromisoformat(value)

        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("Timezone information required.")

    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(
            "INVALID_VERSION_CREATION_TIMESTAMP"
        ) from exc

    return timestamp


def _validate_source_document_membership_v1(*, registry, source_key, document_ids):
    # Workspace-scoped ownership; source membership may precede version registration.
    if document_ids is None:
        document_ids = []
    if not isinstance(document_ids, list) or any(
        not isinstance(v, str) or not v or v != v.strip() for v in document_ids
    ):
        raise ValueError("INVALID_SOURCE_DOCUMENT_MEMBERSHIP")
    requested = sorted(set(document_ids))
    if not isinstance(registry, dict):
        raise ValueError("INVALID_LIFECYCLE_REGISTRY")
    sources = registry.get("sources")
    if not isinstance(sources, dict):
        raise ValueError("INVALID_LIFECYCLE_SOURCE_REGISTRY")
    requested_set = set(requested)
    for owner_key, owner in sources.items():
        if not isinstance(owner, dict):
            raise ValueError("INVALID_SOURCE_MEMBERSHIP_OWNER")
        members = owner.get("document_ids", [])
        if not isinstance(members, list) or any(
            not isinstance(v, str) or not v or v != v.strip() for v in members
        ) or len(set(members)) != len(members):
            raise ValueError("INVALID_EXISTING_SOURCE_MEMBERSHIP")
        if owner_key == source_key:
            continue
        if requested_set.intersection(members):
            raise ValueError("DOCUMENT_MEMBERSHIP_OWNED_BY_ANOTHER_SOURCE")
        versions = owner.get("versions", [])
        if not isinstance(versions, list):
            raise ValueError("INVALID_VERSION_OWNER_REGISTRY")
        for version in versions:
            if not isinstance(version, dict):
                raise ValueError("INVALID_VERSION_OWNER_RECORD")
            version_members = _validate_version_document_ids_v1(version.get("document_ids"))
            if requested_set.intersection(version_members):
                raise ValueError("DOCUMENT_VERSION_OWNED_BY_ANOTHER_SOURCE")
    return requested


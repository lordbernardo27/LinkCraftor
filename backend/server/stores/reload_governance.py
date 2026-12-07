
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


DATA_DIR = Path("backend/server/data/reload_governance")
DATA_DIR.mkdir(parents=True, exist_ok=True)


RELOAD_RULES_V1 = {
    "version": "reload_governance_v1",
    "primary_mode": "state_refresh_not_data_rebuild",
    "rebuild_before_reload": True,
    "ui_button_required": False,
    "reload_triggers": {
        "workspace_opened": [
            "backend_state_reload",
            "runtime_refresh",
            "highlight_repaint",
            "panel_refresh",
        ],
        "rebuild_processed": [
            "backend_state_reload",
            "runtime_refresh",
            "highlight_repaint",
            "panel_refresh",
        ],
        "clear_session_completed": [
            "backend_state_reload",
            "runtime_refresh",
            "highlight_repaint",
            "panel_refresh",
        ],        "document_uploaded": [
            "backend_state_reload",
            "runtime_refresh",
            "highlight_repaint",
            "panel_refresh",
        ],
    },
}


@dataclass
class ReloadEvent:
    workspace_id: str
    trigger: str
    affected_layers: List[str]
    status: str = "queued"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)


def _ws_safe(workspace_id: str) -> str:
    return "".join(c if c.isalnum() or c in "_-" else "_" for c in str(workspace_id or "default"))


def _queue_path(workspace_id: str) -> Path:
    return DATA_DIR / f"reload_queue_{_ws_safe(workspace_id)}.json"


def _state_path(workspace_id: str) -> Path:
    return DATA_DIR / f"reload_state_{_ws_safe(workspace_id)}.json"


def load_reload_queue(workspace_id: str) -> List[Dict[str, Any]]:
    path = _queue_path(workspace_id)
    if path.is_symlink():
        raise RuntimeError('Unsafe persistence symlink.')
    try:
        raw = path.read_text(encoding='utf-8-sig')
    except FileNotFoundError:
        if path.exists() or path.is_symlink():
            raise RuntimeError('Persistence file inaccessible.')
        return []
    except (OSError, UnicodeError) as exc:
        raise RuntimeError('Persistence file unreadable.') from exc

    def reject_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON key: ' + key)
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError('Invalid JSON constant: ' + value)
    try:
        obj = json.loads(raw, object_pairs_hook=reject_duplicates, parse_constant=reject_constant)
    except (ValueError, TypeError) as exc:
        raise RuntimeError('Invalid persistence JSON.') from exc
    if not isinstance(obj, list):
        raise RuntimeError('Invalid persistence container.')
    if any((not isinstance(item, dict) for item in obj)):
        raise RuntimeError('Malformed reload queue record.')
    return obj



import threading as _reload_threading
import time as _reload_time
import os as _reload_os
from contextlib import contextmanager as _reload_contextmanager
from functools import wraps as _reload_wraps

_RELOAD_QUEUE_LOCKS = {}
_RELOAD_QUEUE_LOCKS_GUARD = _reload_threading.Lock()
_RELOAD_QUEUE_LOCK_STATE = _reload_threading.local()

@_reload_contextmanager
def reload_queue_transaction_lock(workspace_id: str):
    queue_path = _queue_path(workspace_id)
    lock_path = queue_path.with_name(queue_path.name + '.lock')
    key = _reload_os.path.normcase(str(lock_path.resolve()))
    active = getattr(_RELOAD_QUEUE_LOCK_STATE, 'active', None)
    if active is None:
        active = set()
        _RELOAD_QUEUE_LOCK_STATE.active = active
    if key in active:
        raise RuntimeError('Nested reload queue mutation is not permitted.')
    with _RELOAD_QUEUE_LOCKS_GUARD:
        thread_lock = _RELOAD_QUEUE_LOCKS.get(key)
        if thread_lock is None:
            thread_lock = _reload_threading.Lock()
            _RELOAD_QUEUE_LOCKS[key] = thread_lock
    if not thread_lock.acquire(timeout=30):
        raise TimeoutError('Reload queue thread lock timed out.')
    try:
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with open(lock_path, 'a+b') as handle:
            acquired = False
            if _reload_os.name == 'nt':
                import msvcrt
                deadline = _reload_time.monotonic() + 30
                while True:
                    handle.seek(0)
                    try:
                        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                        acquired = True
                        break
                    except OSError as exc:
                        if _reload_time.monotonic() >= deadline:
                            raise TimeoutError('Reload queue process lock timed out.') from exc
                        _reload_time.sleep(0.05)
            else:
                import fcntl
                deadline = _reload_time.monotonic() + 30
                while True:
                    try:
                        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                        acquired = True
                        break
                    except BlockingIOError as exc:
                        if _reload_time.monotonic() >= deadline:
                            raise TimeoutError('Reload queue process lock timed out.') from exc
                        _reload_time.sleep(0.05)
            try:
                if lock_path.stat().st_size == 0:
                    handle.seek(0)
                    handle.write(b'\x00')
                    handle.flush()
                active.add(key)
                try:
                    yield
                finally:
                    active.remove(key)
            finally:
                if acquired:
                    if _reload_os.name == 'nt':
                        handle.seek(0)
                        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                    else:
                        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    finally:
        thread_lock.release()

def _reload_queue_mutation(function):

    @_reload_wraps(function)
    def protected(workspace_id, *args, **kwargs):
        with reload_queue_transaction_lock(workspace_id):
            return function(workspace_id, *args, **kwargs)
    return protected


def _reload_state_mutation(function):
    @_reload_wraps(function)
    def protected(workspace_id, *args, **kwargs):
        queue_path = _queue_path(workspace_id)
        lock_path = queue_path.with_name(
            queue_path.name + ".lock"
        )
        key = _reload_os.path.normcase(
            str(lock_path.resolve())
        )
        active = getattr(
            _RELOAD_QUEUE_LOCK_STATE,
            "active",
            set()
        )
        if key in active:
            return function(
                workspace_id, *args, **kwargs
            )
        with reload_queue_transaction_lock(workspace_id):
            return function(
                workspace_id, *args, **kwargs
            )
    return protected


@_reload_state_mutation
def save_reload_queue(workspace_id: str, queue: List[Dict[str, Any]]) -> None:
    import os
    import tempfile
    if not isinstance(queue, list):
        raise ValueError('Invalid persistence container.')
    load_reload_queue(workspace_id)
    path = _queue_path(workspace_id)
    if path.is_symlink():
        raise RuntimeError('Unsafe persistence symlink.')
    if any((not isinstance(item, dict) for item in queue)):
        raise ValueError('Malformed reload queue record.')
    payload = queue
    encoded = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False).encode('utf-8')
    if json.loads(encoded) != payload:
        raise ValueError('Serialization changed record content.')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        fd, filename = tempfile.mkstemp(prefix='.reload_queue_', suffix='.tmp', dir=path.parent)
        temporary = Path(filename)
        with os.fdopen(fd, 'wb') as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        if temporary.read_bytes() != encoded:
            raise RuntimeError('Temporary write mismatch.')
        if path.is_symlink():
            raise RuntimeError('Unsafe persistence destination.')
        os.replace(temporary, path)
        if path.read_bytes() != encoded:
            raise RuntimeError('Persistence readback mismatch.')
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def _validate_governance_operation_id(value):
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or len(value) > 256
    ):
        raise ValueError("Invalid governance operation identity.")
    return value


def _governance_receipts_v1(state):
    receipts = state.setdefault(
        "operation_receipts_v1", {}
    )
    if not isinstance(receipts, dict):
        raise RuntimeError("Invalid governance receipt store.")

    for key, record in receipts.items():
        if (
            not isinstance(key, str)
            or not key
            or not isinstance(record, dict)
            or record.get("operation_id") != key
            or record.get("workspace_id") != state.get("workspace_id")
            or record.get("status") != "completed"
        ):
            raise RuntimeError("Invalid governance receipt record.")

    return receipts


@_reload_queue_mutation
def queue_reload_event(
    workspace_id: str,
    trigger: str,
    metadata: Dict[str, Any] | None = None,
    *,
    operation_id=None
) -> Dict[str, Any]:

    import uuid

    rules = RELOAD_RULES_V1["reload_triggers"]

    if trigger not in rules:
        raise ValueError("Unsupported reload trigger.")

    if metadata is None:
        metadata = {}

    if not isinstance(metadata, dict):
        raise ValueError("Invalid reload metadata.")

    state = get_reload_state(workspace_id)
    receipts = _governance_receipts_v1(state)

    queue = load_reload_queue(workspace_id)

    if operation_id is not None:
        operation_id = _validate_governance_operation_id(
            operation_id
        )

        matching = [
            event for event in queue
            if event.get("operation_id") == operation_id
        ]

        if len(matching) > 1:
            raise RuntimeError(
                "Duplicate reload operation identities."
            )

        previous = receipts.get(operation_id)

        if previous is not None:
            event = previous.get("event")

            if (
                previous.get("operation_type") != "reload"
                or not isinstance(event, dict)
                or event.get("workspace_id") != workspace_id
                or event.get("trigger") != trigger
                or event.get("metadata") != metadata
            ):
                raise RuntimeError(
                    "Completed reload operation identity conflict."
                )

            return dict(event)

        if matching:
            event = matching[0]

            if (
                event.get("workspace_id") != workspace_id
                or event.get("trigger") != trigger
                or event.get("metadata") != metadata
                or event.get("status") != "queued"
            ):
                raise RuntimeError(
                    "Pending reload operation identity conflict."
                )

            return dict(event)

    event = ReloadEvent(
        workspace_id=workspace_id,
        trigger=trigger,
        affected_layers=list(rules[trigger]),
        metadata=metadata,
    )

    record = asdict(event)
    record["event_id"] = uuid.uuid4().hex

    if operation_id is not None:
        record["operation_id"] = operation_id

    queue.append(record)
    save_reload_queue(workspace_id, queue)

    return record


def get_reload_state(workspace_id: str) -> Dict[str, Any]:
    path = _state_path(workspace_id)
    if path.is_symlink():
        raise RuntimeError('Unsafe persistence symlink.')
    try:
        raw = path.read_text(encoding='utf-8-sig')
    except FileNotFoundError:
        if path.exists() or path.is_symlink():
            raise RuntimeError('Persistence file inaccessible.')
        return {'workspace_id': workspace_id, 'rules_version': RELOAD_RULES_V1['version'], 'last_reload_at': None, 'processed_count': 0, 'layers': {}}
    except (OSError, UnicodeError) as exc:
        raise RuntimeError('Persistence file unreadable.') from exc

    def reject_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON key: ' + key)
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError('Invalid JSON constant: ' + value)
    try:
        obj = json.loads(raw, object_pairs_hook=reject_duplicates, parse_constant=reject_constant)
    except (ValueError, TypeError) as exc:
        raise RuntimeError('Invalid persistence JSON.') from exc
    if not isinstance(obj, dict):
        raise RuntimeError('Invalid persistence container.')
    if obj.get('workspace_id') != workspace_id:
        raise RuntimeError('Reload state workspace mismatch.')
    count = obj.get('processed_count')
    if type(count) is not int or count < 0:
        raise RuntimeError('Invalid reload processed count.')
    layers = obj.get('layers')
    if not isinstance(layers, dict):
        raise RuntimeError('Invalid reload layer state.')
    if any((not isinstance(v, dict) for v in layers.values())):
        raise RuntimeError('Invalid reload layer record.')
    return obj


@_reload_state_mutation
def save_reload_state(workspace_id: str, state: Dict[str, Any]) -> None:
    import os
    import tempfile
    if not isinstance(state, dict):
        raise ValueError('Invalid persistence container.')
    get_reload_state(workspace_id)
    path = _state_path(workspace_id)
    if path.is_symlink():
        raise RuntimeError('Unsafe persistence symlink.')
    payload = dict(state)
    if payload.get('workspace_id', workspace_id) != workspace_id:
        raise ValueError('Reload state workspace mismatch.')
    payload['workspace_id'] = workspace_id
    payload['rules_version'] = RELOAD_RULES_V1['version']
    obj = payload
    if obj.get('workspace_id') != workspace_id:
        raise RuntimeError('Reload state workspace mismatch.')
    count = obj.get('processed_count')
    if type(count) is not int or count < 0:
        raise RuntimeError('Invalid reload processed count.')
    layers = obj.get('layers')
    if not isinstance(layers, dict):
        raise RuntimeError('Invalid reload layer state.')
    if any((not isinstance(v, dict) for v in layers.values())):
        raise RuntimeError('Invalid reload layer record.')
    encoded = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False).encode('utf-8')
    if json.loads(encoded) != payload:
        raise ValueError('Serialization changed record content.')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        fd, filename = tempfile.mkstemp(prefix='.reload_state_', suffix='.tmp', dir=path.parent)
        temporary = Path(filename)
        with os.fdopen(fd, 'wb') as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        if temporary.read_bytes() != encoded:
            raise RuntimeError('Temporary write mismatch.')
        if path.is_symlink():
            raise RuntimeError('Unsafe persistence destination.')
        os.replace(temporary, path)
        if path.read_bytes() != encoded:
            raise RuntimeError('Persistence readback mismatch.')
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def _validate_processor_event_id_v1(event):
    import re

    value = event.get("event_id")

    if not isinstance(value, str):
        raise ValueError("Event identity missing.")

    if not re.fullmatch(r"[0-9a-f]{32}", value):
        raise ValueError("Invalid event identity.")

    return value


def _processor_event_identity_v1(event):
    return {
        "event_id": event.get("event_id"),
        "workspace_id": event.get("workspace_id"),
        "trigger": event.get("trigger"),
        "affected_layers": event.get("affected_layers"),
        "created_at": event.get("created_at"),
        "metadata": event.get("metadata"),
    }


@_reload_queue_mutation
def process_reload_queue(workspace_id: str, limit: int=20) -> Dict[str, Any]:
    from collections import Counter
    queue = load_reload_queue(workspace_id)
    state = get_reload_state(workspace_id)
    receipts = _governance_receipts_v1(state)
    limit = max(1, int(limit or 20))
    processed = []
    reconciled = []
    failures = []
    retained = []
    deferred_failures = []
    historical = 0
    attempted = 0
    identities = Counter((event.get('event_id') for event in queue if isinstance(event.get('event_id'), str)))
    operations = Counter((event.get('operation_id') or 'event:' + event['event_id'] for event in queue if isinstance(event.get('event_id'), str) and (event.get('operation_id') is None or isinstance(event.get('operation_id'), str))))
    rules = RELOAD_RULES_V1['reload_triggers']
    for original in queue:
        if original.get('event_id') is None:
            historical += 1
            retained.append(original)
            continue
        if attempted >= limit:
            retained.append(original)
            continue
        attempted += 1
        event = dict(original)
        try:
            event_id = _validate_processor_event_id_v1(event)
            if identities[event_id] != 1:
                raise RuntimeError('Duplicate event identity.')
            if event.get('workspace_id') != workspace_id:
                raise RuntimeError('Reload workspace mismatch.')
            if event.get('status') != 'queued':
                raise RuntimeError('Invalid pending reload status.')
            trigger = event.get('trigger')
            if trigger not in rules:
                raise RuntimeError('Unsupported reload trigger.')
            if event.get('affected_layers') != rules[trigger]:
                raise RuntimeError('Reload layer contract mismatch.')
            if not isinstance(event.get('metadata'), dict):
                raise RuntimeError('Invalid reload metadata.')
            operation = event.get('operation_id')
            if operation is None:
                operation = 'event:' + event_id
            operation = _validate_governance_operation_id(operation)
            if operations[operation] != 1:
                raise RuntimeError('Duplicate operation identity.')
            previous = receipts.get(operation)
            if previous is not None:
                completed = previous.get('event')
                if previous.get('operation_type') != 'reload' or not isinstance(completed, dict) or completed.get('status') != 'processed' or (_processor_event_identity_v1(completed) != _processor_event_identity_v1(event)) or (completed.get('operation_id') != operation):
                    raise RuntimeError('Reload receipt conflict.')
                reconciled.append(completed)
                continue
        except (ValueError, TypeError, RuntimeError) as exc:
            failures.append({'event_id': event.get('event_id'), 'error': str(exc)})
            deferred_failures.append(original)
            continue
        now = datetime.now(timezone.utc).isoformat()
        event['operation_id'] = operation
        event['status'] = 'processed'
        event['processed_at'] = now
        event['reload_actions'] = []
        for layer in event['affected_layers']:
            state['layers'][layer] = {'last_reload_requested_at': now, 'status': 'refresh_requested'}
            event['reload_actions'].append({'layer': layer, 'action_requested': True})
        state['last_reload_at'] = now
        state['processed_count'] += 1
        receipts[operation] = {'operation_id': operation, 'workspace_id': workspace_id, 'operation_type': 'reload', 'status': 'completed', 'completed_at': now, 'event': event}
        save_reload_state(workspace_id, state)
        processed.append(event)
    retained.extend(deferred_failures)
    if retained != queue:
        save_reload_queue(workspace_id, retained)
    return {'ok': not failures and historical == 0, 'workspace_id': workspace_id, 'processed': len(processed), 'reconciled': len(reconciled), 'remaining': len(retained), 'events': processed + reconciled, 'failed': len(failures), 'failed_events': failures, 'historical_pending': historical, 'refresh_execution_certified': False}


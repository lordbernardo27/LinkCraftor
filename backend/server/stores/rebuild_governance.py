
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
import json

from backend.server.stores.active_phrase_set_store import load_active_phrase_set, save_active_phrase_set
from backend.server.stores.reload_governance import queue_reload_event


DATA_DIR = Path("backend/server/data/rebuild_governance")
DATA_DIR.mkdir(parents=True, exist_ok=True)


REBUILD_RULES_V2 = {'version': 'rebuild_governance_v2', 'primary_mode': 'event_driven_rebuild', 'secondary_mode': 'stale_safety_sweep', 'sweep_interval_seconds': 180, 'manual_rebuild_enabled': True, 'upload_triggers_rebuild': True, 'clear_session_runs_stale_detector': True, 'reload_runs_stale_detector': True, 'rules': {'document_changed': ['document_structure', 'active_phrase_set', 'rb2_runtime', 'editor_repaint'], 'extractor_changed': ['rb2_runtime', 'editor_repaint'], 'semantic_repair_changed': ['rb2_runtime', 'editor_repaint'], 'guard_changed': ['guarded_candidate_set', 'rb2_runtime', 'editor_repaint'], 'scorer_changed': ['rb2_runtime', 'editor_repaint'], 'source_membership_changed': ['active_phrase_set', 'rb2_runtime', 'editor_repaint'], 'upload_pool_changed': ['rb2_runtime', 'editor_repaint'], 'target_pool_changed': ['active_target_pool', 'target_resolution_map', 'rb2_runtime', 'editor_repaint'], 'url_source_changed': ['target_resolution_map', 'active_target_pool', 'rb2_runtime', 'editor_repaint'], 'highlight_selection_changed': ['selected_highlight_candidates', 'rb2_runtime', 'editor_repaint'], 'highlight_density_changed': ['highlight_count_allocation', 'rb2_runtime', 'editor_repaint'], 'runtime_changed': ['rb2_runtime', 'editor_repaint'], 'frontend_editor_changed': ['editor_state', 'editor_repaint'], 'decision_intelligence_changed': ['decision_knowledge_cache', 'dis_rejection_pattern_cache', 'rb2_runtime', 'editor_repaint']}}


@dataclass
class RebuildEvent:
    workspace_id: str
    trigger: str
    affected_layers: List[str]
    status: str = "queued"
    created_at: str = ""
    metadata: Dict[str, Any] | None = None

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if not data["created_at"]:
            data["created_at"] = datetime.now(timezone.utc).isoformat()
        if data["metadata"] is None:
            data["metadata"] = {}
        return data


def _queue_path(workspace_id: str) -> Path:
    safe = str(workspace_id or "default").replace("/", "_").replace("\\", "_")
    return DATA_DIR / f"rebuild_queue_{safe}.json"


def _state_path(workspace_id: str) -> Path:
    safe = str(workspace_id or "default").replace("/", "_").replace("\\", "_")
    return DATA_DIR / f"rebuild_state_{safe}.json"


def load_rebuild_queue(workspace_id: str) -> List[Dict[str, Any]]:
    path = _queue_path(workspace_id)
    try:
        raw = path.read_text(encoding='utf-8')
    except FileNotFoundError:
        if path.exists() or path.is_symlink():
            raise RuntimeError('Existing rebuild queue cannot be accessed safely.')
        return []
    except (OSError, UnicodeError) as exc:
        raise RuntimeError('Existing rebuild queue is unreadable.') from exc
    try:
        data = json.loads(raw)
    except (ValueError, TypeError) as exc:
        raise RuntimeError('Existing rebuild queue contains invalid JSON.') from exc
    if not isinstance(data, list):
        raise RuntimeError('Existing rebuild queue must contain a list.')
    if any((not isinstance(item, dict) for item in data)):
        raise RuntimeError('Existing rebuild queue contains malformed records.')
    return data



from functools import wraps as _rebuild_wraps

def _rebuild_state_mutation(function):
    @_rebuild_wraps(function)
    def protected(workspace_id, *args, **kwargs):
        queue_path = _queue_path(workspace_id)
        lock_path = queue_path.with_name(
            queue_path.name + ".lock"
        )
        key = _rebuild_os.path.normcase(
            str(lock_path.resolve())
        )
        active = getattr(
            _REBUILD_QUEUE_LOCK_STATE,
            "active",
            set()
        )
        if key in active:
            return function(
                workspace_id, *args, **kwargs
            )
        with rebuild_queue_transaction_lock(workspace_id):
            return function(
                workspace_id, *args, **kwargs
            )
    return protected


@_rebuild_state_mutation
def save_rebuild_queue(workspace_id: str, queue: List[Dict[str, Any]]) -> None:
    import os
    import tempfile
    if not isinstance(queue, list):
        raise ValueError('Rebuild queue must be a list.')
    if any((not isinstance(item, dict) for item in queue)):
        raise ValueError('Rebuild queue contains malformed records.')
    path = _queue_path(workspace_id)
    payload = json.dumps(queue, indent=2, ensure_ascii=False, allow_nan=False)
    encoded = payload.encode('utf-8')
    expected = json.loads(payload)
    if expected != queue:
        raise ValueError('Rebuild queue serialization changed record content.')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        fd, filename = tempfile.mkstemp(prefix='.rebuild_queue_', suffix='.tmp', dir=path.parent)
        temporary_path = Path(filename)
        with os.fdopen(fd, 'wb') as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        if temporary_path.read_bytes() != encoded:
            raise RuntimeError('Rebuild queue temporary write verification failed.')
        os.replace(temporary_path, path)
        if path.read_bytes() != encoded:
            raise RuntimeError('Persisted rebuild queue readback verification failed.')
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()



# Workspace-scoped rebuild queue transaction protection.
# Persistent lock files are coordination metadata,
# not queue backups or recovery copies.

import threading as _rebuild_threading
import time as _rebuild_time
import os as _rebuild_os
from contextlib import contextmanager as _rebuild_contextmanager
from functools import wraps as _rebuild_wraps

_REBUILD_QUEUE_LOCKS = {}
_REBUILD_QUEUE_LOCKS_GUARD = _rebuild_threading.Lock()
_REBUILD_QUEUE_LOCK_STATE = _rebuild_threading.local()


@_rebuild_contextmanager
def rebuild_queue_transaction_lock(workspace_id: str):

    queue_path = _queue_path(workspace_id)

    lock_path = queue_path.with_name(
        queue_path.name + ".lock"
    )

    key = _rebuild_os.path.normcase(
        str(lock_path.resolve())
    )

    active = getattr(
        _REBUILD_QUEUE_LOCK_STATE,
        "active",
        None
    )

    if active is None:

        active = set()
        _REBUILD_QUEUE_LOCK_STATE.active = active

    # A nested mutation could overwrite the outer
    # transaction's queue snapshot. Reject it explicitly.

    if key in active:

        raise RuntimeError(
            "Nested rebuild queue mutation is not permitted."
        )

    with _REBUILD_QUEUE_LOCKS_GUARD:

        thread_lock = _REBUILD_QUEUE_LOCKS.get(key)

        if thread_lock is None:

            thread_lock = _rebuild_threading.Lock()
            _REBUILD_QUEUE_LOCKS[key] = thread_lock

    if not thread_lock.acquire(timeout=30):

        raise TimeoutError(
            "Rebuild queue thread lock timed out."
        )

    try:

        lock_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(lock_path, "a+b") as handle:

            acquired = False

            if _rebuild_os.name == "nt":

                import msvcrt

                deadline = _rebuild_time.monotonic() + 30

                while True:

                    handle.seek(0)

                    try:

                        msvcrt.locking(
                            handle.fileno(),
                            msvcrt.LK_NBLCK,
                            1
                        )

                        acquired = True
                        break

                    except OSError as exc:

                        if _rebuild_time.monotonic() >= deadline:

                            raise TimeoutError(
                                "Rebuild queue process lock timed out."
                            ) from exc

                        _rebuild_time.sleep(0.05)

            else:

                import fcntl

                deadline = _rebuild_time.monotonic() + 30

                while True:

                    try:

                        fcntl.flock(
                            handle.fileno(),
                            fcntl.LOCK_EX | fcntl.LOCK_NB
                        )

                        acquired = True
                        break

                    except BlockingIOError as exc:

                        if _rebuild_time.monotonic() >= deadline:

                            raise TimeoutError(
                                "Rebuild queue process lock timed out."
                            ) from exc

                        _rebuild_time.sleep(0.05)

            try:

                if lock_path.stat().st_size == 0:

                    handle.seek(0)
                    handle.write(b"\x00")
                    handle.flush()

                active.add(key)

                try:

                    yield

                finally:

                    active.remove(key)

            finally:

                if acquired:

                    if _rebuild_os.name == "nt":

                        handle.seek(0)

                        msvcrt.locking(
                            handle.fileno(),
                            msvcrt.LK_UNLCK,
                            1
                        )

                    else:

                        fcntl.flock(
                            handle.fileno(),
                            fcntl.LOCK_UN
                        )

    finally:

        thread_lock.release()


def _rebuild_queue_mutation(function):

    @_rebuild_wraps(function)
    def protected(workspace_id, *args, **kwargs):

        with rebuild_queue_transaction_lock(workspace_id):

            return function(
                workspace_id,
                *args,
                **kwargs
            )

    return protected


@_rebuild_queue_mutation
def queue_rebuild_event(workspace_id: str, trigger: str, metadata: Dict[str, Any] | None=None) -> Dict[str, Any]:
    affected_layers = REBUILD_RULES_V2['rules'].get(trigger, [])
    event = RebuildEvent(workspace_id=workspace_id, trigger=trigger, affected_layers=affected_layers, metadata=metadata or {}).to_dict()
    queue = load_rebuild_queue(workspace_id)
    import uuid
    event['event_id'] = uuid.uuid4().hex
    queue.append(event)
    save_rebuild_queue(workspace_id, queue)
    return event


def get_rebuild_state(workspace_id: str) -> Dict[str, Any]:
    path = _state_path(workspace_id)
    if path.is_symlink():
        raise RuntimeError('Unsafe persistence symlink.')
    try:
        raw = path.read_text(encoding='utf-8-sig')
    except FileNotFoundError:
        if path.exists() or path.is_symlink():
            raise RuntimeError('Persistence file inaccessible.')
        return {'workspace_id': workspace_id, 'rules_version': REBUILD_RULES_V2['version'], 'layer_versions': {}, 'last_sweep_at': None, 'stale_layers': []}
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
        raise RuntimeError('Rebuild state workspace mismatch.')
    versions = obj.get('layer_versions')
    if not isinstance(versions, dict):
        raise RuntimeError('Invalid rebuild layer versions.')
    if any((not isinstance(key, str) or type(value) is not int or value < 0 for key, value in versions.items())):
        raise RuntimeError('Invalid rebuild layer version.')
    if not isinstance(obj.get('stale_layers', []), list):
        raise RuntimeError('Invalid stale layer records.')
    return obj


@_rebuild_state_mutation
def save_rebuild_state(workspace_id: str, state: Dict[str, Any]) -> None:
    import os
    import tempfile
    if not isinstance(state, dict):
        raise ValueError('Invalid persistence container.')
    get_rebuild_state(workspace_id)
    path = _state_path(workspace_id)
    if path.is_symlink():
        raise RuntimeError('Unsafe persistence symlink.')
    payload = dict(state)
    if payload.get('workspace_id', workspace_id) != workspace_id:
        raise ValueError('Rebuild state workspace mismatch.')
    payload['workspace_id'] = workspace_id
    payload['rules_version'] = REBUILD_RULES_V2['version']
    obj = payload
    if obj.get('workspace_id') != workspace_id:
        raise RuntimeError('Rebuild state workspace mismatch.')
    versions = obj.get('layer_versions')
    if not isinstance(versions, dict):
        raise RuntimeError('Invalid rebuild layer versions.')
    if any((not isinstance(key, str) or type(value) is not int or value < 0 for key, value in versions.items())):
        raise RuntimeError('Invalid rebuild layer version.')
    if not isinstance(obj.get('stale_layers', []), list):
        raise RuntimeError('Invalid stale layer records.')
    encoded = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False).encode('utf-8')
    if json.loads(encoded) != payload:
        raise ValueError('Serialization changed record content.')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        fd, filename = tempfile.mkstemp(prefix='.rebuild_state_', suffix='.tmp', dir=path.parent)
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


@_rebuild_state_mutation
def mark_layer_rebuilt(
    workspace_id: str,
    layer: str,
    *,
    operation_id=None
) -> Dict[str, Any]:

    state = get_rebuild_state(workspace_id)

    if not isinstance(layer, str) or not layer.strip():
        raise ValueError("Invalid rebuild layer.")

    receipts = _governance_receipts_v1(state)

    if operation_id is not None:
        operation_id = _validate_governance_operation_id(
            operation_id
        )

        previous = receipts.get(operation_id)

        if previous is not None:
            if (
                previous.get("operation_type") != "layer_rebuild"
                or previous.get("layer") != layer
            ):
                raise RuntimeError(
                    "Rebuild operation identity conflict."
                )

            return state

    versions = state.setdefault("layer_versions", {})
    current = versions.get(layer, 0)

    if type(current) is not int or current < 0:
        raise RuntimeError("Invalid existing layer version.")

    versions[layer] = current + 1

    now = datetime.now(timezone.utc).isoformat()
    state["last_updated_at"] = now

    if operation_id is not None:
        receipts[operation_id] = {
            "operation_id": operation_id,
            "workspace_id": workspace_id,
            "operation_type": "layer_rebuild",
            "layer": layer,
            "layer_version": versions[layer],
            "status": "completed",
            "completed_at": now,
        }

    save_rebuild_state(workspace_id, state)
    return state


@_rebuild_state_mutation
def detect_stale_layers(workspace_id: str) -> Dict[str, Any]:
    state = get_rebuild_state(workspace_id)
    versions = state.get('layer_versions', {}) or {}
    stale = []
    dependency_pairs = [('active_target_pool', 'rb2_runtime'), ('rb2_runtime', 'editor_repaint')]
    for source, derived in dependency_pairs:
        source_v = int(versions.get(source, 0) or 0)
        derived_v = int(versions.get(derived, 0) or 0)
        if source_v > derived_v:
            stale.append({'source_layer': source, 'derived_layer': derived, 'source_version': source_v, 'derived_version': derived_v})
    state['stale_layers'] = stale
    state['last_sweep_at'] = datetime.now(timezone.utc).isoformat()
    save_rebuild_state(workspace_id, state)
    return {'workspace_id': workspace_id, 'is_stale': bool(stale), 'stale_layers': stale, 'rules_version': REBUILD_RULES_V2['version']}


def queue_stale_repair_if_needed(workspace_id: str) -> Dict[str, Any]:
    report = detect_stale_layers(workspace_id)

    if not report["is_stale"]:
        return {
            "workspace_id": workspace_id,
            "queued": False,
            "reason": "no_stale_layers_detected",
            "report": report,
        }

    event = queue_rebuild_event(
        workspace_id=workspace_id,
        trigger="runtime_changed",
        metadata={
            "source": "stale_detector",
            "stale_layers": report["stale_layers"],
        },
    )

    return {
        "workspace_id": workspace_id,
        "queued": True,
        "event": event,
        "report": report,
    }



def run_stale_safety_sweep(workspace_id: str) -> Dict[str, Any]:
    """
    3-minute stale safety sweep.

    This does NOT blindly rebuild everything.
    It detects stale layer mismatches and queues repair only when needed.
    """

    result = queue_stale_repair_if_needed(workspace_id)

    return {
        "workspace_id": workspace_id,
        "mode": "stale_safety_sweep",
        "interval_seconds": REBUILD_RULES_V2["sweep_interval_seconds"],
        "blind_full_rebuild": False,
        "result": result,
    }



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


@_rebuild_queue_mutation
def process_rebuild_queue(workspace_id: str, limit: int=20) -> Dict[str, Any]:
    """Process rebuild events under the existing transaction lock.

Failed events remain queued. Successfully checkpointed
builder and layer-state operations are not repeated during
ordinary retries. State-only layers retain their existing
lightweight governance behavior.
"""
    queue = load_rebuild_queue(workspace_id)
    if not queue:
        return {'ok': True, 'workspace_id': workspace_id, 'processed': 0, 'failed': 0, 'remaining': 0, 'events': [], 'failed_events': [], 'reload_event': None}
    limit = max(1, int(limit or 20))
    processed_events = []
    failed_events = []
    ready_for_reload = []
    known_layers = {layer for layers in REBUILD_RULES_V2['rules'].values() for layer in layers} | {'upload_phrase_pool', 'upload_phrase_pool_scores'}
    builder_layers = {'active_phrase_set'}

    def timestamp():
        return datetime.now(timezone.utc).isoformat()

    def validate_mapping_result(result, operation):
        if not isinstance(result, dict) or not result:
            raise RuntimeError(f'{operation} returned an invalid result.')
        if 'ok' in result and result['ok'] is not True:
            raise RuntimeError(f'{operation} reported unsuccessful execution.')
        if 'success' in result and result['success'] is not True:
            raise RuntimeError(f'{operation} reported unsuccessful execution.')
        if result.get('error') or result.get('errors'):
            raise RuntimeError(f'{operation} returned failure evidence.')
        status = str(result.get('status', '')).strip().lower()
        if status in {'failed', 'failure', 'error', 'rejected', 'blocked', 'cancelled', 'canceled'}:
            raise RuntimeError(f'{operation} returned failure status: {status}')
        if 'workspace_id' in result and result['workspace_id'] != workspace_id:
            raise RuntimeError(f'{operation} returned a different workspace.')
        return result

    def checkpoint():
        save_rebuild_queue(workspace_id, queue)

    def record_failure(event, operation, error, layer=None):
        record = {'operation': operation, 'error': str(error), 'failed_at': timestamp()}
        if layer is not None:
            record['layer'] = layer
        event.setdefault('errors', []).append(record)
        event['status'] = 'retry_pending'
        event['last_failed_at'] = record['failed_at']
        checkpoint()
        failed_events.append(event)
    historical = 0
    attempted = 0
    from collections import Counter
    identities = Counter((event.get('event_id') for event in queue if isinstance(event.get('event_id'), str)))
    for event in queue:
        if event.get('event_id') is None:
            historical += 1
            continue
        if attempted >= limit:
            continue
        attempted += 1
        try:
            event_id = _validate_processor_event_id_v1(event)
            if identities[event_id] != 1:
                raise RuntimeError('Duplicate rebuild event identity.')
        except (ValueError, RuntimeError) as exc:
            record_failure(event, 'event_identity', exc)
            continue
        state = get_rebuild_state(workspace_id)
        receipts = _governance_receipts_v1(state)
        previous = receipts.get('rebuild:' + event_id)
        if previous is not None:
            completed = previous.get('event')
            if previous.get('operation_type') != 'rebuild' or not isinstance(completed, dict) or _processor_event_identity_v1(completed) != _processor_event_identity_v1(event):
                record_failure(event, 'receipt_validation', 'Rebuild receipt identity conflict.')
                continue
            event.update(completed)
            processed_events.append(event)
            continue
        event['attempt_count'] = int(event.get('attempt_count', 0) or 0) + 1
        previous_errors = event.pop('errors', [])
        if previous_errors:
            event.setdefault('failure_history', []).append({'attempt': event['attempt_count'] - 1, 'errors': previous_errors})
        event['errors'] = []
        event['status'] = 'queued'
        event.pop('processed_at', None)
        if event.get('workspace_id') != workspace_id:
            record_failure(event, 'workspace_validation', 'Queue event workspace identity mismatch.')
            continue
        layers = event.get('affected_layers')
        if not isinstance(layers, list) or any((not isinstance(layer, str) or layer not in known_layers for layer in layers)) or len(set(layers)) != len(layers):
            record_failure(event, 'layer_validation', 'Invalid or unsupported affected layer list.')
            continue
        progress = event.setdefault('rebuild_progress_v1', {})
        valid_progress = isinstance(progress, dict) and all((name in layers and isinstance(item, dict) and isinstance(item.get('builder_completed', False), bool) and isinstance(item.get('layer_marked', False), bool) and (not item.get('layer_marked', False) or item.get('builder_completed', False)) for name, item in progress.items()))
        if not valid_progress:
            record_failure(event, 'checkpoint_validation', 'Invalid persisted rebuild progress.')
            continue
        event_failed = False
        for layer in layers:
            if layer in {'upload_phrase_pool', 'upload_phrase_pool_scores'}:
                event.setdefault('retired_layers', [])
                if layer not in event['retired_layers']:
                    event['retired_layers'].append(layer)
                checkpoint()
                continue
            entry = progress.setdefault(layer, {})
            if not entry.get('builder_completed', False):
                try:
                    if layer == 'active_phrase_set':
                        from backend.server.stores.active_phrase_set_store import normalize_active_phrase_membership_v1
                        builder_result = validate_mapping_result(normalize_active_phrase_membership_v1(workspace_id), 'active_phrase_set saver')
                    else:
                        builder_result = None
                except Exception as exc:
                    record_failure(event, 'builder_execution', exc, layer=layer)
                    event_failed = True
                    break
                entry['builder_completed'] = True
                entry['ran_builder'] = layer in builder_layers
                entry['result_keys'] = sorted(builder_result.keys()) if isinstance(builder_result, dict) else []
                entry['builder_completed_at'] = timestamp()
                checkpoint()
            if not entry.get('layer_marked', False):
                try:
                    validate_mapping_result(mark_layer_rebuilt(workspace_id, layer, operation_id='layer:' + event_id + ':' + layer), 'layer-state persistence')
                except Exception as exc:
                    record_failure(event, 'layer_state_update', exc, layer=layer)
                    event_failed = True
                    break
                entry['layer_marked'] = True
                entry['layer_marked_at'] = timestamp()
                checkpoint()
        event['builder_results'] = [{'layer': layer, 'ran_builder': entry.get('ran_builder', False), 'result_ok': bool(entry.get('builder_completed') and entry.get('layer_marked')), 'result_keys': entry.get('result_keys', []), 'execution_mode': 'builder' if layer in builder_layers else 'state_update_only'} for layer, entry in progress.items() if layer not in {'upload_phrase_pool', 'upload_phrase_pool_scores'}]
        event['builder_results'].extend(({'layer': retired_layer, 'ran_builder': False, 'result_ok': None, 'execution_mode': 'retired_not_executed'} for retired_layer in event.get('retired_layers', [])))
        if event_failed:
            checkpoint()
            continue
        event['status'] = 'awaiting_reload'
        checkpoint()
        ready_for_reload.append(event)
    reload_event = None
    for event in ready_for_reload:
        event_id = _validate_processor_event_id_v1(event)
        legitimate_layers = [layer for layer in event['affected_layers'] if layer not in {'upload_phrase_pool', 'upload_phrase_pool_scores'}]
        try:
            if legitimate_layers:
                reload_event = validate_mapping_result(queue_reload_event(workspace_id=workspace_id, trigger='rebuild_processed', metadata={'source': 'rebuild_queue_processor', 'rebuild_event_id': event_id}, operation_id='reload_for:' + event_id), 'reload event submission')
                if reload_event.get('workspace_id') != workspace_id or reload_event.get('operation_id') != 'reload_for:' + event_id or reload_event.get('status') not in {'queued', 'processed'}:
                    raise RuntimeError('Reload handoff not confirmed.')
                event['reload_handoff_confirmed'] = True
                event['reload_event_id'] = reload_event['event_id']
            else:
                event['reload_handoff_confirmed'] = False
                event['reload_disposition'] = 'not_required_retired_or_empty_event'
        except Exception as exc:
            record_failure(event, 'reload_submission', exc)
            continue
        event['status'] = 'processed'
        event['processed_at'] = timestamp()
        state = get_rebuild_state(workspace_id)
        receipts = _governance_receipts_v1(state)
        operation = 'rebuild:' + event_id
        if operation in receipts:
            raise RuntimeError('Unexpected existing rebuild receipt.')
        receipts[operation] = {'operation_id': operation, 'workspace_id': workspace_id, 'operation_type': 'rebuild', 'status': 'completed', 'completed_at': event['processed_at'], 'event': dict(event)}
        save_rebuild_state(workspace_id, state)
        processed_events.append(event)
    completed = {id(event) for event in processed_events}
    remaining = [event for event in queue if id(event) not in completed]
    failed_ids = {id(event) for event in failed_events}
    remaining.sort(key=lambda event: id(event) in failed_ids)
    save_rebuild_queue(workspace_id, remaining)
    return {'ok': not failed_events and historical == 0, 'historical_pending': historical, 'workspace_id': workspace_id, 'processed': len(processed_events), 'failed': len(failed_events), 'remaining': len(remaining), 'events': processed_events, 'failed_events': failed_events, 'reload_event': reload_event}

def _session_clear_intent_path_v1(workspace_id):

    import re

    if (
        not isinstance(workspace_id, str)
        or re.fullmatch(
            r"[A-Za-z0-9_-]+", workspace_id
        ) is None
    ):
        raise ValueError("Invalid session-clear workspace.")

    return DATA_DIR / (
        f"session_clear_intent_{workspace_id}.json"
    )


def _validate_session_clear_intent_v1(workspace_id, intent):

    import re

    if not isinstance(intent, dict):
        raise ValueError("Invalid session-clear intent.")

    if intent.get("schema") != "session_clear_intent_v1":
        raise ValueError("Invalid session-clear intent schema.")

    if intent.get("workspace_id") != workspace_id:
        raise ValueError("Session-clear workspace mismatch.")

    operation_id = intent.get("operation_id")

    if (
        not isinstance(operation_id, str)
        or re.fullmatch(
            r"[0-9a-f]{32}", operation_id
        ) is None
    ):
        raise ValueError("Invalid session-clear operation identity.")

    if intent.get("status") not in {
        "cleanup_pending",
        "notification_pending",
        "completed",
    }:
        raise ValueError("Invalid session-clear operation status.")

    for field in ("created_at", "updated_at"):

        if (
            not isinstance(intent.get(field), str)
            or not intent[field]
        ):
            raise ValueError(
                "Invalid intent timestamp: " + field
            )

    document_ids = intent.get("original_document_ids")

    if (
        not isinstance(document_ids, list)
        or any(
            not isinstance(item, str)
            or not item
            for item in document_ids
        )
        or len(set(document_ids)) != len(document_ids)
    ):
        raise ValueError("Invalid original document membership.")

    fingerprint = intent.get("session_artifact_sha256")

    if fingerprint is not None:

        if (
            not isinstance(fingerprint, str)
            or re.fullmatch(
                r"[0-9a-f]{64}", fingerprint
            ) is None
        ):
            raise ValueError("Invalid session artifact fingerprint.")

    if intent.get("status") == "completed":

        if intent.get("rebuild_event_id") != operation_id:
            raise ValueError("Missing notification confirmation.")

    return dict(intent)


def load_session_clear_intent_v1(workspace_id):

    path = _session_clear_intent_path_v1(workspace_id)

    if path.is_symlink():
        raise RuntimeError("Session-clear intent symlink prohibited.")

    try:

        raw = path.read_text(encoding="utf-8")

    except FileNotFoundError:

        if path.exists() or path.is_symlink():
            raise RuntimeError("Intent cannot be accessed safely.")

        return None

    def reject_duplicates(pairs):

        result = {}

        for key, value in pairs:

            if key in result:
                raise ValueError(
                    "Duplicate intent field: " + key
                )

            result[key] = value

        return result

    def reject_constant(value):
        raise ValueError("Invalid JSON constant: " + value)

    intent = json.loads(
        raw,
        object_pairs_hook=reject_duplicates,
        parse_constant=reject_constant
    )

    return _validate_session_clear_intent_v1(
        workspace_id, intent
    )


def save_session_clear_intent_v1(workspace_id, intent):

    import os
    import tempfile

    path = _session_clear_intent_path_v1(workspace_id)

    payload = _validate_session_clear_intent_v1(
        workspace_id, intent
    )

    current = load_session_clear_intent_v1(workspace_id)

    if current is None:

        if payload["status"] != "cleanup_pending":
            raise RuntimeError("New intent must begin pending cleanup.")

    elif current["operation_id"] == payload["operation_id"]:

        allowed = {
            "cleanup_pending": {
                "cleanup_pending",
                "notification_pending",
            },
            "notification_pending": {
                "notification_pending",
                "completed",
            },
            "completed": {
                "completed",
            },
        }

        if payload["status"] not in allowed[current["status"]]:
            raise RuntimeError("Invalid intent state transition.")

        for field in (
            "schema",
            "workspace_id",
            "operation_id",
            "created_at",
            "original_document_ids",
            "session_artifact_sha256",
        ):

            if current[field] != payload[field]:
                raise RuntimeError(
                    "Immutable intent field changed: " + field
                )

    else:

        if (
            current["status"] != "completed"
            or payload["status"] != "cleanup_pending"
        ):
            raise RuntimeError(
                "Unresolved cleanup intent cannot be replaced."
            )

    if current == payload:
        return current

    encoded = json.dumps(
        payload,
        indent=2,
        ensure_ascii=False,
        allow_nan=False
    ).encode("utf-8")

    path.parent.mkdir(parents=True, exist_ok=True)

    temporary = None

    try:

        fd, filename = tempfile.mkstemp(
            prefix=".session_clear_intent_",
            suffix=".tmp",
            dir=path.parent
        )

        temporary = Path(filename)

        with os.fdopen(fd, "wb") as handle:

            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())

        if temporary.read_bytes() != encoded:
            raise RuntimeError("Intent staged write mismatch.")

        os.replace(temporary, path)

        if path.read_bytes() != encoded:
            raise RuntimeError("Intent physical readback mismatch.")

        saved = load_session_clear_intent_v1(workspace_id)

        if saved != payload:
            raise RuntimeError("Intent semantic readback mismatch.")

        return saved

    finally:

        if temporary is not None and temporary.exists():
            temporary.unlink()


def submit_session_clear_rebuild_locked_v1(
    workspace_id,
    operation_id
):

    import re

    if (
        not isinstance(operation_id, str)
        or re.fullmatch(
            r"[0-9a-f]{32}", operation_id
        ) is None
    ):
        raise ValueError("Invalid cleanup operation identity.")

    intent = load_session_clear_intent_v1(workspace_id)

    if (
        intent is None
        or intent["operation_id"] != operation_id
        or intent["status"] not in {
            "notification_pending",
            "completed",
        }
    ):
        raise RuntimeError(
            "Session-clear notification is not authorized."
        )

    metadata = {
        "source": "clear_session",
        "reason": "session_cleared",
        "cleanup_operation_id": operation_id,
    }

    def validate_event(event, statuses):

        if (
            not isinstance(event, dict)
            or event.get("workspace_id") != workspace_id
            or event.get("event_id") != operation_id
            or event.get("trigger") != "document_changed"
            or event.get("metadata") != metadata
            or event.get("status") not in statuses
        ):
            raise RuntimeError(
                "Conflicting session-clear event identity."
            )

        return dict(event)

    state = get_rebuild_state(workspace_id)

    receipts = state.get("operation_receipts_v1", {})

    if not isinstance(receipts, dict):
        raise RuntimeError("Invalid rebuild receipts.")

    receipt_key = "rebuild:" + operation_id

    queue = load_rebuild_queue(workspace_id)

    matches = [
        event for event in queue
        if event.get("event_id") == operation_id
    ]

    if len(matches) > 1:
        raise RuntimeError("Duplicate cleanup event identity.")

    if matches:
        validate_event(
            matches[0],
            {
                "queued",
                "retry_pending",
                "awaiting_reload",
                "processed",
            }
        )

    if receipt_key in receipts:

        receipt = receipts[receipt_key]

        if (
            not isinstance(receipt, dict)
            or receipt.get("operation_id") != receipt_key
            or receipt.get("workspace_id") != workspace_id
            or receipt.get("operation_type") != "rebuild"
            or receipt.get("status") != "completed"
        ):
            raise RuntimeError("Invalid cleanup completion receipt.")

        return validate_event(
            receipt.get("event"),
            {"processed"}
        )

    if matches:

        if matches[0].get("status") == "processed":
            raise RuntimeError(
                "Processed cleanup event lacks completion receipt."
            )

        return dict(matches[0])

    if intent["status"] == "completed":
        raise RuntimeError(
            "Confirmed cleanup notification evidence missing."
        )

    affected_layers = list(
        REBUILD_RULES_V2["rules"]["document_changed"]
    )

    if not affected_layers:
        raise RuntimeError("Cleanup rebuild rules unavailable.")

    event = RebuildEvent(
        workspace_id=workspace_id,
        trigger="document_changed",
        affected_layers=affected_layers,
        metadata=metadata
    ).to_dict()

    event["event_id"] = operation_id

    validate_event(event, {"queued"})

    queue.append(event)

    save_rebuild_queue(workspace_id, queue)

    stored = [
        item for item in load_rebuild_queue(workspace_id)
        if item.get("event_id") == operation_id
    ]

    if len(stored) != 1:
        raise RuntimeError(
            "Cleanup notification readback unconfirmed."
        )

    return validate_event(stored[0], {"queued"})

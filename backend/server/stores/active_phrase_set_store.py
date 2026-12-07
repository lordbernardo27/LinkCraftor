from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


def _data_dir() -> Path:
    here = Path(__file__).resolve()
    server_dir = here.parents[1]  # .../backend/server
    return server_dir / "data"


def _ws_safe(ws: str) -> str:
    raw = (ws or "default").strip()
    if not raw:
        return "default"
    if raw.lower() == "default":
        return "default"
    if raw.lower().startswith("ws_"):
        return raw

    s = raw.lower()
    s = s.replace(".", "_").replace("-", "_").replace(" ", "_")
    s = re.sub(r"[^a-z0-9_]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    if not s:
        s = "workspace"
    return f"ws_{s}"[:80]


def _active_phrase_set_path(workspace_id: str) -> Path:
    ws = _ws_safe(workspace_id)
    return _data_dir() / "phrase_pools" / "active" / f"active_phrase_set_{ws}.json"


def _default_obj(workspace_id: str) -> Dict[str, Any]:
    ws = _ws_safe(workspace_id)
    return {
        "workspace_id": ws,
        "type": "active_phrase_set",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "active_document_ids": [],
        "active_draft_ids": [],
        "active_live_domain_urls": [],
        "active_imported_urls": [],
    }



def _validate_active_phrase_membership(workspace_id, obj):

    if not isinstance(obj, dict):

        raise ValueError(
            "Active Phrase Set must contain a dictionary."
        )

    expected_workspace = _ws_safe(workspace_id)

    if (
        "workspace_id" in obj
        and obj["workspace_id"] != expected_workspace
    ):

        raise ValueError(
            "Active Phrase Set workspace identity mismatch."
        )

    if (
        "type" in obj
        and obj["type"] != "active_phrase_set"
    ):

        raise ValueError(
            "Invalid Active Phrase Set type."
        )

    # Do not mutate the caller's dictionary.

    normalized = dict(obj)

    aliases = {
        "active_document_ids": "active_upload_ids",
        "active_imported_urls": "active_import_ids",
    }

    keys = (
        "active_document_ids",
        "active_draft_ids",
        "active_live_domain_urls",
        "active_imported_urls",
    )

    for canonical, legacy in aliases.items():

        if legacy not in normalized:
            continue

        raw_legacy = normalized[legacy]

        if (
            not isinstance(raw_legacy, list)
            or any(
                not isinstance(item, str)
                for item in raw_legacy
            )
        ):

            raise ValueError(
                f"Invalid legacy membership: {legacy}"
            )

        if canonical not in normalized:

            normalized[canonical] = raw_legacy

        else:

            canonical_value = normalized[canonical]

            if not isinstance(canonical_value, list):

                raise ValueError(
                    f"Invalid membership: {canonical}"
                )

            if canonical_value != raw_legacy:

                raise ValueError(
                    f"Conflicting membership aliases: {canonical}"
                )

    for key in keys:

        raw = normalized.get(key, [])

        if not isinstance(raw, list):

            raise ValueError(
                f"Membership field must contain a list: {key}"
            )

        if any(
            not isinstance(value, str)
            for value in raw
        ):

            raise ValueError(
                f"Membership values must be strings: {key}"
            )

        normalized[key] = [
            value.strip()
            for value in raw
            if value.strip()
        ]

    if "updated_at" in normalized:

        updated_at = normalized["updated_at"]

        if (
            updated_at is not None
            and not isinstance(updated_at, str)
        ):

            raise ValueError(
                "Invalid Active Phrase Set timestamp."
            )

    return normalized

def load_active_phrase_set(workspace_id: str) -> Dict[str, Any]:
    path = _active_phrase_set_path(workspace_id)
    if path.is_symlink():
        raise RuntimeError('Active Phrase Set symbolic links are not permitted.')
    try:
        raw = path.read_text(encoding='utf-8')
    except FileNotFoundError:
        if path.exists() or path.is_symlink():
            raise RuntimeError('Existing Active Phrase Set cannot be accessed.')
        return _default_obj(workspace_id)
    except (OSError, UnicodeError) as exc:
        raise RuntimeError('Existing Active Phrase Set is unreadable.') from exc
    try:
        obj = json.loads(raw)
        normalized = _validate_active_phrase_membership(workspace_id, obj)
    except (ValueError, TypeError) as exc:
        raise RuntimeError('Existing Active Phrase Set is invalid.') from exc
    base = _default_obj(workspace_id)
    for key in ('active_document_ids', 'active_draft_ids', 'active_live_domain_urls', 'active_imported_urls'):
        base[key] = normalized[key]
    base['updated_at'] = normalized.get('updated_at') or base['updated_at']
    return base


import threading as _membership_threading

_MEMBERSHIP_LOCAL = _membership_threading.local()
_MEMBERSHIP_MUTEX_GUARD = _membership_threading.Lock()
_MEMBERSHIP_MUTEXES = {}

def active_phrase_membership_transaction_v1(workspace_id):
    import os
    import time
    from contextlib import contextmanager
    raw_ws = str(workspace_id or '').strip()
    if not re.fullmatch(r'[A-Za-z0-9_-]+', raw_ws):
        raise ValueError('Invalid membership workspace identity.')
    ws = _ws_safe(workspace_id)
    if not re.fullmatch(r'[A-Za-z0-9_-]+', ws):
        raise ValueError('Invalid normalized workspace identity.')
    membership_path = _active_phrase_set_path(workspace_id)
    lock_path = membership_path.with_suffix('.lock').absolute()
    key = os.path.normcase(str(lock_path))

    @contextmanager
    def transaction():
        active = getattr(_MEMBERSHIP_LOCAL, 'active', None)
        if active is None:
            active = set()
            _MEMBERSHIP_LOCAL.active = active
        if key in active:
            yield
            return
        with _MEMBERSHIP_MUTEX_GUARD:
            mutex = _MEMBERSHIP_MUTEXES.setdefault(key, _membership_threading.RLock())
        if not mutex.acquire(timeout=30):
            raise TimeoutError('Membership thread lock timeout.')
        try:
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            if lock_path.is_symlink():
                raise RuntimeError('Invalid lock path.')
            with lock_path.open('a+b') as handle:
                acquired = False
                deadline = time.monotonic() + 30
                try:
                    if os.name == 'nt':
                        import msvcrt
                        while not acquired:
                            try:
                                handle.seek(0)
                                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                                acquired = True
                            except OSError:
                                if time.monotonic() >= deadline:
                                    raise TimeoutError('Membership process lock timeout.')
                                time.sleep(0.05)
                    else:
                        import fcntl
                        while not acquired:
                            try:
                                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                                acquired = True
                            except BlockingIOError:
                                if time.monotonic() >= deadline:
                                    raise TimeoutError('Membership process lock timeout.')
                                time.sleep(0.05)
                    handle.seek(0, os.SEEK_END)
                    if handle.tell() == 0:
                        handle.write(b'\x00')
                        handle.flush()
                    active.add(key)
                    try:
                        yield
                    finally:
                        active.discard(key)
                finally:
                    if acquired:
                        if os.name == 'nt':
                            handle.seek(0)
                            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                        else:
                            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        finally:
            mutex.release()
    return transaction()

def save_active_phrase_set(workspace_id: str, obj: Dict[str, Any]) -> Dict[str, Any]:
    with active_phrase_membership_transaction_v1(workspace_id):
        import os
        import tempfile
        normalized = _validate_active_phrase_membership(workspace_id, obj)
        path = _active_phrase_set_path(workspace_id)
        if path.is_symlink():
            raise RuntimeError('Active Phrase Set symbolic links are not permitted.')
        load_active_phrase_set(workspace_id)
        base = _default_obj(workspace_id)
        for key in ('active_document_ids', 'active_draft_ids', 'active_live_domain_urls', 'active_imported_urls'):
            base[key] = list(dict.fromkeys(normalized[key]))
        base['updated_at'] = datetime.now(timezone.utc).isoformat()
        encoded = json.dumps(base, ensure_ascii=False, indent=2, allow_nan=False).encode('utf-8')
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = None
        try:
            fd, filename = tempfile.mkstemp(prefix='.active_phrase_set_', suffix='.tmp', dir=path.parent)
            temporary_path = Path(filename)
            with os.fdopen(fd, 'wb') as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            if temporary_path.read_bytes() != encoded:
                raise RuntimeError('Temporary Active Phrase Set verification failed.')
            os.replace(temporary_path, path)
            if path.read_bytes() != encoded:
                raise RuntimeError('Persisted Active Phrase Set verification failed.')
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()
        return base

def normalize_active_phrase_membership_v1(workspace_id):
    with active_phrase_membership_transaction_v1(workspace_id):
        current = load_active_phrase_set(workspace_id)
        path = _active_phrase_set_path(workspace_id)

        keys = (
            "active_document_ids",
            "active_draft_ids",
            "active_live_domain_urls",
            "active_imported_urls",
        )

        expected = {
            key: list(dict.fromkeys(current[key]))
            for key in keys
        }

        if path.exists():
            raw = json.loads(path.read_text(encoding="utf-8"))
            _validate_active_phrase_membership(workspace_id, raw)

            canonical = (
                raw.get("workspace_id") == _ws_safe(workspace_id)
                and raw.get("type") == "active_phrase_set"
                and all(raw.get(key) == expected[key] for key in keys)
                and "active_upload_ids" not in raw
                and "active_import_ids" not in raw
            )

            if canonical:
                return current

        saved = save_active_phrase_set(workspace_id, current)

        if any(saved.get(key) != expected[key] for key in keys):
            raise RuntimeError("Membership normalization mismatch.")

        return saved

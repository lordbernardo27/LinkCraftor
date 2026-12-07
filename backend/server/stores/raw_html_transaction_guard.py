"""Shared, fail-closed Raw HTML transactional persistence."""

from __future__ import annotations

import copy
import hashlib
import json
import re
import time
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from urllib.parse import urlsplit

from backend.server.stores import raw_website_html_store as canonical



# Private transaction authorization, scoped to one execution context.
_ACTIVE_CANONICAL_SAVE = ContextVar(
    "raw_html_authorized_save_workspace",
    default=None,
)


def _require_authorized_canonical_save(workspace_id):
    if _ACTIVE_CANONICAL_SAVE.get() != workspace_id:
        raise PermissionError(
            "Raw HTML direct save denied: "
            "use commit_raw_html_records_v1"
        )


def _validate_workspace(workspace_id):
    if (
        not isinstance(workspace_id, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]+", workspace_id)
    ):
        raise ValueError("Noncanonical workspace ID")


def _validate_record(workspace_id, html_id, record):
    if not isinstance(record, dict):
        raise ValueError("Raw HTML record must be an object")

    url = record.get("url")
    html = record.get("html")

    if (
        record.get("html_id") != html_id
        or record.get("workspace_id") != workspace_id
        or not isinstance(url, str)
        or not url.strip()
        or canonical.html_id_for_url_v1(url) != html_id
        or not isinstance(html, str)
        or not html.strip()
    ):
        raise ValueError("Raw HTML identity/content mismatch")

    digest = record.get("html_sha256")
    if digest is not None:
        expected = hashlib.sha256(
            html.encode("utf-8")
        ).hexdigest()

        if digest != expected:
            raise ValueError("Raw HTML SHA-256 mismatch")

    if "html_length" in record:
        if record["html_length"] != len(html):
            raise ValueError("Raw HTML character length mismatch")

    if "byte_length" in record:
        if record["byte_length"] != len(
            html.encode("utf-8")
        ):
            raise ValueError("Raw HTML byte length mismatch")


def _equivalent(old, new):
    a = copy.deepcopy(old)
    b = copy.deepcopy(new)
    a.pop("captured_at_utc", None)
    b.pop("captured_at_utc", None)
    return a == b


@contextmanager
def _workspace_lock(workspace_id, *, timeout=10.0):
    """Cross-process lock; Windows and POSIX supported."""
    _validate_workspace(workspace_id)

    store_path = canonical._store_path_v1(workspace_id)
    lock_path = store_path.with_name(
        store_path.name + ".lock"
    )

    with open(lock_path, "a+b") as handle:
        if handle.seek(0, 2) == 0:
            handle.write(b"\0")
            handle.flush()

        start = time.monotonic()

        if __import__("os").name == "nt":
            import msvcrt

            def acquire():
                handle.seek(0)
                msvcrt.locking(
                    handle.fileno(),
                    msvcrt.LK_NBLCK,
                    1,
                )

            def release():
                handle.seek(0)
                msvcrt.locking(
                    handle.fileno(),
                    msvcrt.LK_UNLCK,
                    1,
                )
        else:
            import fcntl

            def acquire():
                fcntl.flock(
                    handle.fileno(),
                    fcntl.LOCK_EX | fcntl.LOCK_NB,
                )

            def release():
                fcntl.flock(
                    handle.fileno(),
                    fcntl.LOCK_UN,
                )

        while True:
            try:
                acquire()
                break
            except (OSError, BlockingIOError):
                if time.monotonic() - start >= timeout:
                    raise TimeoutError(
                        "Raw HTML workspace lock timeout"
                    )
                time.sleep(0.025)

        try:
            yield
        finally:
            release()


def commit_raw_html_records_v1(
    workspace_id,
    records,
):
    """Insert-only transactional merge with conflict rejection.

    Existing records are never replaced or deleted.
    All writers using this function share the same lock.
    """
    _validate_workspace(workspace_id)

    if not isinstance(records, dict):
        raise ValueError("Records must be a dictionary")

    for html_id, record in records.items():
        _validate_record(
            workspace_id,
            html_id,
            record,
        )

    with _workspace_lock(workspace_id):
        # Reload INSIDE lock to prevent stale-snapshot writes.
        store = canonical.load_raw_website_html_store_v1(
            workspace_id
        )

        if (
            store.get("version")
            != "raw_website_html_store_v1"
            or store.get("workspace_id") != workspace_id
            or not isinstance(store.get("pages"), dict)
        ):
            raise ValueError("Invalid canonical Raw HTML store")

        existing = store["pages"]

        for html_id, record in existing.items():
            _validate_record(
                workspace_id,
                html_id,
                record,
            )

        inserts = {}

        for html_id, record in records.items():
            old = existing.get(html_id)

            if old is None:
                inserts[html_id] = copy.deepcopy(record)
            elif not _equivalent(old, record):
                raise ValueError(
                    "Conflicting Raw HTML record: " + html_id
                )

        if inserts:
            updated = copy.deepcopy(store)
            updated["pages"].update(inserts)

            # Authorization is active only for this guarded save.
            token = _ACTIVE_CANONICAL_SAVE.set(workspace_id)
            try:
                canonical.save_raw_website_html_store_v1(
                    workspace_id,
                    updated,
                )
            finally:
                _ACTIVE_CANONICAL_SAVE.reset(token)

        return {
            "workspace_id": workspace_id,
            "inserted": len(inserts),
            "duplicates": len(records) - len(inserts),
            "total": len(existing) + len(inserts),
            "persisted": bool(inserts),
        }

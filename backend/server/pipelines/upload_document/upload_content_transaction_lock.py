from __future__ import annotations

import os
import threading
import time

from contextlib import contextmanager
from pathlib import Path


class UploadContentLockError(RuntimeError):
    """Upload content identity lock failed."""


class UploadContentLockTimeout(UploadContentLockError):
    """Upload content identity lock acquisition timed out."""


_THREAD_LOCKS_GUARD = threading.Lock()
_THREAD_LOCKS: dict[str, threading.RLock] = {}
_THREAD_STATE = threading.local()


def _lock_path(
    project_root: str | Path,
    workspace_id: str,
) -> Path:
    if not isinstance(workspace_id, str):
        raise UploadContentLockError(
            "Workspace identity must be text."
        )

    from backend.server.universal_unified_content_document.uucd_persistence_v1 import (
        _require_workspace_id,
    )

    try:
        ws = _require_workspace_id(workspace_id)
    except Exception as exc:
        raise UploadContentLockError(
            "Invalid canonical workspace identity."
        ) from exc

    root = _require_safe_content_lock_path_v1(
        Path(project_root),
        directory=True,
    )

    if not (root / "backend/server/main.py").is_file():
        raise UploadContentLockError(
            "Invalid project root."
        )

    return (
        root
        / "backend/server/data/upload_content_transactions"
        / ws
        / ".content_identity.lock"
    )


@contextmanager
def upload_content_transaction_lock(
    *,
    project_root: str | Path,
    workspace_id: str,
    timeout_seconds: float = 15.0,
):
    """Serialize one workspace's local content-identity transaction.

    Protects threads and processes sharing one local filesystem.
    Not a distributed multi-server lock.

    Lock files are persistent and must not be deleted.
    """

    if (
        not isinstance(timeout_seconds, (int, float))
        or isinstance(timeout_seconds, bool)
        or not 0 < timeout_seconds <= 300
    ):
        raise UploadContentLockError(
            "Lock timeout must be between 0 and 300 seconds."
        )

    path = _require_safe_content_lock_path_v1(
        _lock_path(project_root, workspace_id),
        allow_missing=True,
    )
    key = str(path.resolve())
    deadline = time.monotonic() + timeout_seconds

    with _THREAD_LOCKS_GUARD:
        thread_lock = _THREAD_LOCKS.get(key)
        if thread_lock is None:
            thread_lock = threading.RLock()
            _THREAD_LOCKS[key] = thread_lock

    remaining = max(0.0, deadline - time.monotonic())

    if not thread_lock.acquire(timeout=remaining):
        raise UploadContentLockTimeout(
            "Workspace upload content lock timed out."
        )

    try:
        _require_safe_content_lock_path_v1(
            path,
            allow_missing=True,
        )
        active = getattr(_THREAD_STATE, "active", None)

        if active is None:
            active = set()
            _THREAD_STATE.active = active

        if key in active:
            yield
            return

        path.parent.mkdir(parents=True, exist_ok=True)

        _require_safe_content_lock_path_v1(
            path.parent,
            directory=True,
        )

        _require_safe_content_lock_path_v1(
            path,
            allow_missing=True,
        )

        if path.is_symlink():
            raise UploadContentLockError(
                "Content identity lock path is a symbolic link."
            )

        with path.open("a+b") as handle:
            _require_safe_content_lock_path_v1(path)
            # Windows byte-range locking needs one actual byte.
            handle.seek(0, 2)

            if handle.tell() == 0:
                handle.write(b"\\0")
                handle.flush()

            acquired = False

            while not acquired:
                try:
                    handle.seek(0)

                    if os.name == "nt":
                        import msvcrt
                        msvcrt.locking(
                            handle.fileno(),
                            msvcrt.LK_NBLCK,
                            1,
                        )
                    else:
                        import fcntl
                        fcntl.flock(
                            handle.fileno(),
                            fcntl.LOCK_EX | fcntl.LOCK_NB,
                        )

                    acquired = True

                except OSError as exc:
                    if time.monotonic() >= deadline:
                        raise UploadContentLockTimeout(
                            "Workspace upload content lock timed out."
                        ) from exc

                    time.sleep(
                        min(
                            0.05,
                            max(0.0, deadline - time.monotonic())
                        )
                    )

            active.add(key)

            try:
                yield

            finally:
                active.remove(key)

                handle.seek(0)

                if os.name == "nt":
                    import msvcrt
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

    finally:
        thread_lock.release()



def _require_safe_content_lock_path_v1(
    path, *, directory=False, allow_missing=False
):
    from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
        _require_safe_recovery_journal_path_v1,
        UploadRecoveryStoreError,
    )

    try:
        return _require_safe_recovery_journal_path_v1(
            path,
            directory=directory,
            allow_missing=allow_missing,
        )
    except UploadRecoveryStoreError as exc:
        raise UploadContentLockError(
            "Unsafe upload content transaction lock storage."
        ) from exc

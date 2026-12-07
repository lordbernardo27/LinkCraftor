"""F20.2 ? Cross-process workspace identity transaction lock."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import errno
import os
import time


class WorkspaceIdentityLockTimeout(TimeoutError):
    pass


@contextmanager
def workspace_identity_lock(data_root: Path, timeout: float = 10.0):
    """Serialize cooperating identity operations across processes."""

    if timeout < 0:
        raise ValueError("Lock timeout must be nonnegative")

    root = Path(data_root)
    root.mkdir(parents=True, exist_ok=True)

    path = root / ".workspace_identity.lock"

    if os.name == "nt":
        import msvcrt
    else:
        import fcntl

    deadline = time.monotonic() + timeout
    acquired = False

    with path.open("a+b") as handle:
        handle.seek(0, os.SEEK_END)

        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()

        while not acquired:
            handle.seek(0)

            try:
                if os.name == "nt":
                    msvcrt.locking(
                        handle.fileno(),
                        msvcrt.LK_NBLCK,
                        1,
                    )
                else:
                    fcntl.flock(
                        handle.fileno(),
                        fcntl.LOCK_EX | fcntl.LOCK_NB,
                    )

                acquired = True

            except OSError as exc:
                busy = exc.errno in (
                    errno.EACCES,
                    errno.EAGAIN,
                ) or (
                    os.name == "nt"
                    and getattr(exc, "winerror", None)
                    in (33, 36)
                )

                if not busy:
                    raise

                if time.monotonic() >= deadline:
                    raise WorkspaceIdentityLockTimeout(
                        "Workspace identity lock timed out"
                    ) from exc

                time.sleep(
                    min(0.05, max(0.0, deadline - time.monotonic()))
                )

        try:
            yield
        finally:
            if acquired:
                handle.seek(0)

                if os.name == "nt":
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

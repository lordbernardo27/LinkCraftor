"""
Canonical Site Sources-to-Website Knowledge inventory handoff.

Consumes original Site Sources discovery evidence.

Reuses the existing independent Website Knowledge URL
inventory builder and repository.

Does not perform HTML acquisition, submit runtime jobs,
or consume filtered Linking Target Site Pages.
"""

from __future__ import annotations

import errno
import os
import threading
import time
import weakref
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_inventory import (
    build_website_knowledge_url_inventory,
)

from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_inventory_repository import (
    inventory_path,
    load_inventory,
    save_inventory,
)


class SiteSourcesInventoryHandoffError(RuntimeError):
    """Raised when the inventory connection cannot complete."""




# A8.4: Inventory transaction concurrency protection.
#
# The registry guard protects only lock lookup.
# Unrelated inventory transactions do not hold it.
#
# Weak references allow unused per-destination thread
# locks to be reclaimed without removing active locks.

_INVENTORY_THREAD_LOCKS = weakref.WeakValueDictionary()
_INVENTORY_THREAD_LOCKS_GUARD = threading.Lock()

_INVENTORY_TRANSACTION_TIMEOUT_SECONDS = 15.0


def _inventory_thread_lock(destination: Path):

    key = os.path.normcase(
        str(destination.resolve())
    )

    with _INVENTORY_THREAD_LOCKS_GUARD:

        lock = _INVENTORY_THREAD_LOCKS.get(key)

        if lock is None:

            lock = threading.Lock()
            _INVENTORY_THREAD_LOCKS[key] = lock

        return lock


@contextmanager
def _inventory_transaction_lock(
    destination: Path,
    *,
    timeout: float = _INVENTORY_TRANSACTION_TIMEOUT_SECONDS,
):

    """
    Serialize one inventory destination across threads
    and cooperating processes on the same filesystem.

    The lock file is deliberately retained after release.
    Deleting it could create separate lock identities
    while another process is waiting.

    This lock does not establish discovery freshness
    or independently authorize runtime execution.
    """

    if not isinstance(timeout, (int, float)) or not (
        0 < timeout <= 300
    ):

        raise ValueError(
            "Invalid inventory transaction lock timeout."
        )

    destination = Path(destination).resolve()

    deadline = time.monotonic() + timeout

    thread_lock = _inventory_thread_lock(destination)

    remaining = max(
        0.0,
        deadline - time.monotonic(),
    )

    if not thread_lock.acquire(timeout=remaining):

        raise TimeoutError(
            "Inventory thread transaction lock timeout."
        )

    try:

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        lock_path = destination.with_name(
            destination.name + ".lock"
        )

        with open(lock_path, "a+b") as handle:

            # Windows byte-range locking needs a
            # consistent byte position in the file.
            #
            # The file is never truncated or removed
            # during normal transaction processing.

            if handle.seek(0, os.SEEK_END) == 0:

                handle.write(b"\0")
                handle.flush()

            if os.name == "nt":

                import msvcrt

                def acquire_os_lock():

                    handle.seek(0)

                    msvcrt.locking(
                        handle.fileno(),
                        msvcrt.LK_NBLCK,
                        1,
                    )

                def release_os_lock():

                    handle.seek(0)

                    msvcrt.locking(
                        handle.fileno(),
                        msvcrt.LK_UNLCK,
                        1,
                    )

            elif os.name == "posix":

                import fcntl

                def acquire_os_lock():

                    fcntl.flock(
                        handle.fileno(),
                        fcntl.LOCK_EX | fcntl.LOCK_NB,
                    )

                def release_os_lock():

                    fcntl.flock(
                        handle.fileno(),
                        fcntl.LOCK_UN,
                    )

            else:

                raise RuntimeError(
                    "Unsupported inventory transaction lock platform."
                )

            while True:

                try:

                    acquire_os_lock()
                    break

                except OSError as exc:

                    retryable = (
                        exc.errno in {
                            errno.EACCES,
                            errno.EAGAIN,
                            errno.EDEADLK,
                            errno.EINTR,
                        }
                        or getattr(exc, "winerror", None)
                        in {33, 36}
                    )

                    if not retryable:
                        raise

                    remaining = (
                        deadline - time.monotonic()
                    )

                    if remaining <= 0:

                        raise TimeoutError(
                            "Inventory cross-process transaction lock timeout."
                        ) from exc

                    time.sleep(
                        min(0.025, remaining)
                    )

            try:

                yield

            finally:

                release_os_lock()

    finally:

        thread_lock.release()


def persist_website_knowledge_inventory_from_site_sources(
    site_sources,
    *,
    workspace_id: str,
    domain: str,
    data_root=None,
) -> dict[str, Any]:

    """
    Build and persist the independent Website Knowledge inventory.

    Identical validated inventories are reused without rewriting.

    Sequential and concurrent identical inventory transactions
    reuse unchanged evidence under destination-specific locking.
    Runtime authorization and workflow ownership remain the
    responsibility of the existing execution infrastructure.
    Discovery freshness ordering is not established by this lock.
    """

    if not isinstance(workspace_id, str) or not workspace_id:

        raise SiteSourcesInventoryHandoffError(
            "Canonical workspace identity required."
        )

    if workspace_id != workspace_id.strip():

        raise SiteSourcesInventoryHandoffError(
            "Invalid workspace identity."
        )

    if not isinstance(domain, str) or not domain.strip():

        raise SiteSourcesInventoryHandoffError(
            "Canonical domain required."
        )

    if not isinstance(site_sources, dict):

        raise SiteSourcesInventoryHandoffError(
            "Site Sources payload must be a dictionary."
        )

    if site_sources.get("workspace_id") != workspace_id:

        raise SiteSourcesInventoryHandoffError(
            "Site Sources workspace identity mismatch."
        )

    if site_sources.get("domain") != domain:

        raise SiteSourcesInventoryHandoffError(
            "Site Sources domain mismatch."
        )

    try:

        inventory = build_website_knowledge_url_inventory(
            site_sources,
            workspace_id=workspace_id,
            domain=domain,
        )

        if inventory.get("workspace_id") != workspace_id:

            raise SiteSourcesInventoryHandoffError(
                "Inventory workspace identity mismatch."
            )

        if inventory.get("domain") != domain:

            raise SiteSourcesInventoryHandoffError(
                "Inventory domain mismatch."
            )

        if inventory.get("source") != "site_sources":

            raise SiteSourcesInventoryHandoffError(
                "Invalid inventory provenance."
            )

        if (
            inventory.get("classification_authority")
            != "website_knowledge_pipeline.url_cleaner"
        ):

            raise SiteSourcesInventoryHandoffError(
                "Invalid inventory classification authority."
            )

        repository_options = (
            {}
            if data_root is None
            else {"data_root": data_root}
        )

        destination = Path(
            inventory_path(
                workspace_id,
                **repository_options,
            )
        )

        with _inventory_transaction_lock(destination):
            reused = False

            if destination.exists():

                existing = load_inventory(
                    workspace_id,
                    **repository_options,
                )

                if existing.get("domain") != domain:

                    raise SiteSourcesInventoryHandoffError(
                        "Existing inventory belongs to a different domain."
                    )

                if existing == inventory:

                    reused = True

            if not reused:

                written_path = Path(
                    save_inventory(
                        inventory,
                        **repository_options,
                    )
                )

                if written_path.resolve() != destination.resolve():

                    raise SiteSourcesInventoryHandoffError(
                        "Inventory persistence path mismatch."
                    )

            persisted = load_inventory(
                workspace_id,
                **repository_options,
            )

            if persisted != inventory:

                raise SiteSourcesInventoryHandoffError(
                    "Persisted inventory verification failed."
                )

            return {
                "inventory_fingerprint": (
                    __import__("hashlib").sha256(
                        __import__("json").dumps(
                            persisted,
                            sort_keys=True,
                            separators=(",", ":"),
                            ensure_ascii=False,
                            allow_nan=False,
                        ).encode("utf-8")
                    ).hexdigest()
                ),
                "ok": True,
                "workspace_id": workspace_id,
                "domain": domain,
                "schema_version": persisted["schema_version"],
                "source": persisted["source"],
                "classification_authority": (
                    persisted["classification_authority"]
                ),
                "inventory_path": str(destination),
                "counts": dict(persisted["counts"]),
                "persisted": True,
                "reused": reused,
                "runtime_submitted": False,
            }

    except SiteSourcesInventoryHandoffError:

        raise

    except Exception as exc:

        raise SiteSourcesInventoryHandoffError(
            "Website Knowledge inventory handoff failed: "
            + type(exc).__name__
        ) from exc

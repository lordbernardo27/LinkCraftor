"""Fail-closed recovery journal admission check.

The caller must hold the workspace content transaction lock.
This module does not create, advance, delete or reconcile journals.
"""

from __future__ import annotations

from pathlib import Path

from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
    read_upload_recovery_journal,
)


class UploadRecoveryAdmissionBlocked(RuntimeError):
    """An existing journal requires reconciliation before admission."""


def require_no_existing_upload_recovery(
    *,
    project_root: str | Path,
    workspace_id: str,
    content_hash: str,
) -> None:
    """Reject any existing journal for the workspace and content hash.

    None means no journal was found by the authoritative reader.
    All journal states, including COMPLETED, block new admission.

    Store validation errors and unresolved staging evidence must
    propagate unchanged. They must never be treated as absence.
    """

    journal = read_upload_recovery_journal(
        project_root=project_root,
        workspace_id=workspace_id,
        content_hash=content_hash,
    )

    if journal is not None:
        raise UploadRecoveryAdmissionBlocked(
            "An upload recovery journal already exists; "
            "reconciliation is required before a new transaction."
        )

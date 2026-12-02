"""Fail-closed admission guard for previous upload transactions.

Caller must hold the workspace content-transaction lock.
This component never modifies recovery journals.
"""

from __future__ import annotations

from pathlib import Path

from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
    read_upload_recovery_journal,
)


class UploadJournalAdmissionBlocked(RuntimeError):
    """An existing transaction requires explicit reconciliation."""


def require_no_existing_upload_journal(
    *,
    project_root: str | Path,
    workspace_id: str,
    content_hash: str,
) -> None:
    """Allow admission only when no existing journal is found.

    Any existing journal, including COMPLETED, blocks creation
    of another transaction with the same content identity.

    Journal read failures propagate and therefore fail closed.
    The caller must hold the workspace lock through the complete
    downstream transaction.
    """

    existing = read_upload_recovery_journal(
        project_root=project_root,
        workspace_id=workspace_id,
        content_hash=content_hash,
    )

    if existing is not None:
        raise UploadJournalAdmissionBlocked(
            "An existing upload transaction requires reconciliation."
        )

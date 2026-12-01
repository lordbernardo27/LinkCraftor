"""Fail-closed pre-commit duplicate gate for uploaded documents.

This gate does not authorize production activation or first-upload
workspace initialization. The caller must keep the context open
through the complete protected document transaction.

Recovery journal reconciliation is a separate required integration.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from backend.server.pipelines.upload_document.content_identity_gate import (
    canonical_upload_content_hash,
)
from backend.server.pipelines.upload_document.duplicate_upload_http import (
    raise_duplicate_upload_conflict,
)
from backend.server.pipelines.upload_document.locked_content_classification import (
    locked_upload_content_classification,
)
from backend.server.pipelines.upload_document.upload_recovery_admission_guard import (
    require_no_existing_upload_recovery,
)


@contextmanager
def precommit_upload_content_gate(
    *,
    project_root: str | Path,
    workspace_id: str,
    normalized_text: str,
    timeout_seconds: float = 15.0,
) -> Iterator[str]:
    """Reject permanent-content duplicates while holding workspace lock.

    Successful entry yields the canonical content hash, not a
    durable reservation. The workspace lock must remain held
    until the transaction has completed or safely failed.

    Missing, invalid or unreadable permanent UUCD records must
    propagate an error; they must never be treated as empty.
    """

    content_hash = canonical_upload_content_hash(
        normalized_text
    )

    with locked_upload_content_classification(
        project_root=project_root,
        workspace_id=workspace_id,
        normalized_text=normalized_text,
        timeout_seconds=timeout_seconds,
    ) as existing_match:

        if existing_match is not None:
            raise_duplicate_upload_conflict()

        # The classification context still holds the workspace lock.
        # Existing or unsafe journal evidence must block admission.
        require_no_existing_upload_recovery(
            project_root=project_root,
            workspace_id=workspace_id,
            content_hash=content_hash,
        )

        yield content_hash

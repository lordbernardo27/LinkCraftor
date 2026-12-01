from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from backend.server.pipelines.upload_document.content_identity_gate import (
    UploadContentIdentityMatch,
    find_existing_uploaded_content,
)
from backend.server.pipelines.upload_document.permanent_uucd_reader import (
    load_workspace_permanent_uucd_identities,
)
from backend.server.pipelines.upload_document.upload_content_transaction_lock import (
    upload_content_transaction_lock,
)


@contextmanager
def locked_upload_content_classification(
    *,
    project_root: str | Path,
    workspace_id: str,
    normalized_text: str,
    timeout_seconds: float = 15.0,
) -> Iterator[UploadContentIdentityMatch | None]:
    """Classify canonical uploaded content under a workspace lock.

    A matching record is a content-identity candidate only.
    This function does not authorize reuse or prove that an
    upload transaction has completed.

    A None result means no matching permanent uploaded-content
    record was found in the verified collection at read time.

    The workspace lock remains held throughout the caller's
    with-block. The caller must not treat a unique result as
    a durable reservation after leaving that block.

    No files are modified by classification itself.
    """

    with upload_content_transaction_lock(
        project_root=project_root,
        workspace_id=workspace_id,
        timeout_seconds=timeout_seconds,
    ):
        records = load_workspace_permanent_uucd_identities(
            project_root=project_root,
            workspace_id=workspace_id,
        )

        match = find_existing_uploaded_content(
            workspace_id=workspace_id,
            normalized_text=normalized_text,
            persisted_records=records,
        )

        yield match

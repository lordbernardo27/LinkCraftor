"""Reserve an uploaded-document transaction before source commitment."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from uuid import uuid4

from backend.server.pipelines.upload_document.preallocated_upload_identity import (
    validate_preallocated_upload_identity,
)
from backend.server.pipelines.upload_document.precommit_upload_gate import (
    precommit_upload_content_gate,
)
from backend.server.pipelines.upload_document.protected_upload_execution import (
    ProtectedUploadExecution,
    protected_execution_from_prepared_journal,
)
from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
    create_upload_recovery_journal,
)


@contextmanager
def reserve_prepared_upload_transaction(
    *,
    project_root: str | Path,
    workspace_id: str,
    normalized_text: str,
    safe_filename: str,
    timeout_seconds: float = 15.0,
) -> Iterator[ProtectedUploadExecution]:
    """Hold admission lock through journal reservation and caller execution.

    An exception after journal creation does not erase recovery evidence.
    Recovery and reconciliation remain separate, explicitly governed work.
    """

    document_id = uuid4().hex
    stored_name = document_id + "__" + safe_filename

    reserved_identity = validate_preallocated_upload_identity(
        document_id=document_id,
        stored_name=stored_name,
        safe_filename=safe_filename,
    )

    # Gate owns the authoritative workspace transaction lock.
    # It checks permanent UUCD duplicates and existing journals.
    with precommit_upload_content_gate(
        project_root=project_root,
        workspace_id=workspace_id,
        normalized_text=normalized_text,
        timeout_seconds=timeout_seconds,
    ) as content_hash:

        journal = create_upload_recovery_journal(
            project_root=project_root,
            workspace_id=workspace_id,
            content_hash=content_hash,
            document_id=reserved_identity.document_id,
            stored_name=reserved_identity.stored_name,
        )

        execution = protected_execution_from_prepared_journal(
            journal=journal,
            safe_filename=safe_filename,
        )

        if (
            execution.workspace_id != workspace_id
            or execution.content_hash != content_hash
            or execution.reserved_identity != reserved_identity
        ):
            raise RuntimeError(
                "Prepared journal identity does not match admission."
            )

        # The existing gate's lock remains held throughout this scope.
        yield execution

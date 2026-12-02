"""
Upload Document Pipeline 2 — Upload Intake Boundary

Responsibilities:
- validate the upload request;
- validate the allowed extension;
- normalize the workspace identity;
- read the uploaded file;
- produce the immediate UI/API preview extraction;
- save and index the uploaded source file;
- run the dedicated Uploaded Document Extractor on the stored source file;
- preserve the existing API response contract.

This module does not own:
- phrase intelligence;
- highlight selection;
- editor painting;
- Document Registry persistence;
- Active Target Set mutation.
"""

from __future__ import annotations

from contextvars import ContextVar

import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterable

from fastapi import HTTPException, UploadFile

# Canonical Uploaded Document per-file limit:
# 250 MiB = 262,144,000 bytes.
MAX_UPLOAD_BYTES = 250 * 1024 * 1024

# Each upload invocation has its own context-local commit receipt.
_UPLOAD_COMMIT_RECEIPT: ContextVar[dict | None] = ContextVar(
    "upload_document_commit_receipt",
    default=None,
)


def _record_committed_upload_receipt(
    workspace_id: str,
    document_id: str,
    stored_name: str,
) -> None:
    receipt = _UPLOAD_COMMIT_RECEIPT.get()
    if receipt is None:
        return

    if receipt.get("workspace_id") != str(workspace_id):
        return

    if receipt.get("identity") is not None:
        return

    identity = (
        str(document_id or "").strip(),
        str(stored_name or "").strip(),
    )

    if not all(identity):
        return

    receipt["identity"] = identity


from backend.server.stores.upload_document_extractor import (
    extract_upload_document_v1,
    serialize_upload_extraction_result,
)


@dataclass(frozen=True)
class UploadIntakeDependencies:
    """
    Transitional dependency boundary.

    The existing low-level storage and extraction helpers still live in
    routes/files.py. They are injected here so Pipeline 2 can own the upload
    workflow without introducing a circular import.
    """

    guess_extension: Callable[[str], str]
    normalize_workspace_id: Callable[[str], str]
    extract_preview: Callable[[str, str, bytes], Dict[str, Any]]
    store_and_index: Callable[..., Dict[str, Any]]
    rollback_committed_upload: Callable[..., None]
    workspace_directory: Callable[[str], Path]
    allowed_extensions: Iterable[str]


async def run_upload_intake(
    *,
    workspace_id: str,
    file: UploadFile,
    dependencies: UploadIntakeDependencies,
    protected_execution=None,
) -> Dict[str, Any]:
    """
    Execute the canonical Pipeline 2 upload-intake boundary.
    """

    if not file:
        raise HTTPException(
            status_code=400,
            detail="No file uploaded.",
        )

    filename = str(file.filename or "").strip()

    if not filename:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file must have a filename.",
        )

    try:
        extension = dependencies.guess_extension(filename)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Uploaded filename is invalid.",
        ) from None

    allowed_extensions = {
        str(value or "").strip().lower()
        for value in dependencies.allowed_extensions
        if str(value or "").strip()
    }

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed: {extension}",
        )

    try:
        normalized_workspace_id = dependencies.normalize_workspace_id(
            workspace_id
        )
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="workspace_id is invalid.",
        ) from None

    # Protected execution is explicit; never inferred from the request.
    # Journal existence, current PREPARED state, content equivalence,
    # and workspace-lock ownership require separate transaction wiring.
    if protected_execution is not None:
        from backend.server.pipelines.upload_document.protected_upload_execution import (
            ProtectedUploadExecution,
        )

        if not isinstance(
            protected_execution,
            ProtectedUploadExecution,
        ):
            raise RuntimeError(
                "Invalid protected upload execution contract."
            )

        if protected_execution.workspace_id != normalized_workspace_id:
            raise RuntimeError(
                "Protected upload workspace identity mismatch."
            )

    # Read at most one byte beyond the canonical limit so oversized
    # uploads can be rejected without unbounded application-memory reads.
    raw = await file.read(MAX_UPLOAD_BYTES + 1)

    if not raw:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Uploaded file exceeds the 250 MB limit.",
        )

    preview = dependencies.extract_preview(
        Path(filename).name,
        extension,
        raw,
    )

    receipt = {
        "workspace_id": normalized_workspace_id,
        "identity": None,
    }
    token = _UPLOAD_COMMIT_RECEIPT.set(receipt)

    try:
        try:
            storage_kwargs = {
                "preview_html": str(preview.get("html") or ""),
                "preview_text": str(preview.get("text") or ""),
            }

            if protected_execution is not None:
                storage_kwargs["reserved_identity"] = (
                    protected_execution.reserved_identity
                )

            metadata = dependencies.store_and_index(
                normalized_workspace_id,
                file,
                raw,
                **storage_kwargs,
            )
        except Exception:
            # A storage exception may occur after the registry commit.
            # Only a published, transaction-local identity permits rollback.
            committed = receipt["identity"]
            if protected_execution is not None:
                # Preserve source/registry evidence for reconciliation.
                raise
            if committed is not None:
                try:
                    dependencies.rollback_committed_upload(
                        normalized_workspace_id,
                        committed[0],
                        expected_stored_name=committed[1],
                    )
                except Exception as rollback_exc:
                    raise RuntimeError(
                        "Upload storage failed after commit and "
                        "the committed upload could not be rolled back safely."
                    ) from rollback_exc
            raise
    finally:
        _UPLOAD_COMMIT_RECEIPT.reset(token)

    committed_identity = receipt["identity"]
    document_id, stored_name = committed_identity or ("", "")

    try:
        if not isinstance(metadata, dict):
            raise RuntimeError(
                "Upload storage completed without canonical document metadata."
            )

        returned_document_id = str(
            metadata.get("doc_id") or ""
        ).strip()
        returned_stored_name = str(
            metadata.get("stored_name") or ""
        ).strip()

        if committed_identity is not None and (
            (returned_document_id and returned_document_id != document_id)
            or
            (returned_stored_name and returned_stored_name != stored_name)
        ):
            raise RuntimeError(
                "Upload storage metadata conflicts with the "
                "canonical committed upload identity."
            )

        if returned_document_id:
            document_id = returned_document_id
        if returned_stored_name:
            stored_name = returned_stored_name

        if not returned_document_id:
            raise RuntimeError(
                "Upload storage completed without a document_id."
            )
    
        if not returned_stored_name:
            raise RuntimeError(
                "Upload storage completed without a stored_name."
            )
    
        stored_path = (
            dependencies.workspace_directory(
                normalized_workspace_id
            )
            / stored_name
        )

        if not stored_path.is_file():
            raise RuntimeError(
                "Stored uploaded source file could not be found: "
                f"{stored_path}"
            )

        if protected_execution is not None:
            # A published receipt proves source + registry commitment.
            # An allocated identity alone is not commit evidence.
            reserved = protected_execution.reserved_identity

            if committed_identity != (
                reserved.document_id,
                reserved.stored_name,
            ):
                raise RuntimeError(
                    "Protected source commit receipt does not match "
                    "the reserved transaction identity."
                )

            if (
                returned_document_id != reserved.document_id
                or returned_stored_name != reserved.stored_name
            ):
                raise RuntimeError(
                    "Protected source metadata does not match "
                    "the reserved transaction identity."
                )

            if stored_path.stat().st_size != len(raw):
                raise RuntimeError(
                    "Protected stored source byte count does not "
                    "match the uploaded payload."
                )

            from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
                advance_upload_recovery_journal,
            )
            from backend.server.pipelines.upload_document.upload_recovery_journal_contract import (
                PREPARED,
                SOURCE_COMMITTED,
            )

            project_root = Path(__file__).resolve().parents[5]

            if not (
                project_root / "backend/server/main.py"
            ).is_file():
                raise RuntimeError(
                    "Protected upload project root is invalid."
                )

            updated_journal = advance_upload_recovery_journal(
                project_root=project_root,
                workspace_id=normalized_workspace_id,
                content_hash=protected_execution.content_hash,
                transaction_id=protected_execution.transaction_id,
                expected_state=PREPARED,
                next_state=SOURCE_COMMITTED,
                document_id=reserved.document_id,
                stored_name=reserved.stored_name,
            )

            if updated_journal.get("state") != SOURCE_COMMITTED:
                raise RuntimeError(
                    "Protected source journal transition failed."
                )

        extraction_result = extract_upload_document_v1(
            stored_path
        )

        extraction_status = str(
            getattr(
                extraction_result,
                "extraction_status",
                "",
            )
            or ""
        ).strip().lower()

        if extraction_status != "success":
            extraction_metadata = getattr(
                extraction_result,
                "metadata",
                {},
            )

            extraction_error = ""

            if isinstance(extraction_metadata, dict):
                extraction_error = str(
                    extraction_metadata.get("error") or ""
                ).strip()

            detail = (
                f": {extraction_error}"
                if extraction_error
                else ""
            )

            raise RuntimeError(
                "Canonical uploaded-document extraction failed "
                f"with status '{extraction_status or 'unknown'}'"
                f"{detail}"
            )

        extraction = serialize_upload_extraction_result(
            extraction_result
        )

    except Exception as intake_exc:
        if protected_execution is not None:
            # Protected transactions never automatically delete
            # committed source or registry evidence.
            raise
        if not document_id or not stored_name:
            raise RuntimeError(
                "Upload intake failed after storage commit, but "
                "canonical rollback identity is unavailable; "
                "automatic rollback was not attempted."
            ) from intake_exc

        try:
            dependencies.rollback_committed_upload(
                normalized_workspace_id,
                document_id,
                expected_stored_name=stored_name,
            )
        except Exception as rollback_exc:
            raise RuntimeError(
                "Upload intake failed after storage commit and "
                "the committed upload could not be rolled back safely."
            ) from rollback_exc

        raise

    return {
        "ok": True,
        "workspace_id": normalized_workspace_id,
        "doc": metadata,
        "extraction": extraction,
        "filename": preview.get("filename"),
        "ext": preview.get("ext"),
        "text": preview.get("text"),
        "html": preview.get("html"),
        "is_html": bool(preview.get("is_html")),
        "truncated": bool(preview.get("truncated")),
        "job_id": None,
        "processing_status": "not_applicable",
        "pipeline": "uploaded_document_to_uduc_pipeline",
        "pipeline_stage": "upload_intake",
    }


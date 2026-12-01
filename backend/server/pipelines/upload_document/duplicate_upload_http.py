from __future__ import annotations

from fastapi import HTTPException


DUPLICATE_CONTENT_ERROR = "duplicate_document_content"

DUPLICATE_CONTENT_MESSAGE = (
    "This document's content already exists in the workspace."
)


def raise_duplicate_upload_conflict() -> None:
    """
    Produce the canonical public duplicate-content response.

    Call only after authoritative workspace-scoped duplicate
    classification under the upload transaction lock.

    This helper does not perform classification, storage,
    rollback, retry, or journal advancement.
    """

    raise HTTPException(
        status_code=409,
        detail={
            "error": DUPLICATE_CONTENT_ERROR,
            "message": DUPLICATE_CONTENT_MESSAGE,
        },
    )

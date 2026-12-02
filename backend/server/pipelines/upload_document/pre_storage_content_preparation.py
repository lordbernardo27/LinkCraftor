"""Canonical uploaded-content identity before permanent source commit.

This module does not create recovery journals, registry entries,
UDUC records, permanent UUCD records, or workspace source files.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.server.stores.upload_document_extractor import (
    extract_upload_document_v1,
)
from backend.server.stores.upload_document_normalizer import (
    normalize_uploaded_document_v1,
)
from backend.server.pipelines.upload_document.content_identity_gate import (
    canonical_upload_content_hash,
)


MAX_PREPARATION_BYTES = 250 * 1024 * 1024
VERIFIED_EXTENSIONS = frozenset({
    ".txt", ".md", ".html", ".docx",
})


class PreStoragePreparationError(ValueError):
    """Uploaded content cannot be safely prepared."""


@dataclass(frozen=True)
class PreparedUploadContent:
    normalized_text: str
    content_hash: str
    source_type: str


def prepare_upload_content_before_commit(
    *,
    filename: str,
    raw: bytes,
) -> PreparedUploadContent:
    """Prepare canonical content without permanent storage writes."""

    if not isinstance(filename, str) or not filename.strip():
        raise PreStoragePreparationError(
            "A valid uploaded filename is required."
        )

    if Path(filename).name != filename:
        raise PreStoragePreparationError(
            "The filename must not contain a path."
        )

    extension = Path(filename).suffix.lower()

    if extension not in VERIFIED_EXTENSIONS:
        raise PreStoragePreparationError(
            "Document format is not verified for pre-storage preparation."
        )

    if not isinstance(raw, bytes) or not raw:
        raise PreStoragePreparationError(
            "Nonempty document bytes are required."
        )

    if len(raw) > MAX_PREPARATION_BYTES:
        raise PreStoragePreparationError(
            "Document exceeds the canonical upload size limit."
        )

    # The temporary file is never placed in workspace storage.
    # It is removed when this context exits, including on failure.
    with TemporaryDirectory(
        prefix="linkcraftor_pre_storage_"
    ) as temporary:
        candidate = Path(temporary) / ("candidate" + extension)

        with candidate.open("xb") as handle:
            handle.write(raw)

        extraction = extract_upload_document_v1(candidate)

        if extraction.extraction_status != "success":
            raise PreStoragePreparationError(
                "Canonical document extraction did not succeed."
            )

        normalized = normalize_uploaded_document_v1(extraction)

        if normalized.normalization_status != "success":
            raise PreStoragePreparationError(
                "Canonical document normalization did not succeed."
            )

        normalized_text = normalized.text

        if not isinstance(normalized_text, str):
            raise PreStoragePreparationError(
                "Canonical normalized content is not text."
            )

        content_hash = canonical_upload_content_hash(
            normalized_text
        )

        return PreparedUploadContent(
            normalized_text=normalized_text,
            content_hash=content_hash,
            source_type=str(extraction.source_type),
        )

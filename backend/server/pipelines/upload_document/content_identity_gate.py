from __future__ import annotations

import hashlib
import re

from dataclasses import dataclass
from typing import Iterable, Mapping, Any


_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class UploadContentIdentityError(ValueError):
    """Canonical uploaded-content identity cannot be verified."""


@dataclass(frozen=True)
class UploadContentIdentityMatch:
    workspace_id: str
    document_id: str
    content_hash: str


def canonical_upload_content_hash(
    normalized_text: str,
) -> str:
    """Hash exact canonical normalized UTF-8 content."""

    if not isinstance(normalized_text, str):
        raise UploadContentIdentityError(
            "Normalized article content must be text."
        )

    if not normalized_text:
        raise UploadContentIdentityError(
            "Normalized article content must not be empty."
        )

    return hashlib.sha256(
        normalized_text.encode("utf-8")
    ).hexdigest()


def find_existing_uploaded_content(
    *,
    workspace_id: str,
    normalized_text: str,
    persisted_records: Iterable[Mapping[str, Any]],
) -> UploadContentIdentityMatch | None:
    """Find matching permanent uploaded content in one workspace.

    The caller must supply a complete, verified collection of
    permanent UUCD records. This function does not perform I/O,
    authorize reuse, reserve identities, or mutate storage.
    """

    if not isinstance(workspace_id, str) or not workspace_id.strip():
        raise UploadContentIdentityError(
            "A valid workspace identity is required."
        )

    if not isinstance(persisted_records, (list, tuple)):
        raise UploadContentIdentityError(
            "Persisted records must be a complete materialized collection."
        )

    target_hash = canonical_upload_content_hash(normalized_text)
    matches = []

    for record in persisted_records:
        if not isinstance(record, Mapping):
            raise UploadContentIdentityError(
                "Malformed permanent UUCD record."
            )

        source_type = record.get("source_type")

        if source_type != "uploaded_document":
            continue

        record_workspace = record.get("workspace_id")
        document_id = record.get("document_id")
        content_hash = record.get("content_hash")

        if (
            not isinstance(record_workspace, str)
            or not record_workspace.strip()
            or not isinstance(document_id, str)
            or not document_id.strip()
            or not isinstance(content_hash, str)
            or not _SHA256_PATTERN.fullmatch(content_hash)
        ):
            raise UploadContentIdentityError(
                "Invalid permanent uploaded-document identity."
            )

        if record_workspace != workspace_id:
            continue

        if content_hash == target_hash:
            matches.append(
                UploadContentIdentityMatch(
                    workspace_id=record_workspace,
                    document_id=document_id,
                    content_hash=content_hash,
                )
            )

    if not matches:
        return None

    # Historical duplicate copies may already exist.
    # Choose deterministically; do not delete or merge them.
    return min(matches, key=lambda item: item.document_id)

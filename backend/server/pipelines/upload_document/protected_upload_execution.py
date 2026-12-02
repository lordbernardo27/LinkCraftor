"""Immutable identity contract for journal-protected uploads.

This contract validates planned transaction identity only.
It does not authorize storage, release locks, or advance journals.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Mapping

from backend.server.pipelines.upload_document.preallocated_upload_identity import (
    PreallocatedUploadIdentity,
    validate_preallocated_upload_identity,
)
from backend.server.pipelines.upload_document.upload_recovery_journal_contract import (
    PREPARED,
    validate_recovery_record,
)


class ProtectedUploadExecutionError(ValueError):
    """A protected upload lacks a valid prepared transaction."""


@dataclass(frozen=True)
class ProtectedUploadExecution:
    workspace_id: str
    content_hash: str
    transaction_id: str
    reserved_identity: PreallocatedUploadIdentity


def protected_execution_from_prepared_journal(
    *,
    journal: Mapping[str, Any],
    safe_filename: str,
) -> ProtectedUploadExecution:
    """Bind one protected execution to its PREPARED journal identity."""

    try:
        record = validate_recovery_record(dict(journal))

        if record["state"] != PREPARED:
            raise ValueError("Journal is not PREPARED.")

        transaction_id = record["transaction_id"]

        if re.fullmatch(
            r"[0-9a-f]{32}",
            transaction_id,
        ) is None:
            raise ValueError("Invalid journal transaction ID.")

        reserved = validate_preallocated_upload_identity(
            document_id=record["document_id"],
            stored_name=record["stored_name"],
            safe_filename=safe_filename,
        )

        return ProtectedUploadExecution(
            workspace_id=record["workspace_id"],
            content_hash=record["content_hash"],
            transaction_id=transaction_id,
            reserved_identity=reserved,
        )

    except Exception as exc:
        raise ProtectedUploadExecutionError(
            "Invalid prepared protected-upload execution identity."
        ) from exc

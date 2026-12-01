from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from backend.server.pipelines.upload_document.content_identity_gate import (
    canonical_upload_content_hash,
)
from backend.server.pipelines.upload_document.upload_recovery_journal_contract import (
    validate_recovery_record,
)
from backend.server.pipelines.upload_document.upload_recovery_evidence_reader import (
    MATCHED,
    inspect_upload_recovery_evidence,
)
from backend.server.stores.upload_document_extractor import (
    extract_upload_document_v1,
)
from backend.server.stores.upload_document_normalizer import (
    normalize_uploaded_document_v1,
)


class UploadRecoveryIntegrityError(RuntimeError):
    """Recovery source-content integrity cannot be certified."""


@dataclass(frozen=True)
class UploadRecoveryIntegrityResult:
    workspace_id: str
    document_id: str
    expected_content_hash: str
    actual_content_hash: str
    content_matches: bool


def verify_upload_recovery_content(
    *,
    project_root: str | Path,
    journal: Mapping[str, Any],
) -> UploadRecoveryIntegrityResult:
    """
    Re-extract a persisted source and compare canonical content.

    Caller must hold the workspace transaction lock.
    This operation does not authorize recovery, retry or deletion.
    """

    try:
        record = validate_recovery_record(journal)
    except Exception as exc:
        raise UploadRecoveryIntegrityError(
            "Invalid recovery journal."
        ) from exc

    root = Path(project_root).resolve()

    if not (root / "backend/server/main.py").is_file():
        raise UploadRecoveryIntegrityError(
            "Invalid project root."
        )

    try:
        evidence = inspect_upload_recovery_evidence(
            project_root=root,
            journal=record,
        )
    except Exception as exc:
        raise UploadRecoveryIntegrityError(
            "Source identity evidence could not be verified."
        ) from exc

    if evidence.classification != MATCHED:
        raise UploadRecoveryIntegrityError(
            "Source and registry identities are not matched."
        )

    source_path = (
        root
        / "backend/server/data/docs"
        / record["workspace_id"]
        / record["stored_name"]
    )

    if source_path.is_symlink() or not source_path.is_file():
        raise UploadRecoveryIntegrityError(
            "Persisted upload source is unavailable or unsafe."
        )

    try:
        extraction = extract_upload_document_v1(source_path)

        if (
            extraction.extraction_status != "success"
            or not isinstance(extraction.text, str)
            or not extraction.text
        ):
            raise UploadRecoveryIntegrityError(
                "Persisted source extraction failed."
            )

        normalized = normalize_uploaded_document_v1(
            extraction
        )

        if (
            normalized.normalization_status != "success"
            or not isinstance(normalized.text, str)
            or not normalized.text
        ):
            raise UploadRecoveryIntegrityError(
                "Persisted source normalization failed."
            )

        actual_hash = canonical_upload_content_hash(
            normalized.text
        )

    except UploadRecoveryIntegrityError:
        raise
    except Exception as exc:
        raise UploadRecoveryIntegrityError(
            "Persisted source content could not be verified."
        ) from exc

    expected_hash = record["content_hash"]

    if actual_hash != expected_hash:
        raise UploadRecoveryIntegrityError(
            "Persisted source content hash does not match journal."
        )

    return UploadRecoveryIntegrityResult(
        workspace_id=record["workspace_id"],
        document_id=record["document_id"],
        expected_content_hash=expected_hash,
        actual_content_hash=actual_hash,
        content_matches=True,
    )

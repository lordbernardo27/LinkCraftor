from __future__ import annotations

import json

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Any

from backend.server.pipelines.upload_document.upload_recovery_journal_contract import (
    validate_recovery_record,
)


ABSENT = "ABSENT"
MATCHED = "MATCHED"
ORPHAN_SOURCE = "ORPHAN_SOURCE"
MISSING_SOURCE = "MISSING_SOURCE"
IDENTITY_CONFLICT = "IDENTITY_CONFLICT"


class UploadRecoveryEvidenceError(RuntimeError):
    """Storage evidence cannot be evaluated safely."""


@dataclass(frozen=True)
class UploadRecoveryEvidence:
    classification: str
    workspace_id: str
    document_id: str
    stored_name: str
    registry_present: bool
    source_present: bool


def _decode_recovery_registry_json_v1(raw):

    def reject_duplicate_keys(pairs):

        result = {}

        for key, value in pairs:

            if key in result:
                raise ValueError("Duplicate recovery registry JSON key.")

            result[key] = value

        return result

    def reject_constant(value):
        raise ValueError("Invalid recovery registry numeric constant.")

    try:

        result = json.loads(
            raw,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_constant,
        )

        json.dumps(result, allow_nan=False)

    except (ValueError, TypeError, UnicodeError) as exc:

        raise UploadRecoveryEvidenceError(
            "Recovery registry JSON integrity validation failed."
        ) from exc

    return result


def _require_safe_recovery_evidence_paths_v1(
    project_root, journal
):

    from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
        _require_safe_recovery_journal_path_v1,
        UploadRecoveryStoreError,
    )

    try:

        record = validate_recovery_record(journal)

        root = _require_safe_recovery_journal_path_v1(
            Path(project_root),
            directory=True,
        )

        directory = (
            root / "backend/server/data/docs"
            / record["workspace_id"]
        )

        name = record["stored_name"]

        if (
            not name
            or Path(name).name != name
            or name != name.strip()
            or name.endswith(".")
            or any(c in name for c in '/\\:<>|"*?')
            or any(ord(c) < 32 for c in name)
            or not name.startswith(
                record["document_id"] + "__"
            )
            or len(name) <= len(record["document_id"]) + 2
        ):

            raise UploadRecoveryEvidenceError(
                "Invalid recovery source filename."
            )

        _require_safe_recovery_journal_path_v1(
            directory,
            directory=True,
            allow_missing=True,
        )

        for path in (
            directory / "index.json",
            directory / name,
        ):

            _require_safe_recovery_journal_path_v1(
                path,
                allow_missing=True,
            )

    except UploadRecoveryEvidenceError:
        raise

    except Exception as exc:

        raise UploadRecoveryEvidenceError(
            "Unsafe or invalid recovery evidence storage."
        ) from exc


def inspect_upload_recovery_evidence(*, project_root: str | Path, journal: Mapping[str, Any]) -> UploadRecoveryEvidence:
    """
    Inspect source identity without modifying storage.

    Caller must hold the workspace transaction lock.
    Classification is not authorization to retry or delete.
    """
    _require_safe_recovery_evidence_paths_v1(project_root, journal)
    try:
        record = validate_recovery_record(journal)
    except Exception as exc:
        raise UploadRecoveryEvidenceError('Invalid recovery journal.') from exc
    workspace = record['workspace_id']
    document_id = record['document_id']
    stored_name = record['stored_name']
    if not document_id or not stored_name:
        raise UploadRecoveryEvidenceError('Recovery journal lacks planned source identity.')
    if not (len(document_id) == 32 and all((c in '0123456789abcdef' for c in document_id)) and stored_name.startswith(document_id + '__') and (len(stored_name) > 34)):
        raise UploadRecoveryEvidenceError('Recovery source identity does not meet the canonical format.')
    root = Path(project_root).resolve()
    server = root / 'backend/server'
    if not (server / 'main.py').is_file():
        raise UploadRecoveryEvidenceError('Invalid project root.')
    docs = server / 'data/docs'
    workspace_directory = docs / workspace
    registry_path = workspace_directory / 'index.json'
    source_path = workspace_directory / stored_name
    for path in (server / 'data', docs, workspace_directory, registry_path, source_path):
        if path.is_symlink():
            raise UploadRecoveryEvidenceError('Symbolic-link storage evidence rejected.')
    if workspace_directory.exists() and (not workspace_directory.is_dir()):
        raise UploadRecoveryEvidenceError('Workspace storage path is not a directory.')
    registry_exists = registry_path.exists()
    if registry_exists and (not registry_path.is_file()):
        raise UploadRecoveryEvidenceError('Upload registry is not a regular file.')
    if registry_exists:
        try:
            items = _decode_recovery_registry_json_v1(registry_path.read_text(encoding='utf-8'))
        except Exception as exc:
            raise UploadRecoveryEvidenceError('Upload registry is unreadable.') from exc
        if not isinstance(items, list) or any((not isinstance(item, dict) for item in items)):
            raise UploadRecoveryEvidenceError('Upload registry structure is invalid.')
    else:
        items = []
    document_matches = [item for item in items if item.get('doc_id') == document_id]
    filename_matches = [item for item in items if item.get('stored_name') == stored_name]
    if len(document_matches) > 1 or len(filename_matches) > 1:
        classification = IDENTITY_CONFLICT
    elif document_matches or filename_matches:
        if len(document_matches) != 1 or len(filename_matches) != 1 or document_matches[0] is not filename_matches[0]:
            classification = IDENTITY_CONFLICT
        else:
            classification = MATCHED
    else:
        classification = ABSENT
    source_present = source_path.exists()
    if source_present and (not source_path.is_file()):
        raise UploadRecoveryEvidenceError('Uploaded source is not a regular file.')
    if classification == MATCHED and (not source_present):
        classification = MISSING_SOURCE
    elif classification == ABSENT and source_present:
        classification = ORPHAN_SOURCE
    return UploadRecoveryEvidence(classification=classification, workspace_id=workspace, document_id=document_id, stored_name=stored_name, registry_present=bool(document_matches or filename_matches), source_present=source_present)

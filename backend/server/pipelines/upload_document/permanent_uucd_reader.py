from __future__ import annotations

import json
import re

from pathlib import Path
from typing import Any

from backend.server.universal_unified_content_document.uucd_persistence_v1 import (
    UUCD_STORE_ROOT_RELATIVE,
    canonical_uucd_content_ref_v1,
)


_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class PermanentUUCDReaderError(RuntimeError):
    """Permanent UUCD identities cannot be verified safely."""


def _require_safe_permanent_uucd_path_v1(
    path, *, directory=False
):
    from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
        _require_safe_recovery_journal_path_v1,
        UploadRecoveryStoreError,
    )

    try:
        return _require_safe_recovery_journal_path_v1(
            path,
            directory=directory,
        )
    except UploadRecoveryStoreError as exc:
        raise PermanentUUCDReaderError(
            "Unsafe or unavailable permanent UUCD storage."
        ) from exc


def _decode_permanent_uucd_json_v1(raw):
    from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
        _strict_recovery_journal_pairs_v1,
        _reject_recovery_journal_constant_v1,
        _strict_recovery_journal_float_v1,
    )

    try:
        return json.loads(
            raw,
            object_pairs_hook=_strict_recovery_journal_pairs_v1,
            parse_constant=_reject_recovery_journal_constant_v1,
            parse_float=_strict_recovery_journal_float_v1,
        )
    except (ValueError, TypeError, UnicodeError) as exc:
        raise PermanentUUCDReaderError(
            "Permanent UUCD JSON integrity validation failed."
        ) from exc


def load_workspace_permanent_uucd_identities(*, project_root: str | Path, workspace_id: str) -> list[dict[str, Any]]:
    """Read and validate the workspace's permanent UUCD identities.

    This reader performs no mutations and does not authorize reuse.

    The caller must establish a transaction-consistent read
    before using the result to approve a new document commit.
    """
    if not isinstance(workspace_id, str):
        raise PermanentUUCDReaderError('Workspace ID must be a string.')
    if not workspace_id.strip():
        raise PermanentUUCDReaderError('Workspace ID must not be empty.')
    try:
        from backend.server.universal_unified_content_document.uucd_persistence_v1 import _require_workspace_id
        _require_workspace_id(workspace_id)
    except Exception as exc:
        raise PermanentUUCDReaderError('Invalid canonical workspace identity.') from exc
    root = _require_safe_permanent_uucd_path_v1(Path(project_root), directory=True)
    if not root.is_dir():
        raise PermanentUUCDReaderError('Project root does not exist.')
    store_root = _require_safe_permanent_uucd_path_v1(root / UUCD_STORE_ROOT_RELATIVE, directory=True)
    workspace_root = store_root / workspace_id
    directory = workspace_root / 'documents'
    _require_safe_permanent_uucd_path_v1(workspace_root, directory=True)
    _require_safe_permanent_uucd_path_v1(directory, directory=True)
    if workspace_root.is_symlink() or directory.is_symlink():
        raise PermanentUUCDReaderError('Canonical UUCD directory must not be a symbolic link.')
    if not directory.is_dir():
        raise PermanentUUCDReaderError('Permanent UUCD workspace directory is missing.')
    if directory.resolve().parent != workspace_root.resolve():
        raise PermanentUUCDReaderError('Permanent UUCD directory containment failed.')
    try:
        paths = sorted(directory.glob('*.json'))
    except OSError as exc:
        raise PermanentUUCDReaderError('Cannot enumerate permanent UUCD records.') from exc
    if not paths:
        raise PermanentUUCDReaderError('No permanent UUCD records were found.')
    records: list[dict[str, Any]] = []
    for path in paths:
        _require_safe_permanent_uucd_path_v1(path)
        if path.is_symlink() or not path.is_file():
            raise PermanentUUCDReaderError(f'Unsafe permanent record: {path.name}')
        try:
            record = _decode_permanent_uucd_json_v1(path.read_text(encoding='utf-8'))
        except (OSError, UnicodeError, ValueError) as exc:
            raise PermanentUUCDReaderError(f'Unreadable permanent record: {path.name}') from exc
        if not isinstance(record, dict):
            raise PermanentUUCDReaderError(f'Invalid permanent record: {path.name}')
        document_id = record.get('document_id')
        if not isinstance(document_id, str) or document_id != path.stem or record.get('workspace_id') != workspace_id:
            raise PermanentUUCDReaderError(f'Identity mismatch: {path.name}')
        try:
            expected_ref = canonical_uucd_content_ref_v1(workspace_id=workspace_id, document_id=document_id)
        except Exception as exc:
            raise PermanentUUCDReaderError(f'Noncanonical document ID: {path.name}') from exc
        if (root / expected_ref).resolve() != path.resolve():
            raise PermanentUUCDReaderError(f'Canonical path mismatch: {path.name}')
        content_ref = record.get('content_ref')
        if not isinstance(content_ref, str) or content_ref.replace('\\', '/') != expected_ref:
            raise PermanentUUCDReaderError(f'Content reference mismatch: {path.name}')
        content_hash = record.get('content_hash')
        if not isinstance(content_hash, str) or _SHA256.fullmatch(content_hash) is None:
            raise PermanentUUCDReaderError(f'Invalid content hash: {path.name}')
        persistence = record.get('persistence')
        metadata = record.get('metadata')
        if not isinstance(persistence, dict) or persistence.get('persistence_status') != 'PERSISTED_AND_VERIFIED' or (not isinstance(metadata, dict)) or (metadata.get('persistence_status') != 'PERSISTED_AND_VERIFIED') or (record.get('body_status') != 'STORED_AND_VERIFIED'):
            raise PermanentUUCDReaderError(f'Unverified persistence state: {path.name}')
        source_type = record.get('source_type')
        if not isinstance(source_type, str) or not source_type:
            raise PermanentUUCDReaderError(f'Invalid source type: {path.name}')
        records.append({'workspace_id': workspace_id, 'document_id': document_id, 'source_type': source_type, 'content_hash': content_hash})
    return records

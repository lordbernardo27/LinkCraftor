from __future__ import annotations

import json
import os
import tempfile

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from backend.server.pipelines.upload_document.upload_recovery_journal_contract import (
    PREPARED,
    validate_recovery_identity,
    validate_recovery_record,
    require_recovery_transition,
)


class UploadRecoveryStoreError(RuntimeError):
    """Recovery journal cannot be read or updated safely."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()



def _require_safe_recovery_journal_path_v1(
    path, *, directory=False, allow_missing=False
):
    from backend.server.common.canonical_storage_integrity_v1 import (
        require_safe_canonical_storage_path_v1,
        CanonicalStoragePathError,
    )

    try:
        return require_safe_canonical_storage_path_v1(
            path,
            directory=directory,
            allow_missing=allow_missing,
        )
    except CanonicalStoragePathError as exc:
        raise UploadRecoveryStoreError(str(exc)) from exc


def _journal_path(*, project_root: str | Path, workspace_id: str, content_hash: str) -> Path:
    identity = validate_recovery_identity(workspace_id=workspace_id, content_hash=content_hash)
    root = _require_safe_recovery_journal_path_v1(Path(project_root), directory=True)
    if not (root / 'backend/server/main.py').is_file():
        raise UploadRecoveryStoreError('Invalid project root.')
    base = root / 'backend/server/data/upload_recovery_journals'
    workspace_directory = base / identity.workspace_id
    if base.is_symlink() or workspace_directory.is_symlink():
        raise UploadRecoveryStoreError('Unsafe recovery journal directory.')
    return _require_safe_recovery_journal_path_v1(workspace_directory / (identity.content_hash + '.json'), allow_missing=True)


def _strict_recovery_journal_pairs_v1(pairs):
    from backend.server.common.canonical_storage_integrity_v1 import (
        _strict_recovery_journal_pairs_v1 as implementation,
    )
    return implementation(pairs)


def _reject_recovery_journal_constant_v1(value):
    from backend.server.common.canonical_storage_integrity_v1 import (
        _reject_recovery_journal_constant_v1 as implementation,
    )
    return implementation(value)


def _strict_recovery_journal_float_v1(value):
    from backend.server.common.canonical_storage_integrity_v1 import (
        _strict_recovery_journal_float_v1 as implementation,
    )
    return implementation(value)


def _read_path(path: Path) -> dict | None:
    path = _require_safe_recovery_journal_path_v1(path, allow_missing=True)
    if path.is_symlink():
        raise UploadRecoveryStoreError('Recovery journal symbolic link rejected.')
    if not path.exists():
        return None
    if not path.is_file():
        raise UploadRecoveryStoreError('Recovery journal is not a regular file.')
    try:
        record = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_strict_recovery_journal_pairs_v1, parse_constant=_reject_recovery_journal_constant_v1, parse_float=_strict_recovery_journal_float_v1)
        validated = validate_recovery_record(record)
    except Exception as exc:
        raise UploadRecoveryStoreError('Recovery journal is unreadable or invalid.') from exc
    if validated['workspace_id'] != path.parent.name or validated['content_hash'] != path.stem:
        raise UploadRecoveryStoreError('Recovery journal identity mismatch.')
    return validated


def _reject_unresolved_creation_staging(path: Path) -> None:
    """
    Fail closed when an interrupted journal-creation staging
    file remains within the workspace.

    Caller must hold the workspace transaction lock.
    No staging evidence is deleted or modified here.
    """

    directory = path.parent

    if not directory.exists():
        return

    if directory.is_symlink() or not directory.is_dir():
        raise UploadRecoveryStoreError(
            "Unsafe recovery staging directory."
        )

    try:
        unresolved = next(
            directory.glob(".recovery_create_*.tmp"),
            None,
        )
    except OSError as exc:
        raise UploadRecoveryStoreError(
            "Recovery staging evidence cannot be inspected."
        ) from exc

    if unresolved is not None:
        raise UploadRecoveryStoreError(
            "Unresolved recovery creation staging evidence; "
            "workspace reconciliation required."
        )


def read_upload_recovery_journal(
    *,
    project_root: str | Path,
    workspace_id: str,
    content_hash: str,
) -> dict | None:
    """Read a journal; reject corruption instead of ignoring it."""

    path = _journal_path(
        project_root=project_root,
        workspace_id=workspace_id,
        content_hash=content_hash,
    )

    _reject_unresolved_creation_staging(path)

    return _read_path(path)


def create_upload_recovery_journal(*, project_root: str | Path, workspace_id: str, content_hash: str, document_id: str, stored_name: str) -> dict:
    """Create a PREPARED record without replacing an existing one.

    Caller must hold the workspace content-transaction lock.
    """
    import re
    if not isinstance(document_id, str) or re.fullmatch('[0-9a-f]{32}', document_id) is None:
        raise UploadRecoveryStoreError('Planned source document ID is invalid.')
    if not isinstance(stored_name, str) or not stored_name.startswith(document_id + '__') or len(stored_name) > 256 or (stored_name in {'.', '..'}) or ('/' in stored_name) or (chr(92) in stored_name) or (':' in stored_name) or any((ord(char) < 32 for char in stored_name)):
        raise UploadRecoveryStoreError('Planned stored filename is invalid.')
    path = _journal_path(project_root=project_root, workspace_id=workspace_id, content_hash=content_hash)
    if path.is_symlink():
        raise UploadRecoveryStoreError('Unsafe existing recovery journal.')
    if path.exists():
        raise UploadRecoveryStoreError('Recovery journal already exists; reconciliation required.')
    path.parent.mkdir(parents=True, exist_ok=True)
    _require_safe_recovery_journal_path_v1(path.parent, directory=True)
    _reject_unresolved_creation_staging(path)
    timestamp = _now()
    record = validate_recovery_record({'schema_version': 1, 'workspace_id': workspace_id, 'content_hash': content_hash, 'state': PREPARED, 'transaction_id': uuid4().hex, 'created_at': timestamp, 'updated_at': timestamp, 'document_id': document_id, 'stored_name': stored_name})
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, prefix='.recovery_create_', suffix='.tmp', delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(record, handle, sort_keys=True, indent=2)
            handle.write('\n')
            handle.flush()
            os.fsync(handle.fileno())
        try:
            _require_safe_recovery_journal_path_v1(path, allow_missing=True)
            _require_safe_recovery_journal_path_v1(temporary)
            os.link(temporary, path)
        except FileExistsError as exc:
            raise UploadRecoveryStoreError('Recovery journal already exists; reconciliation required.') from exc
        except OSError as exc:
            raise UploadRecoveryStoreError('Atomic recovery journal publication is unavailable.') from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    _require_safe_recovery_journal_path_v1(path)
    if _read_path(path) != record:
        raise UploadRecoveryStoreError('Recovery journal creation could not be verified.')
    return record


def advance_upload_recovery_journal(*, project_root: str | Path, workspace_id: str, content_hash: str, transaction_id: str, expected_state: str, next_state: str, document_id: str | None=None, stored_name: str | None=None) -> dict:
    """Atomically replace a validated record with its next state.

    Caller must hold the workspace content-transaction lock.
    Never changes a different transaction's record.
    """
    path = _journal_path(project_root=project_root, workspace_id=workspace_id, content_hash=content_hash)
    _reject_unresolved_creation_staging(path)
    current = _read_path(path)
    if current is None:
        raise UploadRecoveryStoreError('Recovery journal missing; cannot advance.')
    if current['transaction_id'] != transaction_id or current['state'] != expected_state:
        raise UploadRecoveryStoreError('Recovery transaction identity or state conflict.')
    require_recovery_transition(current_state=expected_state, next_state=next_state)
    updated = dict(current)
    updated['state'] = next_state
    updated['updated_at'] = _now()
    if document_id is not None and document_id != current['document_id']:
        raise UploadRecoveryStoreError('Recovery document identity is immutable.')
    if stored_name is not None and stored_name != current['stored_name']:
        raise UploadRecoveryStoreError('Recovery stored filename is immutable.')
    updated = validate_recovery_record(updated)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, prefix='.recovery_', suffix='.tmp', delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(updated, handle, sort_keys=True, indent=2)
            handle.write('\n')
            handle.flush()
            os.fsync(handle.fileno())
        if _read_path(path) != current:
            raise UploadRecoveryStoreError('Recovery journal changed during transition.')
        _require_safe_recovery_journal_path_v1(path, allow_missing=True)
        _require_safe_recovery_journal_path_v1(temporary)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    _require_safe_recovery_journal_path_v1(path)
    if _read_path(path) != updated:
        raise UploadRecoveryStoreError('Recovery journal advancement could not be verified.')
    return updated

"""Canonical per-document UUCD persistence v1.

Responsibility
--------------
Persist exactly one finalized UUCD Record after the Universal Article
Body Store has independently verified the corresponding article body.

Canonical order:

    UUCD Engine
        ->
    Universal Handoff Envelope
        ->
    Body Store Writer
        ->
    body STORED_AND_VERIFIED
        ->
    finalized_uucd_record
        ->
    READY_FOR_UUCD_PERSISTENCE
        ->
    persist_finalized_uucd_v1()
        ->
    canonical per-document UUCD JSON

This component does not:
- build UUCD Records;
- write article body content;
- accept content_body inside a UUCD Record;
- execute runtime jobs;
- create queue jobs;
- perform semantic processing;
- manage lifecycle deletion/archive/purge;
- recreate the retired workspace-level aggregate UUCD store.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping


from backend.server.universal_article_body_store.body_store_repository_v1 import (
    verify_body,
)

from backend.server.universal_unified_content_document.uucd_engine_v1 import (
    REQUIRED_UUCD_RECORD_FIELDS,
    UUCD_SCHEMA_VERSION,
)


UUCD_PERSISTENCE_VERSION = (
    "uucd_persistence_v1"
)

UUCD_PERSISTENCE_SCHEMA_VERSION = (
    "uucd_persistence_record_v1"
)

UUCD_PERSISTENCE_CERTIFICATE_SCHEMA_VERSION = (
    "uucd_persistence_certificate_v1"
)

UUCD_STORE_ROOT_RELATIVE = (
    Path("backend")
    / "server"
    / "data"
    / "universal_unified_content_documents"
)

WORKSPACE_ID_PATTERN = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$"
)

DOCUMENT_ID_PATTERN = re.compile(
    r"^uucd_[a-f0-9]{32}$"
)

SHA256_PATTERN = re.compile(
    r"^[a-f0-9]{64}$"
)


class UUCDPersistenceError(RuntimeError):
    """Base error for canonical UUCD persistence."""


class UUCDPersistenceContractError(
    UUCDPersistenceError
):
    """Raised when the finalized UUCD input violates the contract."""


class UUCDPersistencePathError(
    UUCDPersistenceError
):
    """Raised when a UUCD persistence path is not canonical."""


class UUCDPersistenceConflictError(
    UUCDPersistenceError
):
    """Raised when different content already occupies content_ref."""


class UUCDPersistenceVerificationError(
    UUCDPersistenceError
):
    """Raised when persisted-record verification fails."""


def _utc_now_iso() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def _require_mapping(
    value: Any,
    *,
    field_name: str,
) -> Mapping[str, Any]:

    if not isinstance(
        value,
        Mapping,
    ):
        raise UUCDPersistenceContractError(
            f"{field_name} must be a mapping."
        )

    return value


def _require_non_empty_string(
    value: Any,
    *,
    field_name: str,
) -> str:

    if not isinstance(
        value,
        str,
    ):
        raise UUCDPersistenceContractError(
            f"{field_name} must be a string."
        )

    normalized = value.strip()

    if not normalized:
        raise UUCDPersistenceContractError(
            f"{field_name} must not be empty."
        )

    return normalized


def _require_positive_int(
    value: Any,
    *,
    field_name: str,
) -> int:

    if (
        not isinstance(
            value,
            int,
        )
        or isinstance(
            value,
            bool,
        )
        or value <= 0
    ):
        raise UUCDPersistenceContractError(
            f"{field_name} must be a positive integer."
        )

    return value


def _require_workspace_id(
    value: Any,
) -> str:

    workspace_id = _require_non_empty_string(
        value,
        field_name="workspace_id",
    )

    if not WORKSPACE_ID_PATTERN.fullmatch(
        workspace_id
    ):
        raise UUCDPersistenceContractError(
            "workspace_id is invalid."
        )

    return workspace_id


def _require_document_id(
    value: Any,
) -> str:

    document_id = _require_non_empty_string(
        value,
        field_name="document_id",
    )

    if not DOCUMENT_ID_PATTERN.fullmatch(
        document_id
    ):
        raise UUCDPersistenceContractError(
            "document_id is not a canonical UUCD identifier."
        )

    return document_id


def _require_sha256(
    value: Any,
    *,
    field_name: str,
) -> str:

    digest = _require_non_empty_string(
        value,
        field_name=field_name,
    ).casefold()

    if not SHA256_PATTERN.fullmatch(
        digest
    ):
        raise UUCDPersistenceContractError(
            f"{field_name} must be a SHA-256 digest."
        )

    return digest


def _project_root(project_root: str | Path) -> Path:
    root = _require_safe_uucd_persistence_path_v1(Path(project_root), directory=True)
    if not root.exists():
        raise UUCDPersistencePathError('project_root does not exist.')
    if not root.is_dir():
        raise UUCDPersistencePathError('project_root must be a directory.')
    return root


def _is_inside(
    child: Path,
    parent: Path,
) -> bool:

    try:
        child.relative_to(
            parent
        )
        return True

    except ValueError:
        return False


def canonical_uucd_content_ref_v1(
    *,
    workspace_id: str,
    document_id: str,
) -> str:
    """Return canonical project-relative per-document UUCD content_ref."""

    workspace = _require_workspace_id(
        workspace_id
    )

    document = _require_document_id(
        document_id
    )

    return (
        UUCD_STORE_ROOT_RELATIVE
        / workspace
        / "documents"
        / f"{document}.json"
    ).as_posix()


def _resolve_canonical_uucd_path(*, project_root: Path, workspace_id: str, document_id: str, supplied_content_ref: Any) -> Path:
    content_ref = _require_non_empty_string(supplied_content_ref, field_name='content_ref')
    normalized_supplied = content_ref.replace('\\', '/')
    expected_ref = canonical_uucd_content_ref_v1(workspace_id=workspace_id, document_id=document_id)
    if normalized_supplied != expected_ref:
        raise UUCDPersistencePathError('content_ref does not match the canonical per-document UUCD path.')
    supplied = Path(normalized_supplied)
    if supplied.is_absolute():
        raise UUCDPersistencePathError('content_ref must be project-relative.')
    store_root = _require_safe_uucd_persistence_path_v1(
        project_root / UUCD_STORE_ROOT_RELATIVE,
        directory=True,
        allow_missing=True,
    )
    workspace_root = _require_safe_uucd_persistence_path_v1(
        store_root / workspace_id / 'documents',
        directory=True,
        allow_missing=True,
    )
    target_path = _require_safe_uucd_persistence_path_v1(
        project_root / supplied, allow_missing=True
    )
    if not _is_inside(workspace_root, store_root):
        raise UUCDPersistencePathError('Workspace UUCD root escapes the canonical store.')
    if not _is_inside(target_path, workspace_root):
        raise UUCDPersistencePathError('content_ref escapes the canonical workspace UUCD directory.')
    if target_path.parent != workspace_root:
        raise UUCDPersistencePathError('UUCD JSON must be stored directly inside the workspace documents directory.')
    if target_path.suffix.casefold() != '.json':
        raise UUCDPersistencePathError('Canonical UUCD files must use .json.')
    if target_path.name != f'{document_id}.json':
        raise UUCDPersistencePathError('Canonical UUCD filename must match document_id.')
    return target_path


def _canonical_json_bytes(
    payload: Mapping[str, Any],
) -> bytes:

    try:
        text = json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )

    except (
        TypeError,
        ValueError,
    ) as exc:

        raise UUCDPersistenceContractError(
            "UUCD Record is not JSON serializable."
        ) from exc

    return (
        text
        + "\n"
    ).encode(
        "utf-8"
    )


def _canonical_fingerprint(
    payload: Mapping[str, Any],
) -> str:

    compact = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(
            ",",
            ":",
        ),
    ).encode(
        "utf-8"
    )

    return hashlib.sha256(
        compact
    ).hexdigest()


def _validate_finalized_record(
    finalized_uucd_record: Mapping[str, Any],
) -> dict[str, Any]:

    record = deepcopy(
        dict(
            finalized_uucd_record
        )
    )

    missing = sorted(
        REQUIRED_UUCD_RECORD_FIELDS
        - set(
            record
        )
    )

    if missing:
        raise UUCDPersistenceContractError(
            "Finalized UUCD Record is missing required fields: "
            + ", ".join(
                missing
            )
        )

    if "content_body" in record:
        raise UUCDPersistenceContractError(
            "Finalized UUCD Record must not contain content_body."
        )

    if record.get(
        "schema_version"
    ) != UUCD_SCHEMA_VERSION:
        raise UUCDPersistenceContractError(
            "Finalized UUCD Record schema_version is invalid."
        )

    workspace_id = _require_workspace_id(
        record.get(
            "workspace_id"
        )
    )

    document_id = _require_document_id(
        record.get(
            "document_id"
        )
    )

    content_hash = _require_sha256(
        record.get(
            "content_hash"
        ),
        field_name="content_hash",
    )

    body_ref = _require_non_empty_string(
        record.get(
            "body_ref"
        ),
        field_name="body_ref",
    )

    content_ref = _require_non_empty_string(
        record.get(
            "content_ref"
        ),
        field_name="content_ref",
    )

    body_length = _require_positive_int(
        record.get(
            "body_length"
        ),
        field_name="body_length",
    )

    body_word_count = _require_positive_int(
        record.get(
            "body_word_count"
        ),
        field_name="body_word_count",
    )

    if record.get(
        "body_status"
    ) != "STORED_AND_VERIFIED":
        raise UUCDPersistenceContractError(
            "body_status must be STORED_AND_VERIFIED before UUCD persistence."
        )

    metadata = _require_mapping(
        record.get(
            "metadata"
        ),
        field_name="metadata",
    )

    if metadata.get(
        "body_store_write_verified"
    ) is not True:
        raise UUCDPersistenceContractError(
            "metadata.body_store_write_verified must be true."
        )

    if metadata.get(
        "persistence_status"
    ) != "READY_FOR_UUCD_PERSISTENCE":
        raise UUCDPersistenceContractError(
            "metadata.persistence_status must be READY_FOR_UUCD_PERSISTENCE."
        )

    handoff = _require_mapping(
        record.get(
            "handoff"
        ),
        field_name="handoff",
    )

    if handoff.get(
        "next_stage"
    ) != "uucd_persistence":
        raise UUCDPersistenceContractError(
            "handoff.next_stage must be uucd_persistence."
        )

    if handoff.get(
        "eligible_for_uucd_persistence"
    ) is not True:
        raise UUCDPersistenceContractError(
            "handoff.eligible_for_uucd_persistence must be true."
        )

    if handoff.get(
        "body_store_verified"
    ) is not True:
        raise UUCDPersistenceContractError(
            "handoff.body_store_verified must be true."
        )

    return {
        "record":
            record,

        "workspace_id":
            workspace_id,

        "document_id":
            document_id,

        "content_hash":
            content_hash,

        "content_ref":
            content_ref,

        "body_ref":
            body_ref,

        "body_length":
            body_length,

        "body_word_count":
            body_word_count,

        "input_record_sha256":
            _canonical_fingerprint(
                record
            ),
    }


def _verify_body_prerequisite(
    *,
    project_root: Path,
    validated: Mapping[str, Any],
) -> dict[str, Any]:

    try:
        verification = verify_body(
            project_root=project_root,
            workspace_id=validated[
                "workspace_id"
            ],
            body_ref=validated[
                "body_ref"
            ],
            expected_content_hash=validated[
                "content_hash"
            ],
            expected_body_length=validated[
                "body_length"
            ],
            expected_body_word_count=validated[
                "body_word_count"
            ],
        )

    except Exception as exc:
        raise UUCDPersistenceVerificationError(
            "Body Store prerequisite verification failed."
        ) from exc

    if not isinstance(
        verification,
        Mapping,
    ):
        raise UUCDPersistenceVerificationError(
            "Body Store verification did not return a mapping."
        )

    if verification.get(
        "verification_status"
    ) != "VERIFIED":
        raise UUCDPersistenceVerificationError(
            "Body Store did not return VERIFIED."
        )

    if verification.get(
        "content_hash"
    ) != validated[
        "content_hash"
    ]:
        raise UUCDPersistenceVerificationError(
            "Verified body content_hash does not match the finalized UUCD Record."
        )

    if verification.get(
        "body_length"
    ) != validated[
        "body_length"
    ]:
        raise UUCDPersistenceVerificationError(
            "Verified body_length does not match the finalized UUCD Record."
        )

    if verification.get(
        "body_word_count"
    ) != validated[
        "body_word_count"
    ]:
        raise UUCDPersistenceVerificationError(
            "Verified body_word_count does not match the finalized UUCD Record."
        )

    return dict(
        verification
    )


def _build_persisted_record(
    *,
    validated: Mapping[str, Any],
    persisted_at: str,
) -> dict[str, Any]:

    record = deepcopy(
        validated[
            "record"
        ]
    )

    metadata = deepcopy(
        dict(
            record.get(
                "metadata"
            )
            or {}
        )
    )

    metadata[
        "persistence_status"
    ] = "PERSISTED_AND_VERIFIED"

    metadata[
        "uucd_persistence_version"
    ] = UUCD_PERSISTENCE_VERSION

    metadata[
        "uucd_persisted_at"
    ] = persisted_at

    record[
        "metadata"
    ] = metadata

    handoff = deepcopy(
        dict(
            record.get(
                "handoff"
            )
            or {}
        )
    )

    handoff.update(
        {
            "eligible_for_uucd_persistence":
                False,

            "uucd_persisted":
                True,

            "next_stage":
                "runtime_queue_handoff",
        }
    )

    record[
        "handoff"
    ] = handoff

    record[
        "persistence"
    ] = {
        "schema_version":
            UUCD_PERSISTENCE_SCHEMA_VERSION,

        "persistence_version":
            UUCD_PERSISTENCE_VERSION,

        "persistence_status":
            "PERSISTED_AND_VERIFIED",

        "storage_model":
            "PER_DOCUMENT_JSON",

        "input_record_sha256":
            validated[
                "input_record_sha256"
            ],

        "persisted_at":
            persisted_at,

        "content_body_stored_here":
            False,
    }

    return record


def _atomic_write(*, target_path: Path, payload: bytes, overwrite: bool=False) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode='wb', dir=str(target_path.parent), prefix='.' + target_path.name + '.', suffix='.tmp', delete=False) as handle:
            temporary_path = Path(handle.name)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        if overwrite:
            os.replace(temporary_path, target_path)
            temporary_path = None
        else:
            try:
                os.link(temporary_path, target_path)
            except FileExistsError as exc:
                raise UUCDPersistenceConflictError('Concurrent canonical UUCD destination conflict.') from exc
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _load_existing_record(target_path: Path) -> dict[str, Any]:
    _require_safe_uucd_persistence_path_v1(target_path)
    if target_path.is_symlink():
        raise UUCDPersistenceConflictError('Canonical UUCD target must not be a symbolic link.')
    if not target_path.is_file():
        raise UUCDPersistenceConflictError('Canonical UUCD target exists but is not a regular file.')
    try:
        raw = target_path.read_bytes()
        decoded = raw.decode('utf-8')
        loaded = _strict_persistence_json_v1(decoded)
    except Exception as exc:
        raise UUCDPersistenceVerificationError('Existing canonical UUCD JSON cannot be read safely.') from exc
    if not isinstance(loaded, dict):
        raise UUCDPersistenceVerificationError('Existing canonical UUCD JSON must contain an object.')
    return loaded


def _verify_persisted_record(
    *,
    target_path: Path,
    expected_record: Mapping[str, Any],
) -> dict[str, Any]:

    loaded = _load_existing_record(
        target_path
    )

    if loaded != dict(
        expected_record
    ):
        raise UUCDPersistenceVerificationError(
            "Persisted UUCD readback does not exactly match the expected record."
        )

    raw = target_path.read_bytes()

    return {
        "verification_status":
            "VERIFIED",

        "json_valid":
            True,

        "utf8_valid":
            True,

        "exact_record_match":
            True,

        "serialized_byte_length":
            len(
                raw
            ),

        "serialized_sha256":
            hashlib.sha256(
                raw
            ).hexdigest(),

        "content_body_present":
            "content_body" in loaded,
    }



def _timestamp_only_retry_matches(existing: Mapping[str, Any], incoming: Mapping[str, Any]) -> bool:
    """Recognize verified retries differing only by body-write time."""
    existing_metadata = existing.get('metadata')
    incoming_metadata = incoming.get('metadata')
    persistence = existing.get('persistence')
    if not all((isinstance(value, Mapping) for value in (existing_metadata, incoming_metadata, persistence))):
        return False
    old_timestamp = existing_metadata.get('body_store_write_timestamp')
    new_timestamp = incoming_metadata.get('body_store_write_timestamp')
    old_fingerprint = persistence.get('input_record_sha256')
    persisted_at = persistence.get('persisted_at')
    if not all((isinstance(value, str) and value.strip() for value in (old_timestamp, new_timestamp, old_fingerprint, persisted_at))):
        return False
    if old_timestamp == new_timestamp:
        return False
    if persistence.get('persistence_status') != 'PERSISTED_AND_VERIFIED':
        return False
    candidate = deepcopy(dict(incoming))
    candidate['metadata'] = deepcopy(dict(incoming_metadata))
    candidate['metadata']['body_store_write_timestamp'] = old_timestamp
    candidate_fingerprint = _canonical_fingerprint(candidate)
    if candidate_fingerprint != old_fingerprint:
        return False
    reconstructed = _build_persisted_record(validated={'record': candidate, 'input_record_sha256': candidate_fingerprint}, persisted_at=persisted_at)
    return _canonical_json_bytes(reconstructed) == _canonical_json_bytes(dict(existing))


def persist_finalized_uucd_v1(finalized_uucd_record: Mapping[str, Any], *, project_root: str | Path, overwrite: bool=False) -> dict[str, Any]:
    """Persist one finalized UUCD Record to its canonical per-document JSON."""
    if not isinstance(finalized_uucd_record, Mapping):
        raise UUCDPersistenceContractError('finalized_uucd_record must be a mapping.')
    if not isinstance(overwrite, bool):
        raise UUCDPersistenceContractError('overwrite must be boolean.')
    root = _project_root(project_root)
    validated = _validate_finalized_record(finalized_uucd_record)
    target_path = _resolve_canonical_uucd_path(project_root=root, workspace_id=validated['workspace_id'], document_id=validated['document_id'], supplied_content_ref=validated['content_ref'])
    body_verification = _verify_body_prerequisite(project_root=root, validated=validated)
    action = 'CREATED'
    persisted_record: dict[str, Any]
    previous_bytes: bytes | None = None
    if target_path.exists():
        existing = _load_existing_record(target_path)
        existing_persistence = existing.get('persistence')
        if isinstance(existing_persistence, Mapping) and (_exact_persisted_retry_matches_v1(existing, validated) or _timestamp_only_retry_matches(existing, validated['record'])):
            persisted_record = existing
            action = 'EXISTING_IDENTICAL_REUSED'
        elif not overwrite:
            raise UUCDPersistenceConflictError('A different canonical UUCD Record already exists for this document_id.')
        else:
            previous_bytes = target_path.read_bytes()
            persisted_record = _build_persisted_record(validated=validated, persisted_at=_utc_now_iso())
            action = 'OVERWRITTEN'
    else:
        persisted_record = _build_persisted_record(validated=validated, persisted_at=_utc_now_iso())
    if action != 'EXISTING_IDENTICAL_REUSED':
        serialized = _canonical_json_bytes(persisted_record)
        try:
            _atomic_write(target_path=target_path, payload=serialized, overwrite=action == 'OVERWRITTEN')
            persistence_verification = _verify_persisted_record(target_path=target_path, expected_record=persisted_record)
        except Exception:
            if action == 'OVERWRITTEN':
                if previous_bytes is not None:
                    _atomic_write(target_path=target_path, payload=previous_bytes, overwrite=True)
            raise
    else:
        persistence_verification = _verify_persisted_record(target_path=target_path, expected_record=persisted_record)
    if persistence_verification.get('content_body_present'):
        raise UUCDPersistenceVerificationError('Persisted UUCD unexpectedly contains content_body.')
    certificate = {'certificate_schema_version': UUCD_PERSISTENCE_CERTIFICATE_SCHEMA_VERSION, 'persistence_version': UUCD_PERSISTENCE_VERSION, 'certificate_status': 'CERTIFIED', 'workspace_id': validated['workspace_id'], 'document_id': validated['document_id'], 'content_ref': validated['content_ref'], 'body_ref': validated['body_ref'], 'content_hash': validated['content_hash'], 'body_length': validated['body_length'], 'body_word_count': validated['body_word_count'], 'body_verification': body_verification, 'persistence_verification': persistence_verification, 'persistence_action': action, 'uucd_record_persisted': True, 'content_body_persisted_in_uucd': False, 'runtime_executed': False, 'queue_job_created': False, 'semantic_processing_performed': False, 'certified_at': _utc_now_iso()}
    return {'persistence_status': 'PERSISTED_AND_VERIFIED', 'persistence_action': action, 'uucd_path': str(target_path), 'persisted_uucd_record': persisted_record, 'persistence_certificate': certificate, 'next_stage': 'runtime_queue_handoff'}


def explain_uucd_persistence_v1() -> dict[str, Any]:
    """Return the canonical Stage 9 persistence contract."""

    return {
        "component":
            "Canonical UUCD Persistence",

        "version":
            UUCD_PERSISTENCE_VERSION,

        "input":
            "finalized_uucd_record",

        "required_schema":
            UUCD_SCHEMA_VERSION,

        "required_body_status":
            "STORED_AND_VERIFIED",

        "required_input_persistence_status":
            "READY_FOR_UUCD_PERSISTENCE",

        "independent_body_store_verification":
            True,

        "storage_model":
            "PER_DOCUMENT_JSON",

        "canonical_root":
            UUCD_STORE_ROOT_RELATIVE.as_posix(),

        "content_body_allowed":
            False,

        "atomic_write":
            True,

        "idempotent_identical_reuse":
            True,

        "conflict_rejection":
            True,

        "post_write_readback_verification":
            True,

        "runtime_executed":
            False,

        "queue_job_created":
            False,

        "semantic_processing":
            False,

        "next_stage":
            "runtime_queue_handoff",
    }


def load_persisted_uucd_for_runtime_v1(
    *,
    project_root: str | Path,
    workspace_id: str,
    document_id: str,
    content_ref: str,
    content_hash: str,
    source_type: str,
    body_ref: str,
    persistence_fingerprint: str,
) -> dict[str, Any]:
    """Read one canonical persisted UUCD for a runtime request.

    This function performs no job submission or worker execution.
    """

    root = Path(project_root).resolve()

    workspace_id = _require_workspace_id(workspace_id)
    document_id = _require_document_id(document_id)
    content_hash = _require_sha256(
        content_hash,
        field_name="content_hash",
    )

    target_path = _resolve_canonical_uucd_path(
        project_root=root,
        workspace_id=workspace_id,
        document_id=document_id,
        supplied_content_ref=content_ref,
    )

    record = _load_existing_record(target_path)

    if record.get("workspace_id") != workspace_id:
        raise UUCDPersistenceVerificationError(
            "Persisted UUCD workspace identity mismatch."
        )

    if record.get("document_id") != document_id:
        raise UUCDPersistenceVerificationError(
            "Persisted UUCD document identity mismatch."
        )

    if record.get("content_hash") != content_hash:
        raise UUCDPersistenceVerificationError(
            "Persisted UUCD content hash mismatch."
        )

    if record.get("content_ref") != content_ref:
        raise UUCDPersistenceVerificationError(
            "Persisted UUCD content reference mismatch."
        )

    if record.get("body_status") != "STORED_AND_VERIFIED":
        raise UUCDPersistenceVerificationError(
            "Persisted UUCD body is not verified."
        )

    persistence = record.get("persistence")

    if (
        not isinstance(persistence, dict)
        or persistence.get("persistence_status")
        != "PERSISTED_AND_VERIFIED"
    ):
        raise UUCDPersistenceVerificationError(
            "Persisted UUCD verification evidence is invalid."
        )

    if "content_body" in record:
        raise UUCDPersistenceVerificationError(
            "Persisted UUCD must not contain article body text."
        )

    source_type = _require_non_empty_string(
        source_type,
        field_name="source_type",
    )
    body_ref = _require_non_empty_string(
        body_ref,
        field_name="body_ref",
    )
    persistence_fingerprint = _require_sha256(
        persistence_fingerprint,
        field_name="persistence_fingerprint",
    )

    if record.get("source_type") != source_type:
        raise UUCDPersistenceVerificationError(
            "Runtime source_type does not match persisted UUCD."
        )

    if record.get("body_ref") != body_ref:
        raise UUCDPersistenceVerificationError(
            "Runtime body_ref does not match persisted UUCD."
        )

    if (
        persistence.get("input_record_sha256")
        != persistence_fingerprint
    ):
        raise UUCDPersistenceVerificationError(
            "Runtime persistence fingerprint does not match UUCD."
        )

    verify_persisted_record_integrity_v1(record)
    return record



def _exact_persisted_retry_matches_v1(existing, validated):

    information = existing.get("persistence")

    if not isinstance(information, Mapping):
        return False

    if (
        information.get("input_record_sha256")
        != validated["input_record_sha256"]
    ):
        return False

    persisted_at = information.get("persisted_at")

    if not isinstance(persisted_at, str) or not persisted_at.strip():
        return False

    reconstructed = _build_persisted_record(
        validated=validated,
        persisted_at=persisted_at,
    )

    return (
        _canonical_json_bytes(reconstructed)
        == _canonical_json_bytes(dict(existing))
    )


def _strict_persistence_json_v1(decoded):

    from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
        _strict_recovery_journal_pairs_v1,
        _reject_recovery_journal_constant_v1,
        _strict_recovery_journal_float_v1,
    )

    return json.loads(
        decoded,
        object_pairs_hook=_strict_recovery_journal_pairs_v1,
        parse_constant=_reject_recovery_journal_constant_v1,
        parse_float=_strict_recovery_journal_float_v1,
    )


def _require_safe_uucd_persistence_path_v1(
    path, *, directory=False, allow_missing=False
):

    from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
        _require_safe_recovery_journal_path_v1,
        UploadRecoveryStoreError,
    )

    try:
        return _require_safe_recovery_journal_path_v1(
            path,
            directory=directory,
            allow_missing=allow_missing,
        )

    except UploadRecoveryStoreError as exc:
        raise UUCDPersistencePathError(
            "Unsafe canonical UUCD persistence storage."
        ) from exc


def verify_persisted_record_integrity_v1(existing: Mapping[str, Any]) -> dict[str, Any]:
    """Verify a permanent record using its original canonical fingerprint.

    Return the reconstructed finalized record. Never modify the input,
    regenerate stored evidence, write files or authorize runtime work.
    """
    if not isinstance(existing, Mapping):
        raise UUCDPersistenceVerificationError(
            "Canonical record integrity requires a mapping."
        )

    for field in ("metadata", "handoff", "persistence"):
        if not isinstance(existing.get(field), dict):
            raise UUCDPersistenceVerificationError(
                "Canonical record integrity evidence invalid: " + field
            )

    fingerprint = existing["persistence"].get("input_record_sha256")
    if not isinstance(fingerprint, str) or not SHA256_PATTERN.fullmatch(fingerprint):
        raise UUCDPersistenceVerificationError(
            "Canonical persistence fingerprint is invalid."
        )

    finalized = deepcopy(existing)

    stored_persistence = finalized.pop("persistence")

    finalized["metadata"].pop(
        "uucd_persistence_version", None
    )

    finalized["metadata"].pop(
        "uucd_persisted_at", None
    )

    finalized["metadata"]["persistence_status"] = (
        "READY_FOR_UUCD_PERSISTENCE"
    )

    finalized["handoff"].pop(
        "uucd_persisted", None
    )

    finalized["handoff"].update({
        "eligible_for_uucd_persistence": True,
        "next_stage": "uucd_persistence",
    })

    validated = _validate_finalized_record(finalized)

    if (
        validated["input_record_sha256"]
        != stored_persistence["input_record_sha256"]
    ):
        raise UUCDPersistenceVerificationError(
            "Original finalized record fingerprint mismatch."
        )

    if not _exact_persisted_retry_matches_v1(
        existing,
        validated,
    ):
        raise UUCDPersistenceVerificationError(
            "Existing permanent record reconstruction failed."
        )

    return finalized


def persist_version_aware_envelope_v1(
    envelope,
    *,
    project_root,
    require_existing=False,
):
    """Persist or reuse one verified canonical content version.

    The operational caller must hold the existing workspace
    lifecycle transaction lock through this operation and any
    subsequent governance or committed-state verification.

    This authority does not authorize sources, register versions,
    submit runtime jobs or perform semantic processing.
    """
    from copy import deepcopy

    from backend.server.universal_unified_content_document import (
        uucd_engine_v1 as engine,
    )

    from backend.server.universal_article_body_store import (
        body_store_writer_v1 as writer,
    )

    if not isinstance(require_existing, bool):
        raise UUCDPersistenceContractError(
            "require_existing must be boolean."
        )

    root = _project_root(project_root)

    prepared = engine.prepare_version_aware_uucd_envelope_v1(
        envelope,
        project_root=root,
    )

    canonical = prepared["envelope"]
    incoming = canonical["uucd_record"]
    existing = prepared["existing_persisted_record"]

    if require_existing and existing is None:
        raise UUCDPersistenceConflictError(
            "Required committed canonical record is missing."
        )

    if existing is not None:

        if prepared["physical_verified"] is not True:
            raise UUCDPersistenceVerificationError(
                "Existing canonical evidence is not verified."
            )

        fields = (
            "workspace_id",
            "source_type",
            "source_id",
            "document_id",
            "content_hash",
            "content_ref",
            "body_ref",
            "body_length",
            "body_word_count",
        )

        if any(
            existing.get(field) != incoming.get(field)
            for field in fields
        ):
            raise UUCDPersistenceConflictError(
                "Existing canonical version identity conflict."
            )

        # Recover the exact original finalized record
        # from the verified permanent representation.
        #
        # Preserve existing metadata rather than replacing
        # it with transient or retitled incoming metadata.

        finalized = verify_persisted_record_integrity_v1(existing)

        # Body Store independently verifies exact incoming
        # body bytes against the existing canonical body.

        body_result = writer.write_verified_body_from_envelope_v1(
            canonical,
            project_root=root,
            overwrite=False,
        )

        if (
            body_result.get("write_status")
            != "STORED_AND_VERIFIED"
            or body_result["write_certificate"].get(
                "existing_file_action"
            )
            != "EXISTING_IDENTICAL_REUSED"
        ):
            raise UUCDPersistenceVerificationError(
                "Existing verified body was not reused."
            )

        body_result = deepcopy(body_result)
        body_result["finalized_uucd_record"] = finalized

        persisted = persist_finalized_uucd_v1(
            finalized,
            project_root=root,
            overwrite=False,
        )

        if (
            persisted.get("persistence_action")
            != "EXISTING_IDENTICAL_REUSED"
            or persisted.get("persisted_uucd_record")
            != existing
        ):
            raise UUCDPersistenceVerificationError(
                "Existing permanent canonical record was not reused."
            )

        disposition = "REUSED_VERIFIED"

    else:

        body_result = writer.write_verified_body_from_envelope_v1(
            canonical,
            project_root=root,
            overwrite=False,
        )

        if (
            body_result.get("write_status")
            != "STORED_AND_VERIFIED"
        ):
            raise UUCDPersistenceVerificationError(
                "Canonical Body Store verification failed."
            )

        persisted = persist_finalized_uucd_v1(
            body_result["finalized_uucd_record"],
            project_root=root,
            overwrite=False,
        )

        body_action = body_result[
            "write_certificate"
        ]["existing_file_action"]

        if body_action == "EXISTING_IDENTICAL_REUSED":
            disposition = "RECOVERED_VERIFIED_BODY"

        elif body_action == "CREATED":
            disposition = "CREATED_VERIFIED"

        else:
            raise UUCDPersistenceVerificationError(
                "Unexpected physical body disposition."
            )

    if (
        persisted.get("persistence_status")
        != "PERSISTED_AND_VERIFIED"
    ):
        raise UUCDPersistenceVerificationError(
            "Canonical permanent persistence failed."
        )

    record = persisted["persisted_uucd_record"]

    for field in (
        "workspace_id",
        "source_type",
        "source_id",
        "document_id",
        "content_hash",
        "content_ref",
        "body_ref",
    ):
        if record.get(field) != incoming.get(field):
            raise UUCDPersistenceVerificationError(
                "Canonical persistence identity mismatch: "
                + field
            )

    return {
        "status": "VERSION_AWARE_PERSISTENCE_COMPLETE",
        "disposition": disposition,
        "identity_resolution": prepared["identity_resolution"],
        "body_store_result": body_result,
        "persistence_result": persisted,
        "persisted_uucd_record": record,
        "governance_performed": False,
        "runtime_executed": False,
        "queue_job_created": False,
        "semantic_processing_performed": False,
    }

# LC_CANONICAL_CONVERGENCE_CORPUS_OUTPUT_V1

def load_verified_uucd_convergence_output_v1(
    *,
    workspace_id,
    project_root,
):
    # Explicit workspace-level output boundary.
    # No article persistence, governance mutation,
    # runtime registration or job execution.

    from backend.server.universal_unified_content_document import (
        uucd_corpus_deduplication_v1 as deduplication,
    )

    selection = (
        deduplication
        .load_canonical_uucd_corpus_selection_v1(
            workspace_id=workspace_id,
            project_root=project_root,
        )
    )

    if (
        selection.get("status")
        != "CANONICAL_CORPUS_SELECTION_COMPLETE"
    ):
        raise UUCDPersistenceVerificationError(
            "Canonical corpus selection incomplete."
        )

    if selection.get("workspace_id") != workspace_id:
        raise UUCDPersistenceVerificationError(
            "Canonical corpus workspace mismatch."
        )

    eligible = selection["eligible_sources"]
    blocked = selection["blocked_sources"]
    groups = selection["selected_content_groups"]

    eligible_ids = {
        item["document_id"]
        for item in eligible
    }

    blocked_ids = {
        item["document_id"]
        for item in blocked
    }

    if eligible_ids & blocked_ids:
        raise UUCDPersistenceVerificationError(
            "Conflicting source eligibility."
        )

    if (
        len(eligible_ids) != len(eligible)
        or len(blocked_ids) != len(blocked)
        or len(eligible_ids | blocked_ids)
        != selection["source_record_count"]
    ):
        raise UUCDPersistenceVerificationError(
            "Canonical source population mismatch."
        )

    grouped_ids = set()
    group_hashes = set()
    group_ids = set()
    unique_content = []

    for group in groups:

        content_hash = group["content_hash"]
        group_id = group["content_group_id"]

        if (
            content_hash in group_hashes
            or group_id in group_ids
        ):
            raise UUCDPersistenceVerificationError(
                "Repeated unique content group."
            )

        members = group["eligible_document_ids"]

        if (
            not members
            or len(members) != len(set(members))
            or len(members)
            != group["eligible_member_count"]
        ):
            raise UUCDPersistenceVerificationError(
                "Invalid content group membership."
            )

        if (
            not set(members).issubset(eligible_ids)
            or grouped_ids.intersection(members)
        ):
            raise UUCDPersistenceVerificationError(
                "Invalid eligible group coverage."
            )

        representative = group[
            "representative_document_id"
        ]

        if representative not in members:
            raise UUCDPersistenceVerificationError(
                "Invalid content representative."
            )

        grouped_ids.update(members)
        group_hashes.add(content_hash)
        group_ids.add(group_id)

        unique_content.append({
            "content_group_id": group_id,
            "content_hash": content_hash,
            "representative_document_id":
                representative,
            "representative_body_ref":
                group["representative_body_ref"],
            "source_document_ids": list(members),
            "source_count": len(members),
            "processing_authority_granted": False,
        })

    if grouped_ids != eligible_ids:
        raise UUCDPersistenceVerificationError(
            "Incomplete eligible content coverage."
        )

    if (
        len(unique_content)
        != selection["eligible_unique_content_count"]
    ):
        raise UUCDPersistenceVerificationError(
            "Unique content population mismatch."
        )

    return {
        "schema_version":
            "verified_uucd_convergence_output_v1",

        "status":
            "VERIFIED_UUCD_CONVERGENCE_OUTPUT_COMPLETE",

        "workspace_id": workspace_id,

        "source_record_count":
            selection["source_record_count"],

        "verified_unique_body_count":
            selection["unique_verified_content_count"],

        "eligible_source_count": len(eligible),

        "blocked_source_count": len(blocked),

        "unique_content_count": len(unique_content),

        "redundant_body_count":
            len(eligible) - len(unique_content),

        "semantic_context_group_count":
            selection["semantic_input_group_count"],

        "unique_content_output": unique_content,

        "eligible_source_records": eligible,

        "blocked_source_records": blocked,

        "semantic_context_groups":
            selection["semantic_input_groups"],

        "source_records_deleted": False,

        "semantic_result_reuse_performed": False,

        "processing_authority_granted": False,

        "runtime_job_submitted": False,

        "runtime_executed": False,
    }

# LC_UUCD_CORPUS_COMPLETION_CONTRACT_V1

def complete_verified_uucd_corpus_v1(
    *,
    workspace_id,
    project_root,
):
    from hashlib import sha256
    import json

    output = load_verified_uucd_convergence_output_v1(
        workspace_id=workspace_id,
        project_root=project_root,
    )

    if (
        output.get("status")
        != "VERIFIED_UUCD_CONVERGENCE_OUTPUT_COMPLETE"
    ):
        raise UUCDPersistenceVerificationError(
            "Verified convergence output unavailable."
        )

    if output.get("workspace_id") != workspace_id:
        raise UUCDPersistenceVerificationError(
            "Corpus completion workspace mismatch."
        )

    eligible = {
        item["document_id"]: item
        for item in output["eligible_source_records"]
    }

    references = []
    seen_hashes = set()
    seen_documents = set()

    for group in output["unique_content_output"]:

        digest = group["content_hash"]

        if digest in seen_hashes:
            raise UUCDPersistenceVerificationError(
                "Repeated content in completion manifest."
            )

        document_ids = group["source_document_ids"]

        representative = group[
            "representative_document_id"
        ]

        if (
            representative not in eligible
            or representative not in document_ids
        ):
            raise UUCDPersistenceVerificationError(
                "Invalid completion representative."
            )

        members = []

        for document_id in sorted(document_ids):

            if (
                document_id not in eligible
                or document_id in seen_documents
            ):
                raise UUCDPersistenceVerificationError(
                    "Invalid completion source membership."
                )

            item = eligible[document_id]

            if (
                item["content_hash"] != digest
                or item["workspace_id"] != workspace_id
                or item["source_readiness"].get(
                    "eligible"
                ) is not True
                or item["source_readiness"].get(
                    "readiness_status"
                ) != "READY"
            ):
                raise UUCDPersistenceVerificationError(
                    "Ineligible or conflicting source member."
                )

            members.append({
                "document_id": document_id,
                "source_id": item["source_id"],
                "source_type": item["source_type"],
                "content_ref": item["content_ref"],
                "body_ref": item["body_ref"],
                "semantic_input_fingerprint":
                    item["semantic_input_fingerprint"],
            })

            seen_documents.add(document_id)

        reference = eligible[representative]

        if (
            reference["body_ref"]
            != group["representative_body_ref"]
            or reference["content_hash"] != digest
        ):
            raise UUCDPersistenceVerificationError(
                "Completion body reference mismatch."
            )

        references.append({
            "content_group_id":
                group["content_group_id"],
            "content_hash": digest,
            "representative_document_id":
                representative,
            "representative_body_ref":
                group["representative_body_ref"],
            "source_members": members,
        })

        seen_hashes.add(digest)

    if seen_documents != set(eligible):
        raise UUCDPersistenceVerificationError(
            "Completion source coverage incomplete."
        )

    if len(references) != output["unique_content_count"]:
        raise UUCDPersistenceVerificationError(
            "Completion content population differs."
        )

    references.sort(
        key=lambda item: item["content_group_id"]
    )

    manifest = {
        "schema_version":
            "verified_uucd_corpus_manifest_v1",

        "workspace_id": workspace_id,

        "source_record_count":
            output["source_record_count"],

        "eligible_source_count":
            len(eligible),

        "blocked_source_count":
            output["blocked_source_count"],

        "unique_body_count":
            len(references),

        "redundant_body_count":
            len(eligible) - len(references),

        "semantic_context_group_count":
            output["semantic_context_group_count"],

        "content_references":
            references,

        "blocked_document_ids": sorted(
            item["document_id"]
            for item in output["blocked_source_records"]
        ),

        "semantic_context_groups":
            output["semantic_context_groups"],

        "processing_authority_granted": False,
        "semantic_result_reuse_performed": False,
        "runtime_job_submitted": False,
        "runtime_executed": False,
    }

    fingerprint = sha256(
        json.dumps(
            manifest,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()

    return {
        "status":
            "VERIFIED_UUCD_CORPUS_COMPLETION_COMPLETE",
        "manifest": manifest,
        "manifest_sha256": fingerprint,
    }

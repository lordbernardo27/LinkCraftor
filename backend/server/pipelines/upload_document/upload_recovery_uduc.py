
"""Verified, non-destructive UDUC persistence for upload recovery."""

from __future__ import annotations

import json
import os
import tempfile

from copy import deepcopy
from pathlib import Path
from datetime import datetime

from backend.server.stores import (
    uploaded_document_unified_content as uduc,
)
from backend.server.pipelines.upload_document.preallocated_upload_identity import (
    validate_preallocated_upload_identity,
)
from backend.server.pipelines.upload_document.content_identity_gate import (
    canonical_upload_content_hash,
)
from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
    _require_safe_recovery_journal_path_v1,
    _strict_recovery_journal_pairs_v1,
    _reject_recovery_journal_constant_v1,
    _strict_recovery_journal_float_v1,
)
from backend.server.universal_unified_content_document.uucd_engine_v1 import (
    build_transient_uucd_from_uduc_v1,
)
from backend.server.universal_unified_content_document.uucd_persistence_v1 import (
    _require_workspace_id,
)


class UploadRecoveryUDUCError(RuntimeError):
    """Recovery UDUC cannot be safely created or reused."""


def _read_recovery_uduc_v1(path):

    _require_safe_recovery_journal_path_v1(path)

    record = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_strict_recovery_journal_pairs_v1,
        parse_constant=_reject_recovery_journal_constant_v1,
        parse_float=_strict_recovery_journal_float_v1,
    )

    if not isinstance(record, dict):
        raise UploadRecoveryUDUCError(
            "Persisted UDUC must be an object."
        )

    return record


def _stable_recovery_uduc_v1(record):

    stable = deepcopy(record)

    def remove_timestamp(container, key, required=False):

        if key not in container:

            if required:
                raise UploadRecoveryUDUCError(
                    "Required UDUC timestamp missing: " + key
                )

            return

        value = container.pop(key)

        if not isinstance(value, str) or not value:

            raise UploadRecoveryUDUCError(
                "Invalid UDUC timestamp: " + key
            )

        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            raise UploadRecoveryUDUCError(
                "UDUC timestamp must include timezone."
            )

    for key in (
        "created_at",
        "extraction_created_at",
        "normalized_at",
    ):
        remove_timestamp(stable, key, required=True)

    metadata = stable.get("metadata")

    if not isinstance(metadata, dict):
        raise UploadRecoveryUDUCError(
            "UDUC metadata is invalid."
        )

    remove_timestamp(
        metadata,
        "extraction_timestamp",
        required=True,
    )

    # Only recognized extraction/normalization timestamps
    # may differ. Other metadata remains comparable.

    containers = [
        metadata.get("normalization"),
        metadata.get("source_metadata"),
    ]

    source_meta = metadata.get("source_metadata")

    if isinstance(source_meta, dict):
        containers.append(source_meta.get("normalization"))

    for container in containers:

        if isinstance(container, dict):

            for key in (
                "extraction_created_at",
                "extraction_timestamp",
                "normalized_at",
                "normalization_timestamp",
            ):

                remove_timestamp(container, key)

    return stable


def reuse_or_create_recovery_uduc_v1(
    *,
    project_root,
    workspace_id,
    document_id,
    stored_name,
    normalized_content,
    source_metadata,
    expected_content_hash,
    allow_create=False,
):
    """Create or reuse a UDUC without replacing committed evidence.

    Caller must hold the existing workspace transaction lock,
    verify physical source integrity and authorize the recovery
    operation. This function does not advance recovery journals.
    """

    try:

        if type(allow_create) is not bool:
            raise UploadRecoveryUDUCError(
                "Invalid creation authorization."
            )

        _require_workspace_id(workspace_id)

        if uduc._safe_workspace_id(workspace_id) != workspace_id:

            raise UploadRecoveryUDUCError(
                "Noncanonical workspace identity."
            )

        if not isinstance(source_metadata, dict):
            raise UploadRecoveryUDUCError(
                "Invalid committed source metadata."
            )

        filename = source_metadata.get("filename")

        validate_preallocated_upload_identity(
            document_id=document_id,
            stored_name=stored_name,
            safe_filename=filename,
        )

        if (
            source_metadata.get("doc_id") != document_id
            or source_metadata.get("stored_name") != stored_name
        ):

            raise UploadRecoveryUDUCError(
                "Committed source identity mismatch."
            )

        root = _require_safe_recovery_journal_path_v1(
            Path(project_root),
            directory=True,
        )

        source_path = _require_safe_recovery_journal_path_v1(
            root / "backend/server/data/docs"
            / workspace_id / stored_name
        )

        if (
            Path(normalized_content.source_path).absolute()
            != source_path
        ):

            raise UploadRecoveryUDUCError(
                "Normalized source path mismatch."
            )

        if (
            normalized_content.normalization_status != "success"
            or normalized_content.extraction_status != "success"
            or canonical_upload_content_hash(
                normalized_content.text
            ) != expected_content_hash
        ):

            raise UploadRecoveryUDUCError(
                "Canonical normalized content verification failed."
            )

        expected = uduc.serialize_uduc(
            uduc.build_uduc_from_normalized_content(
                normalized_content=normalized_content,
                workspace_id=workspace_id,
                document_id=document_id,
                original_filename=filename,
                stored_filename=stored_name,
                source_metadata=source_metadata,
            )
        )

        expected = json.loads(
            json.dumps(expected, allow_nan=False)
        )

        expected_envelope = (
            build_transient_uucd_from_uduc_v1(expected)
        )

        expected_record = expected_envelope["uucd_record"]

        if (
            expected_record["source_id"] != document_id
            or expected_record["workspace_id"] != workspace_id
            or expected_record["content_hash"] != expected_content_hash
        ):

            raise UploadRecoveryUDUCError(
                "Canonical UUCD identity mismatch."
            )

        path = uduc.uduc_output_path(
            workspace_id,
            document_id,
        ).absolute()

        canonical_path = (
            root
            / "backend/server/data/uploaded_document_unified_content"
            / workspace_id
            / (document_id + ".json")
        )

        if path != canonical_path:
            raise UploadRecoveryUDUCError(
                "UDUC storage destination mismatch."
            )

        _require_safe_recovery_journal_path_v1(
            path,
            allow_missing=True,
        )

        if path.exists():

            persisted = _read_recovery_uduc_v1(path)

            if (
                _stable_recovery_uduc_v1(persisted)
                != _stable_recovery_uduc_v1(expected)
            ):

                raise UploadRecoveryUDUCError(
                    "Existing UDUC conflicts with verified source."
                )

            result_envelope = (
                build_transient_uucd_from_uduc_v1(persisted)
            )

            disposition = "REUSED_VERIFIED"

        else:

            if not allow_create:

                raise UploadRecoveryUDUCError(
                    "Required persisted UDUC is missing."
                )

            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            _require_safe_recovery_journal_path_v1(
                path.parent,
                directory=True,
            )

            fd, temporary_name = tempfile.mkstemp(
                prefix=".recovery_uduc_",
                suffix=".tmp",
                dir=path.parent,
            )

            temporary = Path(temporary_name)

            try:

                payload = json.dumps(
                    expected,
                    ensure_ascii=False,
                    indent=2,
                    allow_nan=False,
                ).encode("utf-8")

                with os.fdopen(fd, "wb") as handle:

                    handle.write(payload)
                    handle.flush()
                    os.fsync(handle.fileno())

                if _read_recovery_uduc_v1(temporary) != expected:

                    raise UploadRecoveryUDUCError(
                        "UDUC staging verification failed."
                    )

                _require_safe_recovery_journal_path_v1(
                    path,
                    allow_missing=True,
                )

                # Exclusive publication: never replace an existing UDUC.
                os.link(temporary, path)

                persisted = _read_recovery_uduc_v1(path)

                if persisted != expected:

                    raise UploadRecoveryUDUCError(
                        "Published UDUC verification failed."
                    )

                result_envelope = (
                    build_transient_uucd_from_uduc_v1(persisted)
                )

                disposition = "CREATED_VERIFIED"

            finally:

                temporary.unlink(missing_ok=True)

        verified = result_envelope["uucd_record"]

        if (
            verified["document_id"] != expected_record["document_id"]
            or verified["source_id"] != document_id
            or verified["workspace_id"] != workspace_id
            or verified["content_hash"] != expected_content_hash
        ):

            raise UploadRecoveryUDUCError(
                "Persisted canonical identity verification failed."
            )

        return {
            "ok": True,
            "workspace_id": workspace_id,
            "document_id": document_id,
            "canonical_uucd_document_id": verified["document_id"],
            "content_hash": expected_content_hash,
            "uduc_path": str(path),
            "uduc": persisted,
            "disposition": disposition,
        }

    except UploadRecoveryUDUCError:
        raise

    except Exception as exc:

        raise UploadRecoveryUDUCError(
            "Verified recovery UDUC operation failed."
        ) from exc

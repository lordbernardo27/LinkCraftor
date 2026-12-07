
"""State-aware upload recovery through source governance convergence."""

from pathlib import Path

from backend.server.pipelines.upload_document.upload_content_transaction_lock import (
    upload_content_transaction_lock,
)
from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
    read_upload_recovery_journal,
    advance_upload_recovery_journal,
    _require_safe_recovery_journal_path_v1,
    _strict_recovery_journal_pairs_v1,
    _reject_recovery_journal_constant_v1,
    _strict_recovery_journal_float_v1,
)
from backend.server.pipelines.upload_document.upload_recovery_journal_contract import (
    PREPARED,
    SOURCE_COMMITTED,
    UDUC_COMMITTED,
    CONVERGENCE_COMPLETED,
    COMPLETED,
)
from backend.server.pipelines.upload_document.upload_recovery_evidence_reader import (
    inspect_upload_recovery_evidence,
    MATCHED,
)
from backend.server.pipelines.upload_document.upload_recovery_content_integrity import (
    verify_upload_recovery_content,
)
from backend.server.pipelines.upload_document.upload_recovery_uduc import (
    reuse_or_create_recovery_uduc_v1,
)
from backend.server.pipelines.upload_document.content_identity_gate import (
    canonical_upload_content_hash,
)
from backend.server.stores.upload_document_extractor import (
    extract_upload_document_v1,
)
from backend.server.stores.upload_document_normalizer import (
    normalize_uploaded_document_v1,
)
from backend.server.universal_unified_content_document.uucd_engine_v1 import (
    build_transient_uucd_from_uduc_v1,
)
from backend.server.universal_article_body_store.body_store_writer_v1 import (
    write_verified_body_from_envelope_v1,
)
from backend.server.universal_unified_content_document.uucd_persistence_v1 import (
    persist_finalized_uucd_v1,
)
from backend.server.stores.persisted_uucd_source_governance_v1 import (
    govern_persisted_uucd_source_v1,
)
from backend.server.stores.source_lifecycle_control import (
    evaluate_source_semantic_readiness,
)

import json


class UploadRecoveryExecutionError(RuntimeError):
    """Recovery cannot safely continue."""


def recover_upload_governance_v1(
    *,
    project_root,
    workspace_id,
    content_hash,
    transaction_id,
    timeout_seconds=15.0,
):
    """Resume an existing transaction through governance convergence.

    Internal execution boundary only. Caller must establish
    authorization to recover the specified transaction.
    Never activates protected upload or executes downstream linking.
    """

    root = _require_safe_recovery_journal_path_v1(
        Path(project_root), directory=True
    )

    identity = {
        "project_root": root,
        "workspace_id": workspace_id,
        "content_hash": content_hash,
    }

    if not (root / "backend/server/main.py").is_file():
        raise UploadRecoveryExecutionError(
            "Invalid recovery project root."
        )

    with upload_content_transaction_lock(
        project_root=root,
        workspace_id=workspace_id,
        timeout_seconds=timeout_seconds,
    ):

        journal = read_upload_recovery_journal(**identity)

        if not isinstance(journal, dict):
            raise UploadRecoveryExecutionError(
                "Recovery journal unavailable."
            )

        if (
            journal.get("transaction_id") != transaction_id
            or journal.get("workspace_id") != workspace_id
            or journal.get("content_hash") != content_hash
        ):
            raise UploadRecoveryExecutionError(
                "Recovery transaction identity mismatch."
            )

        state = journal["state"]
        initial_state = state
        document_id = journal["document_id"]
        stored_name = journal["stored_name"]

        if state not in (
            PREPARED,
            SOURCE_COMMITTED,
            UDUC_COMMITTED,
            CONVERGENCE_COMPLETED,
            COMPLETED,
        ):
            raise UploadRecoveryExecutionError(
                "Unsupported recovery state."
            )

        observed = inspect_upload_recovery_evidence(
            project_root=root,
            journal=journal,
        )

        if observed.classification != MATCHED:
            raise UploadRecoveryExecutionError(
                "Source evidence requires reconciliation: "
                + str(observed.classification)
            )

        verified = verify_upload_recovery_content(
            project_root=root,
            journal=journal,
        )

        if (
            verified.content_matches is not True
            or verified.actual_content_hash != content_hash
            or verified.document_id != document_id
        ):
            raise UploadRecoveryExecutionError(
                "Physical source verification failed."
            )

        source_dir = (
            root / "backend/server/data/docs" / workspace_id
        )

        index_path = _require_safe_recovery_journal_path_v1(
            source_dir / "index.json"
        )

        rows = json.loads(
            index_path.read_text(encoding="utf-8"),
            object_pairs_hook=_strict_recovery_journal_pairs_v1,
            parse_constant=_reject_recovery_journal_constant_v1,
            parse_float=_strict_recovery_journal_float_v1,
        )

        if not isinstance(rows, list):
            raise UploadRecoveryExecutionError(
                "Invalid source registry."
            )

        matches = [
            row for row in rows
            if isinstance(row, dict)
            and row.get("doc_id") == document_id
            and row.get("stored_name") == stored_name
        ]

        if len(matches) != 1:
            raise UploadRecoveryExecutionError(
                "Committed source registry identity is ambiguous."
            )

        source = _require_safe_recovery_journal_path_v1(
            source_dir / stored_name
        )

        normalized = normalize_uploaded_document_v1(
            extract_upload_document_v1(source)
        )

        if (
            normalized.extraction_status != "success"
            or normalized.normalization_status != "success"
            or canonical_upload_content_hash(normalized.text)
            != content_hash
        ):
            raise UploadRecoveryExecutionError(
                "Recovery normalization verification failed."
            )

        def advance(expected, next_state):

            result = advance_upload_recovery_journal(
                **identity,
                transaction_id=transaction_id,
                expected_state=expected,
                next_state=next_state,
                document_id=document_id,
                stored_name=stored_name,
            )

            if result.get("state") != next_state:
                raise UploadRecoveryExecutionError(
                    "Recovery checkpoint advancement failed."
                )

            return next_state

        if state == PREPARED:
            state = advance(PREPARED, SOURCE_COMMITTED)

        uduc_result = reuse_or_create_recovery_uduc_v1(
            project_root=root,
            workspace_id=workspace_id,
            document_id=document_id,
            stored_name=stored_name,
            normalized_content=normalized,
            source_metadata=matches[0],
            expected_content_hash=content_hash,
            allow_create=(state == SOURCE_COMMITTED),
        )

        if uduc_result.get("ok") is not True:
            raise UploadRecoveryExecutionError(
                "Recovery UDUC verification failed."
            )

        if state == SOURCE_COMMITTED:
            state = advance(SOURCE_COMMITTED, UDUC_COMMITTED)

        envelope = build_transient_uucd_from_uduc_v1(
            uduc_result["uduc"]
        )

        if envelope.get("envelope_status") != "READY_FOR_BODY_STORE":
            raise UploadRecoveryExecutionError(
                "Canonical UUCD envelope verification failed."
            )

        canonical = envelope["uucd_record"]
        canonical_id = canonical["document_id"]

        if (
            canonical["workspace_id"] != workspace_id
            or canonical["source_id"] != document_id
            or canonical["content_hash"] != content_hash
        ):
            raise UploadRecoveryExecutionError(
                "Canonical convergence identity mismatch."
            )

        already_converged = state in (
            CONVERGENCE_COMPLETED, COMPLETED
        )

        # A committed convergence must never silently recreate
        # missing physical evidence.

        if already_converged:
            for ref in (
                canonical["body_ref"],
                canonical["content_ref"],
            ):
                relative = Path(ref)

                if relative.is_absolute() or ".." in relative.parts:
                    raise UploadRecoveryExecutionError(
                        "Invalid committed convergence reference."
                    )

                _require_safe_recovery_journal_path_v1(
                    root / relative
                )

        body_result = write_verified_body_from_envelope_v1(
            envelope,
            project_root=root,
            overwrite=False,
        )

        if body_result.get("write_status") != "STORED_AND_VERIFIED":
            raise UploadRecoveryExecutionError(
                "Recovery Body Store verification failed."
            )

        persisted = persist_finalized_uucd_v1(
            body_result["finalized_uucd_record"],
            project_root=root,
            overwrite=False,
        )

        if persisted.get("persistence_status") != "PERSISTED_AND_VERIFIED":
            raise UploadRecoveryExecutionError(
                "Recovery permanent UUCD verification failed."
            )

        if already_converged:
            if (
                body_result["write_certificate"]["existing_file_action"]
                != "EXISTING_IDENTICAL_REUSED"
                or persisted["persistence_action"]
                != "EXISTING_IDENTICAL_REUSED"
            ):
                raise UploadRecoveryExecutionError(
                    "Committed convergence was not reused."
                )

        record = persisted["persisted_uucd_record"]

        def readiness():
            return evaluate_source_semantic_readiness(
                workspace_id=workspace_id,
                source_type="uploaded_document",
                source_id=document_id,
                document_id=canonical_id,
                content_hash=content_hash,
            )

        if not already_converged:

            governed = govern_persisted_uucd_source_v1(
                record,
                authorized_by="system",
            )

            if (
                governed.get("status")
                != "SOURCE_GOVERNANCE_COMPLETE"
                or governed.get("document_id") != canonical_id
                or governed.get("content_hash") != content_hash
            ):
                raise UploadRecoveryExecutionError(
                    "Source governance continuation failed."
                )

        ready = readiness()

        if (
            ready.get("eligible") is not True
            or ready.get("version_role") != "CURRENT"
        ):
            raise UploadRecoveryExecutionError(
                "Exact source governance verification failed."
            )

        if state == UDUC_COMMITTED:
            state = advance(
                UDUC_COMMITTED,
                CONVERGENCE_COMPLETED,
            )

        final_journal = read_upload_recovery_journal(**identity)

        if (
            final_journal.get("state") != state
            or final_journal.get("transaction_id") != transaction_id
            or final_journal.get("document_id") != document_id
            or final_journal.get("stored_name") != stored_name
        ):
            raise UploadRecoveryExecutionError(
                "Final recovery journal verification failed."
            )

        return {
            "ok": True,
            "status": "RECOVERY_GOVERNANCE_VERIFIED",
            "workspace_id": workspace_id,
            "transaction_id": transaction_id,
            "source_document_id": document_id,
            "canonical_uucd_document_id": canonical_id,
            "content_hash": content_hash,
            "initial_state": initial_state,
            "final_state": state,
            "uduc_disposition": uduc_result["disposition"],
            "body_disposition": body_result[
                "write_certificate"
            ]["existing_file_action"],
            "uucd_disposition": persisted["persistence_action"],
            "governance_verified": True,
            "downstream_execution_performed": False,
            "full_upload_completion_advanced": False,
        }

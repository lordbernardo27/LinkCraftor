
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


def recover_upload_governance_v1(*, project_root, workspace_id, content_hash, transaction_id, timeout_seconds=15.0):
    """Resume an existing transaction through governance convergence.

    Internal execution boundary only. Caller must establish
    authorization to recover the specified transaction.
    Never activates protected upload or executes downstream linking.
    """
    root = _require_safe_recovery_journal_path_v1(Path(project_root), directory=True)
    identity = {'project_root': root, 'workspace_id': workspace_id, 'content_hash': content_hash}
    if not (root / 'backend/server/main.py').is_file():
        raise UploadRecoveryExecutionError('Invalid recovery project root.')
    with upload_content_transaction_lock(project_root=root, workspace_id=workspace_id, timeout_seconds=timeout_seconds):
        journal = read_upload_recovery_journal(**identity)
        if not isinstance(journal, dict):
            raise UploadRecoveryExecutionError('Recovery journal unavailable.')
        if journal.get('transaction_id') != transaction_id or journal.get('workspace_id') != workspace_id or journal.get('content_hash') != content_hash:
            raise UploadRecoveryExecutionError('Recovery transaction identity mismatch.')
        state = journal['state']
        initial_state = state
        document_id = journal['document_id']
        stored_name = journal['stored_name']
        if state not in (PREPARED, SOURCE_COMMITTED, UDUC_COMMITTED, CONVERGENCE_COMPLETED, COMPLETED):
            raise UploadRecoveryExecutionError('Unsupported recovery state.')
        observed = inspect_upload_recovery_evidence(project_root=root, journal=journal)
        if observed.classification != MATCHED:
            raise UploadRecoveryExecutionError('Source evidence requires reconciliation: ' + str(observed.classification))
        verified = verify_upload_recovery_content(project_root=root, journal=journal)
        if verified.content_matches is not True or verified.actual_content_hash != content_hash or verified.document_id != document_id:
            raise UploadRecoveryExecutionError('Physical source verification failed.')
        source_dir = root / 'backend/server/data/docs' / workspace_id
        index_path = _require_safe_recovery_journal_path_v1(source_dir / 'index.json')
        rows = json.loads(index_path.read_text(encoding='utf-8'), object_pairs_hook=_strict_recovery_journal_pairs_v1, parse_constant=_reject_recovery_journal_constant_v1, parse_float=_strict_recovery_journal_float_v1)
        if not isinstance(rows, list):
            raise UploadRecoveryExecutionError('Invalid source registry.')
        matches = [row for row in rows if isinstance(row, dict) and row.get('doc_id') == document_id and (row.get('stored_name') == stored_name)]
        if len(matches) != 1:
            raise UploadRecoveryExecutionError('Committed source registry identity is ambiguous.')
        source = _require_safe_recovery_journal_path_v1(source_dir / stored_name)
        normalized = normalize_uploaded_document_v1(extract_upload_document_v1(source))
        if normalized.extraction_status != 'success' or normalized.normalization_status != 'success' or canonical_upload_content_hash(normalized.text) != content_hash:
            raise UploadRecoveryExecutionError('Recovery normalization verification failed.')

        def advance(expected, next_state):
            result = advance_upload_recovery_journal(**identity, transaction_id=transaction_id, expected_state=expected, next_state=next_state, document_id=document_id, stored_name=stored_name)
            if result.get('state') != next_state:
                raise UploadRecoveryExecutionError('Recovery checkpoint advancement failed.')
            return next_state
        if state == PREPARED:
            state = advance(PREPARED, SOURCE_COMMITTED)
        uduc_result = reuse_or_create_recovery_uduc_v1(project_root=root, workspace_id=workspace_id, document_id=document_id, stored_name=stored_name, normalized_content=normalized, source_metadata=matches[0], expected_content_hash=content_hash, allow_create=state == SOURCE_COMMITTED)
        if uduc_result.get('ok') is not True:
            raise UploadRecoveryExecutionError('Recovery UDUC verification failed.')
        if state == SOURCE_COMMITTED:
            state = advance(SOURCE_COMMITTED, UDUC_COMMITTED)
        envelope = build_transient_uucd_from_uduc_v1(uduc_result['uduc'])
        if envelope.get('envelope_status') != 'READY_FOR_BODY_STORE':
            raise UploadRecoveryExecutionError('Canonical UUCD envelope verification failed.')
        from backend.server.stores import source_lifecycle_control as lifecycle
        from backend.server.universal_unified_content_document.uucd_persistence_v1 import persist_version_aware_envelope_v1, _require_workspace_id
        from backend.server.universal_unified_content_document.uucd_engine_v1 import validate_universal_handoff_envelope_v1
        validate_universal_handoff_envelope_v1(envelope)
        verified_workspace = _require_workspace_id(workspace_id)
        registry_path = root / 'backend/server/data/source_lifecycle_controls' / verified_workspace / ('source_lifecycle_control_' + verified_workspace + '.json')
        if lifecycle.lifecycle_control_path(verified_workspace).absolute() != registry_path:
            raise UploadRecoveryExecutionError('Recovery lifecycle registry root conflict.')
        with lifecycle.lifecycle_transaction_lock(verified_workspace):
            registry = lifecycle.load_lifecycle_control(verified_workspace)
            if registry.get('workspace_id') != workspace_id:
                raise UploadRecoveryExecutionError('Recovery lifecycle workspace mismatch.')
            sources = registry.get('sources')
            if not isinstance(sources, dict):
                raise UploadRecoveryExecutionError('Invalid recovery lifecycle registry.')
            source_key = lifecycle._source_key('uploaded_document', document_id)
            if source_key in sources:
                existing = sources[source_key]
                if not isinstance(existing, dict):
                    raise UploadRecoveryExecutionError('Invalid recovery source record.')
                if existing.get('status') != 'active' or existing.get('physical_delete_pending_explicit_purge') is True:
                    raise UploadRecoveryExecutionError('Inactive recovery source rejected.')
                for permission in ('workspace_authorized', 'semantic_processing_authorized', 'active_semantic_processing'):
                    if permission in existing and existing[permission] is not True:
                        raise UploadRecoveryExecutionError('Recovery permission denied: ' + permission)
                for permission in ('authorization_status', 'semantic_authorization_status'):
                    if permission in existing and existing[permission] != 'AUTHORIZED':
                        raise UploadRecoveryExecutionError('Recovery authorization denied: ' + permission)
                known_hash = any((isinstance(version, dict) and version.get('content_hash') == content_hash for version in existing.get('versions', [])))
                if not known_hash and 'sync_allowed' in existing and (existing['sync_allowed'] is not True):
                    raise UploadRecoveryExecutionError('Recovery synchronization denied.')
            canonical = envelope['uucd_record']
            canonical_id = canonical['document_id']
            if canonical['workspace_id'] != workspace_id or canonical['source_id'] != document_id or canonical['content_hash'] != content_hash:
                raise UploadRecoveryExecutionError('Canonical convergence identity mismatch.')
            already_converged = state in (CONVERGENCE_COMPLETED, COMPLETED)
            shared = persist_version_aware_envelope_v1(envelope, project_root=root, require_existing=already_converged)
            if shared.get('status') != 'VERSION_AWARE_PERSISTENCE_COMPLETE':
                raise UploadRecoveryExecutionError('Recovery version-aware persistence failed.')
            body_result = shared['body_store_result']
            persisted = shared['persistence_result']
            record = shared['persisted_uucd_record']
            canonical_id = record['document_id']
            if record['workspace_id'] != workspace_id or record['source_id'] != document_id or record['source_type'] != 'uploaded_document' or (record['content_hash'] != content_hash):
                raise UploadRecoveryExecutionError('Recovered canonical identity mismatch.')
            if already_converged:
                if shared.get('disposition') != 'REUSED_VERIFIED' or body_result['write_certificate']['existing_file_action'] != 'EXISTING_IDENTICAL_REUSED' or persisted.get('persistence_action') != 'EXISTING_IDENTICAL_REUSED':
                    raise UploadRecoveryExecutionError('Committed convergence was not reused.')

            def readiness():
                return evaluate_source_semantic_readiness(workspace_id=workspace_id, source_type='uploaded_document', source_id=document_id, document_id=canonical_id, content_hash=content_hash)
            if not already_converged:
                governed = govern_persisted_uucd_source_v1(record, authorized_by='system')
                if governed.get('status') != 'SOURCE_GOVERNANCE_COMPLETE' or governed.get('document_id') != canonical_id or governed.get('content_hash') != content_hash:
                    raise UploadRecoveryExecutionError('Source governance continuation failed.')
            ready = readiness()
            if ready.get('eligible') is not True or ready.get('version_role') != 'CURRENT':
                raise UploadRecoveryExecutionError('Exact source governance verification failed.')
            # LC_AUTOMATIC_CORPUS_COMPLETION_V1
            from backend.server.universal_unified_content_document.uucd_persistence_v1 import complete_verified_uucd_corpus_v1
            corpus_completion = complete_verified_uucd_corpus_v1(
                workspace_id=workspace_id,
                project_root=root,
            )
            if corpus_completion.get('status') != 'VERIFIED_UUCD_CORPUS_COMPLETION_COMPLETE':
                raise RuntimeError('Canonical corpus completion failed.')
            if state == UDUC_COMMITTED:
                state = advance(UDUC_COMMITTED, CONVERGENCE_COMPLETED)
            final_journal = read_upload_recovery_journal(**identity)
            if final_journal.get('state') != state or final_journal.get('transaction_id') != transaction_id or final_journal.get('document_id') != document_id or (final_journal.get('stored_name') != stored_name):
                raise UploadRecoveryExecutionError('Final recovery journal verification failed.')
            return {'ok': True, 'status': 'RECOVERY_GOVERNANCE_VERIFIED', 'workspace_id': workspace_id, 'transaction_id': transaction_id, 'source_document_id': document_id, 'canonical_uucd_document_id': canonical_id, 'content_hash': content_hash, 'initial_state': initial_state, 'final_state': state, 'uduc_disposition': uduc_result['disposition'], 'body_disposition': body_result['write_certificate']['existing_file_action'], 'uucd_disposition': persisted['persistence_action'], 'governance_verified': True, 'downstream_execution_performed': False, 'full_upload_completion_advanced': False}

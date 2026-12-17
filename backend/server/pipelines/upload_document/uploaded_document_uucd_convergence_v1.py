"""
Canonical Uploaded Document UUCD Convergence Coordinator v1.

Responsibility
--------------
Compose already-certified canonical stages after the Uploaded Document
pipeline has produced a READY_FOR_BODY_STORE UUCD handoff envelope.

Boundary:

READY_FOR_BODY_STORE
    -> Universal Article Body Store
    -> STORED_AND_VERIFIED
    -> READY_FOR_UUCD_PERSISTENCE
    -> Canonical UUCD Persistence
    -> PERSISTED_AND_VERIFIED
    -> Source Governance

This coordinator does NOT:
- execute Universal Runtime Infrastructure;
- create queue jobs;
- execute Semantic Intelligence;
- execute scorer.py;
- execute linking;
- execute highlighting.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from backend.server.stores.persisted_uucd_source_governance_v1 import (
    govern_persisted_uucd_source_v1,
)
from backend.server.universal_article_body_store.body_store_writer_v1 import (
    write_verified_body_from_envelope_v1,
)
from backend.server.universal_unified_content_document.uucd_persistence_v1 import (
    persist_finalized_uucd_v1,
)


UPLOADED_DOCUMENT_UUCD_CONVERGENCE_VERSION = (
    "uploaded_document_uucd_convergence_v1"
)

DEFAULT_PROJECT_ROOT = (
    Path(__file__)
    .resolve()
    .parents[4]
)


class UploadedDocumentUUCDConvergenceError(
    RuntimeError
):
    """Raised when canonical uploaded-document convergence fails."""


def converge_uploaded_document_uucd_v1(envelope: Mapping[str, Any], *, project_root: str | Path=DEFAULT_PROJECT_ROOT, overwrite: bool=False, authorized_by: str='system') -> dict[str, Any]:
    """
    Complete canonical convergence for one READY_FOR_BODY_STORE envelope.

    The input envelope remains owned by the UUCD creation stage.
    This function delegates all storage, persistence, and governance
    responsibilities to their canonical modules.
    """
    if not isinstance(envelope, Mapping):
        raise UploadedDocumentUUCDConvergenceError('UUCD envelope must be a mapping.')
    if envelope.get('envelope_status') != 'READY_FOR_BODY_STORE':
        raise UploadedDocumentUUCDConvergenceError('UUCD envelope must be READY_FOR_BODY_STORE.')
    root = Path(project_root).resolve()
    from backend.server.universal_unified_content_document.uucd_engine_v1 import validate_universal_handoff_envelope_v1
    from backend.server.universal_unified_content_document.uucd_persistence_v1 import persist_version_aware_envelope_v1
    from backend.server.stores import source_lifecycle_control as lifecycle
    if overwrite is not False:
        raise UploadedDocumentUUCDConvergenceError('Destructive overwrite is prohibited in version-aware convergence.')
    validate_universal_handoff_envelope_v1(envelope)
    workspace_id = envelope['uucd_record']['workspace_id']
    expected_registry_path = root / 'backend/server/data/source_lifecycle_controls' / workspace_id / ('source_lifecycle_control_' + workspace_id + '.json')
    if lifecycle.lifecycle_control_path(workspace_id).absolute() != expected_registry_path:
        raise UploadedDocumentUUCDConvergenceError('Canonical lifecycle registry root conflict.')
    with lifecycle.lifecycle_transaction_lock(workspace_id):
        registry = lifecycle.load_lifecycle_control(workspace_id)
        if registry.get('workspace_id') != workspace_id:
            raise UploadedDocumentUUCDConvergenceError('Lifecycle registry workspace mismatch.')
        incoming = envelope['uucd_record']
        source_key = lifecycle._source_key(incoming['source_type'], incoming['source_id'])
        sources = registry.get('sources')
        if not isinstance(sources, Mapping):
            raise UploadedDocumentUUCDConvergenceError('Invalid lifecycle source registry.')
        existing_source = sources.get(source_key)
        if source_key in sources:
            if not isinstance(existing_source, Mapping):
                raise UploadedDocumentUUCDConvergenceError('Invalid existing source lifecycle record.')
            if existing_source.get('status') != 'active' or existing_source.get('physical_delete_pending_explicit_purge') is True:
                raise UploadedDocumentUUCDConvergenceError('Inactive source cannot enter persistence.')
            established = bool(existing_source.get('versions') or existing_source.get('latest_snapshot_id') or existing_source.get('latest_asset_version_id') or (existing_source.get('version_status') == 'VERSION_REGISTRY_ALIGNED'))
            if established:
                for permission in ('workspace_authorized', 'semantic_processing_authorized', 'active_semantic_processing'):
                    if existing_source.get(permission) is not True:
                        raise UploadedDocumentUUCDConvergenceError('Established source permission denied: ' + permission)
                for permission in ('authorization_status', 'semantic_authorization_status'):
                    if existing_source.get(permission) != 'AUTHORIZED':
                        raise UploadedDocumentUUCDConvergenceError('Established source authorization denied: ' + permission)
            for permission in ('workspace_authorized', 'semantic_processing_authorized', 'active_semantic_processing'):
                if permission in existing_source and existing_source[permission] is not True:
                    raise UploadedDocumentUUCDConvergenceError('Explicit source permission denied: ' + permission)
            for permission in ('authorization_status', 'semantic_authorization_status'):
                if permission in existing_source and existing_source[permission] != 'AUTHORIZED':
                    raise UploadedDocumentUUCDConvergenceError('Explicit source authorization denied: ' + permission)
            known_hash = any((isinstance(version, Mapping) and version.get('content_hash') == incoming['content_hash'] for version in existing_source.get('versions', [])))
            if not known_hash and (established or 'sync_allowed' in existing_source) and (existing_source.get('sync_allowed') is not True):
                raise UploadedDocumentUUCDConvergenceError('Source synchronization denied.')
        shared_result = persist_version_aware_envelope_v1(envelope, project_root=root)
        if not isinstance(shared_result, Mapping) or shared_result.get('status') != 'VERSION_AWARE_PERSISTENCE_COMPLETE':
            raise UploadedDocumentUUCDConvergenceError('Version-aware persistence did not complete.')
        body_store_result = shared_result['body_store_result']
        if not isinstance(body_store_result, Mapping):
            raise UploadedDocumentUUCDConvergenceError('Body Store writer returned a non-mapping result.')
        if body_store_result.get('write_status') != 'STORED_AND_VERIFIED':
            raise UploadedDocumentUUCDConvergenceError('Body Store write did not reach STORED_AND_VERIFIED.')
        finalized_uucd_record = body_store_result.get('finalized_uucd_record')
        if not isinstance(finalized_uucd_record, Mapping):
            raise UploadedDocumentUUCDConvergenceError('Body Store result does not contain finalized_uucd_record.')
        if finalized_uucd_record.get('body_status') != 'STORED_AND_VERIFIED':
            raise UploadedDocumentUUCDConvergenceError('Finalized UUCD body_status is not STORED_AND_VERIFIED.')
        finalized_metadata = finalized_uucd_record.get('metadata')
        if not isinstance(finalized_metadata, Mapping) or finalized_metadata.get('persistence_status') != 'READY_FOR_UUCD_PERSISTENCE':
            raise UploadedDocumentUUCDConvergenceError('Finalized UUCD is not READY_FOR_UUCD_PERSISTENCE.')
        finalized_handoff = finalized_uucd_record.get('handoff')
        if not isinstance(finalized_handoff, Mapping) or finalized_handoff.get('eligible_for_uucd_persistence') is not True or finalized_handoff.get('body_store_verified') is not True:
            raise UploadedDocumentUUCDConvergenceError('Finalized UUCD persistence handoff is invalid.')
        persistence_result = shared_result['persistence_result']
        if not isinstance(persistence_result, Mapping):
            raise UploadedDocumentUUCDConvergenceError('UUCD persistence returned a non-mapping result.')
        if persistence_result.get('persistence_status') != 'PERSISTED_AND_VERIFIED':
            raise UploadedDocumentUUCDConvergenceError('UUCD persistence did not reach PERSISTED_AND_VERIFIED.')
        persisted_uucd_record = persistence_result.get('persisted_uucd_record')
        if not isinstance(persisted_uucd_record, Mapping):
            raise UploadedDocumentUUCDConvergenceError('Persistence result does not contain persisted_uucd_record.')
        persistence = persisted_uucd_record.get('persistence')
        if not isinstance(persistence, Mapping) or persistence.get('persistence_status') != 'PERSISTED_AND_VERIFIED':
            raise UploadedDocumentUUCDConvergenceError('Persisted UUCD record is not PERSISTED_AND_VERIFIED.')
        if persisted_uucd_record.get('body_status') != 'STORED_AND_VERIFIED':
            raise UploadedDocumentUUCDConvergenceError('Persisted UUCD body_status is not STORED_AND_VERIFIED.')
        if 'content_body' in persisted_uucd_record:
            raise UploadedDocumentUUCDConvergenceError('Permanent UUCD must not contain content_body.')
        governance_result = govern_persisted_uucd_source_v1(persisted_uucd_record, authorized_by=authorized_by)
        if not isinstance(governance_result, Mapping):
            raise UploadedDocumentUUCDConvergenceError('Source governance returned a non-mapping result.')
        if governance_result.get('status') != 'SOURCE_GOVERNANCE_COMPLETE':
            raise UploadedDocumentUUCDConvergenceError('Source governance did not complete successfully.')
        # LC_AUTOMATIC_CORPUS_COMPLETION_V1
        from backend.server.universal_unified_content_document.uucd_persistence_v1 import complete_verified_uucd_corpus_v1
        corpus_completion = complete_verified_uucd_corpus_v1(
            workspace_id=workspace_id,
            project_root=root,
        )
        if corpus_completion.get('status') != 'VERIFIED_UUCD_CORPUS_COMPLETION_COMPLETE':
            raise RuntimeError('Canonical corpus completion failed.')
        return {'schema_version': 'uploaded_document_uucd_convergence_result_v1', 'convergence_version': UPLOADED_DOCUMENT_UUCD_CONVERGENCE_VERSION, 'status': 'UPLOADED_DOCUMENT_UUCD_CONVERGENCE_COMPLETE', 'workspace_id': persisted_uucd_record.get('workspace_id'), 'source_type': persisted_uucd_record.get('source_type'), 'source_id': persisted_uucd_record.get('source_id'), 'document_id': persisted_uucd_record.get('document_id'), 'content_hash': persisted_uucd_record.get('content_hash'), 'body_ref': persisted_uucd_record.get('body_ref'), 'content_ref': persisted_uucd_record.get('content_ref'), 'body_store_result': dict(body_store_result), 'persistence_result': dict(persistence_result), 'governance_result': dict(governance_result), 'runtime_executed': False, 'queue_job_created': False, 'semantic_processing_performed': False, 'next_stage': 'semantic_readiness_gate'}


__all__ = [
    "UPLOADED_DOCUMENT_UUCD_CONVERGENCE_VERSION",
    "DEFAULT_PROJECT_ROOT",
    "UploadedDocumentUUCDConvergenceError",
    "converge_uploaded_document_uucd_v1",
]

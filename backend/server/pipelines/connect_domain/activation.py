from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

from backend.server.coordination.universal_workflows.contract import (
    UniversalWorkflow,
    UniversalWorkflowStatus,
)
from backend.server.coordination.workflow_persistence.repository import (
    WorkflowPersistenceNotFoundError,
)
from backend.server.pipelines.connect_domain.coordinator import (
    CONNECTED_DOMAIN_STAGE_IDS,
    build_connected_domain_coordinator_contract,
    connect_connected_domain_to_universal_coordination,
    coordinate_connect_domain_pipeline,
)
from backend.server.pipelines.connect_domain.manifest import (
    build_connected_domain_pipeline_manifest,
)
from backend.server.pipelines.connect_domain.runtime_hydration import (
    CONNECTED_DOMAIN_HYDRATOR_REF,
)
from backend.server.runtime.runtime_payload_hydration import (
    RUNTIME_PAYLOAD_HYDRATOR_KEY,
)


CONNECTED_DOMAIN_ACTIVATION_VERSION = "connected_domain_activation_v1.0.0"


class ConnectedDomainActivationError(RuntimeError):
    pass



class ConnectedDomainPartialActivationError(
    ConnectedDomainActivationError
):
    """Activation stopped after a workflow record existed."""

    def __init__(
        self,
        *,
        phase: str,
        submission_confirmed: bool | None,
    ) -> None:
        self.phase = phase
        self.workflow_record_exists = True
        self.submission_confirmed = submission_confirmed
        super().__init__(
            "Connected Domain activation stopped during " + phase
            + "; verify persisted state before retrying."
        )


class ConnectedDomainActivationConflictError(ConnectedDomainActivationError):
    """Pre-submission workspace identity conflict."""
    pass


def _plain(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Mapping):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_plain(item) for item in value]
    for name in ("to_dict", "to_canonical_dict"):
        method = getattr(value, name, None)
        if callable(method):
            return _plain(method())
    if hasattr(value, "__dict__"):
        return _plain(vars(value))
    return str(value)


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def activate_connected_domain_pipeline(
    *,
    runtime_gateway: Any,
    workspace_id: str | None = None,
    workspace_name: str | None = None,
    domain: str | None = None,
    site_url: str | None = None,
    url: str | None = None,
    payload_by_stage: Mapping[str, Any] | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    repository = getattr(runtime_gateway, "workflow_repository", None)
    if repository is None:
        raise ConnectedDomainActivationError(
            "Runtime Coordination Gateway has no workflow repository."
        )
    supplied = dict(payload_by_stage or {})
    hydrated_payloads: dict[str, dict[str, Any]] = {}
    for stage_id in CONNECTED_DOMAIN_STAGE_IDS:
        stage_payload = supplied.get(stage_id, {})
        if not isinstance(stage_payload, Mapping):
            raise ConnectedDomainActivationError(
                f"Payload for {stage_id} must be a mapping."
            )
        hydrated_payloads[stage_id] = {
            **dict(stage_payload),
            RUNTIME_PAYLOAD_HYDRATOR_KEY: CONNECTED_DOMAIN_HYDRATOR_REF,
        }

    # F20.2: Validate the request before writing an identity claim.
    _f20_preflight = coordinate_connect_domain_pipeline(
        workspace_id=workspace_id,
        workspace_name=workspace_name,
        domain=domain,
        site_url=site_url,
        url=url,
        payload_by_stage=hydrated_payloads,
        metadata={
            **dict(metadata or {}),
            "activation_authority": "activate_connected_domain_pipeline",
            "hydration_authority": CONNECTED_DOMAIN_HYDRATOR_REF,
        },
    )
    from pathlib import Path as _F20Path
    from backend.server.pipelines.connect_domain.workspace_identity_allocator import (
        select_workspace_id as _f20_select_workspace_id,
        WorkspaceIdentityConflict as _F20IdentityConflict,
    )
    from backend.server.pipelines.connect_domain.workspace_identity_reservation import (
        reserve_workspace_identity as _f20_reserve_workspace_identity,
    )

    _f20_data_root = _F20Path("backend/server/data").resolve()

    # PHASE11_CONNECT_DOMAIN_ACTIVATION_TRANSACTION_V1
    from backend.server.pipelines.connect_domain.workspace_identity_lock import (
        workspace_identity_lock as _activation_transaction_lock,
    )
    with _activation_transaction_lock(
        _f20_data_root / 'coordination' / 'connect_domain_activation',
        timeout=60.0,
    ):

        try:
            _f20_selected_id = _f20_select_workspace_id(
                _f20_preflight.domain,
                _f20_data_root,
            )

            if (
                workspace_id is not None
                and workspace_id != _f20_selected_id
            ):
                raise _F20IdentityConflict(
                    "Supplied workspace ID conflicts with canonical ownership"
                )
        except _F20IdentityConflict as exc:
            raise ConnectedDomainActivationConflictError(
                "Workspace identity selection conflict."
            ) from exc

        # Revalidate all stage payloads against the selected identity.
        intent = coordinate_connect_domain_pipeline(
            workspace_id=_f20_selected_id,
            workspace_name=workspace_name,
            domain=domain,
            site_url=site_url,
            url=url,
            payload_by_stage=hydrated_payloads,
            metadata={
                **dict(metadata or {}),
                "activation_authority": "activate_connected_domain_pipeline",
                "hydration_authority": CONNECTED_DOMAIN_HYDRATOR_REF,
            },
        )
        # Reserve only after authoritative coordination validation.
        # Recheck under the cross-process lock to reject allocation races.
        try:
            _f20_reserved_id = _f20_reserve_workspace_identity(
                intent.domain,
                _f20_data_root,
                expected_workspace_id=_f20_selected_id,
            )
        except _F20IdentityConflict as exc:
            raise ConnectedDomainActivationConflictError(
                "Workspace identity reservation conflict."
            ) from exc

        if _f20_reserved_id != intent.workspace_id:
            raise ConnectedDomainActivationConflictError(
                "Reserved identity differs from coordination intent."
            )

        # A3.2: Validate the canonical workspace profile identity
        # before creating or submitting runtime work.
        from pathlib import Path as _WorkspacePath
        import json as _workspace_json

        _workspace_root = _WorkspacePath(
            "backend/server/data/workspaces"
        ).resolve()

        _workspace_id = str(intent.workspace_id)

        _workspace_dir = (
            _workspace_root / _workspace_id
        ).resolve()

        if (
            not _workspace_id
            or _workspace_dir.parent != _workspace_root
        ):
            raise ConnectedDomainActivationError(
                "Invalid canonical workspace directory identity."
            )

        _profile_path = (
            _workspace_dir / "workspace_profile.json"
        )

        _existing_profile = None

        if _profile_path.exists():
            try:
                _existing_profile = _workspace_json.loads(
                    _profile_path.read_text(
                        encoding="utf-8-sig"
                    )
                )
            except (OSError, ValueError) as exc:
                raise ConnectedDomainActivationError(
                    "Existing workspace profile cannot be read."
                ) from exc

            if not isinstance(_existing_profile, dict):
                raise ConnectedDomainActivationError(
                    "Existing workspace profile is invalid."
                )

            if (
                _existing_profile.get("workspace_id")
                != intent.workspace_id
                or str(
                    _existing_profile.get("domain") or ""
                ).lower() != str(intent.domain).lower()
                or _existing_profile.get("workspace_mode")
                not in ("domain", "connect_domain")
            ):
                raise ConnectedDomainActivationConflictError(
                    "Existing workspace identity conflicts with "
                    "Connected Domain activation."
                )

        manifest = build_connected_domain_pipeline_manifest(
            workflow_id=intent.workflow_id,
        )
        coordinator_contract = build_connected_domain_coordinator_contract()
        now = _timestamp()
        workflow = UniversalWorkflow(
            workflow_id=intent.workflow_id,
            workflow_type=coordinator_contract.workflow_type,
            workflow_version=coordinator_contract.workflow_version,
            workspace_id=intent.workspace_id,
            coordinator_id=coordinator_contract.coordinator_id,
            coordinator_version=coordinator_contract.coordinator_version,
            correlation_id=intent.correlation_id,
            parent_workflow_id=None,
            root_workflow_id=intent.workflow_id,
            status=UniversalWorkflowStatus.CREATED,
            input_reference=None,
            context=dict(intent.context),
            metadata={
                **dict(intent.metadata),
                "activation_version": CONNECTED_DOMAIN_ACTIVATION_VERSION,
                "manifest_identity_fingerprint": manifest.identity_fingerprint(),
                "manifest_content_fingerprint": manifest.content_fingerprint(),
            },
            current_stage=CONNECTED_DOMAIN_STAGE_IDS[0],
            pending_stages=CONNECTED_DOMAIN_STAGE_IDS,
            idempotency_key="connected_domain:" + intent.workflow_id,
            created_at=now,
            updated_at=now,
        )
        try:
            existing = repository.load_workflow_record(intent.workflow_id)
        except WorkflowPersistenceNotFoundError:
            persistence = repository.save_workflow(workflow)
            persisted_workflow = workflow
            workflow_created = True
        else:
            persisted_workflow = existing.workflow
            if (
                persisted_workflow.workspace_id != intent.workspace_id
                or persisted_workflow.correlation_id != intent.correlation_id
                or persisted_workflow.workflow_type != coordinator_contract.workflow_type
            ):
                raise ConnectedDomainActivationConflictError(
                    "Existing workflow identity conflicts with Connect Domain request."
                )
            persistence = existing.evidence
            workflow_created = False

        try:
            connection = connect_connected_domain_to_universal_coordination(
                runtime_gateway=runtime_gateway,
                execution_plan=manifest.execution_plan,
                stage_references=manifest.stage_references,
                workspace_id=intent.workspace_id,
                workspace_name=intent.workspace_name,
                domain=intent.domain,
                site_url=intent.site_url,
                workflow_id=intent.workflow_id,
                correlation_id=intent.correlation_id,
                payload_by_stage=hydrated_payloads,
                metadata=dict(intent.metadata),
                execution_semantics="dependency_ordered",
            )
            submission = connection.runtime_submission
        except Exception as exc:
            raise ConnectedDomainPartialActivationError(
                phase="runtime_submission",
                submission_confirmed=None,
            ) from exc

        # Persist the workspace identity only after the canonical
        # runtime submission has returned successfully.
        # Never overwrite an existing customer workspace profile.
        try:
            if _existing_profile is None:
                if _profile_path.exists():
                    raise ConnectedDomainActivationError(
                        "Workspace profile appeared during activation; "
                        "refusing to overwrite it."
                    )

                from backend.server.pipelines.connect_domain.coordinator import (
                    _persist_workspace_profile,
                )

                _persist_workspace_profile(
                    workspace_id=intent.workspace_id,
                    workspace_name=intent.workspace_name,
                    workspace_mode="domain",
                    domain=intent.domain,
                    site_url=intent.site_url,
                )
        except Exception as exc:
            raise ConnectedDomainPartialActivationError(
                phase="workspace_profile_persistence",
                submission_confirmed=True,
            ) from exc

        # Successful submission means processing, not completed.
        job_ids = tuple(getattr(submission, "job_ids", ()) or ())

        try:
            four_pipeline_activation = (
                _coordinate_four_pipeline_activation_v1(
                    intent=intent,
                    canonical_submission=submission,
                )
            )
        except Exception:
            # The canonical submission and workspace profile
            # already exist. Do not resubmit or report that
            # the connection operation never occurred.
            four_pipeline_activation = {
                "contract_version": "four_pipeline_activation_v1",
                "workspace_id": intent.workspace_id,
                "domain": intent.domain,
                "workflow_id": intent.workflow_id,
                "pipeline_count": 4,
                "confirmed_pipeline_count": None,
                "activation_status": "activation_unconfirmed",
                "all_pipelines_activated": False,
                "automatic_processing_complete": False,
                "input_dependent_pipelines_ready": False,
                "pipelines": {},
                "error_code":
                    "FOUR_PIPELINE_ACTIVATION_REQUIRES_RECONCILIATION",
            }

        return {
            "four_pipeline_activation": four_pipeline_activation,
            "ok": True,
            "connected": False,
            "connection_status": "processing",
            "execution_mode": "asynchronous",
            "workspace_id": intent.workspace_id,
            "workspace_name": intent.workspace_name,
            "workspace_mode": "connect_domain",
            "domain": intent.domain,
            "site_url": intent.site_url,
            "workflow_id": intent.workflow_id,
            "correlation_id": intent.correlation_id,
            "workflow_created": workflow_created,
            "workflow_status": persisted_workflow.status.value,
            "job_ids": list(job_ids),
            "stage_ids": list(CONNECTED_DOMAIN_STAGE_IDS),
            "pipeline": {
                "pipeline_id": "connect_domain",
                "manifest_finalized": True,
                "runtime_submission_connected": True,
                "hydration_connected": True,
            },
            "persistence": _plain(persistence),
            "runtime_submission": _plain(submission),
        }

def _coordinate_four_pipeline_activation_v1(
    *,
    intent,
    canonical_submission,
    linking_target_activation=None,
    website_knowledge_activation=None,
    uploaded_document_readiness=None,
    smart_phrase_readiness=None,
):
    """Connect canonical Connect Domain identity to activation.

    The existing Connected Domain workflow remains the
    authoritative Linking Target submission pathway.

    Pipeline-specific authorities are connected separately.
    No additional workflow is submitted by this bridge.
    """

    from backend.server.pipelines.connect_domain.four_pipeline_activation_coordinator import (
        FourPipelineActivationContext,
        activate_four_pipelines_v1,
    )

    if canonical_submission is None:
        raise ValueError(
            "CANONICAL_SUBMISSION_EVIDENCE_REQUIRED"
        )

    context = FourPipelineActivationContext(
        workspace_id=intent.workspace_id,
        workspace_name=intent.workspace_name,
        domain=intent.domain,
        site_url=intent.site_url,
        workflow_id=intent.workflow_id,
    )

    if linking_target_activation is None:

        def linking_target_activation(
            *,
            context,
            activation_reference,
        ):
            return _linking_target_activation_from_submission_v1(
                context=context,
                activation_reference=activation_reference,
                intent=intent,
                canonical_submission=canonical_submission,
            )

    using_default_website_knowledge_authority = (
        website_knowledge_activation is None
    )

    if using_default_website_knowledge_authority:

        def website_knowledge_activation(
            *,
            context,
            activation_reference,
        ):
            return _website_knowledge_activation_from_submission_v1(
                context=context,
                activation_reference=activation_reference,
                intent=intent,
                canonical_submission=canonical_submission,
            )

    if uploaded_document_readiness is None:
        uploaded_document_readiness = (
            _uploaded_document_readiness_v1
        )

    if smart_phrase_readiness is None:
        smart_phrase_readiness = (
            _smart_phrase_readiness_v1
        )

    result = activate_four_pipelines_v1(
        context=context,
        linking_target_activation=linking_target_activation,
        website_knowledge_activation=website_knowledge_activation,
        uploaded_document_readiness=uploaded_document_readiness,
        smart_phrase_readiness=smart_phrase_readiness,
    )

    if (
        result.get("workspace_id") != intent.workspace_id
        or result.get("domain") != intent.domain
        or result.get("workflow_id") != intent.workflow_id
        or result.get("pipeline_count") != 4
    ):
        raise RuntimeError(
            "FOUR_PIPELINE_ACTIVATION_IDENTITY_MISMATCH"
        )

    if using_default_website_knowledge_authority:

        try:
            result["website_knowledge_dependency"] = (
                _website_knowledge_dependency_from_submission_v1(
                    context=context,
                    intent=intent,
                    canonical_submission=canonical_submission,
                )
            )
        except Exception:
            result["website_knowledge_dependency"] = {
                "workspace_id": context.workspace_id,
                "domain": context.domain,
                "workflow_id": context.workflow_id,
                "dependency_reference_validated": False,
                "dependency_completion_verified": False,
                "inventory_availability_verified": False,
                "execution_status":
                    "DEPENDENCY_REQUIRES_RECONCILIATION",
                "activation_confirmed": False,
                "production_authorized": False,
                "runtime_submitted": False,
                "downstream_release": False,
            }

    return result

def _linking_target_activation_from_submission_v1(
    *,
    context,
    activation_reference,
    intent,
    canonical_submission,
):
    """Adapt existing canonical submission evidence.

    This adapter is called only after the existing Connect
    Domain authority has submitted its workflow.

    It does not create or submit another workflow, inspect
    customer content, grant execution permissions, or claim
    that submitted processing has completed.
    """

    from collections.abc import Mapping

    pipeline = "linking_target_pipeline"

    if (
        context.workspace_id != intent.workspace_id
        or context.domain != intent.domain
        or context.workflow_id != intent.workflow_id
        or context.site_url != intent.site_url
    ):
        raise ValueError(
            "LINKING_TARGET_ACTIVATION_CONTEXT_MISMATCH"
        )

    if canonical_submission is None:
        raise ValueError(
            "LINKING_TARGET_SUBMISSION_EVIDENCE_REQUIRED"
        )

    workflow_id = getattr(
        canonical_submission,
        "workflow_id",
        None,
    )

    correlation_id = getattr(
        canonical_submission,
        "correlation_id",
        None,
    )

    if workflow_id != intent.workflow_id:
        raise ValueError(
            "LINKING_TARGET_SUBMISSION_WORKFLOW_MISMATCH"
        )

    if (
        not isinstance(correlation_id, str)
        or not correlation_id
        or correlation_id != intent.correlation_id
    ):
        raise ValueError(
            "LINKING_TARGET_SUBMISSION_CORRELATION_MISMATCH"
        )

    stage_ids = getattr(
        canonical_submission,
        "stage_ids",
        None,
    )

    job_ids = getattr(
        canonical_submission,
        "job_ids",
        None,
    )

    expected_stages = tuple(
        CONNECTED_DOMAIN_STAGE_IDS
    )

    if (
        not isinstance(stage_ids, (tuple, list))
        or tuple(stage_ids) != expected_stages
    ):
        raise ValueError(
            "LINKING_TARGET_SUBMISSION_STAGE_MISMATCH"
        )

    if (
        not isinstance(job_ids, (tuple, list))
        or len(job_ids) != len(expected_stages)
        or any(
            not isinstance(job_id, str)
            or not job_id
            or job_id != job_id.strip()
            for job_id in job_ids
        )
    ):
        raise ValueError(
            "LINKING_TARGET_SUBMISSION_JOB_IDENTITIES_INVALID"
        )

    if len(set(job_ids)) != len(job_ids):
        raise ValueError(
            "LINKING_TARGET_DUPLICATE_SUBMISSION_JOB_ID"
        )

    evidence = getattr(
        canonical_submission,
        "evidence",
        None,
    )

    if not isinstance(evidence, Mapping):
        raise ValueError(
            "LINKING_TARGET_CANONICAL_EVIDENCE_REQUIRED"
        )

    required_evidence = {
        "connection":
            "runtime_workflow_submission_connection_v1",
        "canonical_bridge":
            "bridge_execution_plan_to_runtime",
        "canonical_mapper":
            "map_runtime_handoffs_to_job_requests",
        "canonical_submitter":
            "submit_runtime_execution_wave",
        "canonical_correlation":
            "WorkflowJobCorrelationRegistry",
    }

    for key, expected in required_evidence.items():

        if evidence.get(key) != expected:
            raise ValueError(
                "LINKING_TARGET_CANONICAL_EVIDENCE_MISMATCH"
            )

    for key in (
        "direct_handler_dispatch",
        "second_queue_created",
        "second_registry_created",
        "second_submitter_created",
    ):

        if evidence.get(key) is not False:
            raise ValueError(
                "LINKING_TARGET_UNEXPECTED_EXECUTION_PATH"
            )

    nested = getattr(
        canonical_submission,
        "submission_result",
        None,
    )

    if nested is None:
        raise ValueError(
            "LINKING_TARGET_NESTED_SUBMISSION_REQUIRED"
        )

    nested_stages = getattr(
        nested,
        "stage_ids",
        None,
    )

    nested_jobs = getattr(
        nested,
        "job_ids",
        None,
    )

    if (
        getattr(nested, "workflow_id", None)
            != workflow_id
        or not isinstance(nested_stages, (tuple, list))
        or tuple(nested_stages) != tuple(stage_ids)
        or not isinstance(nested_jobs, (tuple, list))
        or tuple(nested_jobs) != tuple(job_ids)
    ):
        raise ValueError(
            "LINKING_TARGET_NESTED_SUBMISSION_MISMATCH"
        )

    return {
        "pipeline": pipeline,
        "workspace_id": context.workspace_id,
        "domain": context.domain,
        "workflow_id": context.workflow_id,
        "activation_reference": activation_reference,

        "status": "submitted",

        "activation_confirmed": True,

        # Submission does not prove worker execution
        # or successful processing completion.
        "processing_started": False,
        "processing_complete": False,
        "runtime_submitted": True,
    }


def _website_knowledge_dependency_from_submission_v1(
    *,
    context,
    intent,
    canonical_submission,
):
    """Resolve canonical Site Sources dependency.

    This descriptor is not an execution grant, persistent
    activation record, completion receipt or runtime job.
    """

    from backend.server.pipelines.connect_domain.four_pipeline_activation_coordinator import (
        build_pipeline_activation_reference_v1,
    )

    linking_reference = (
        build_pipeline_activation_reference_v1(
            context=context,
            pipeline="linking_target_pipeline",
        )
    )

    validated = _linking_target_activation_from_submission_v1(
        context=context,
        activation_reference=linking_reference,
        intent=intent,
        canonical_submission=canonical_submission,
    )

    if (
        validated.get("activation_confirmed") is not True
        or validated.get("runtime_submitted") is not True
    ):
        raise ValueError(
            "WEBSITE_KNOWLEDGE_CANONICAL_SUBMISSION_INVALID"
        )

    stage_ids = tuple(canonical_submission.stage_ids)
    job_ids = tuple(canonical_submission.job_ids)

    if stage_ids.count("site_sources") != 1:
        raise ValueError(
            "WEBSITE_KNOWLEDGE_SITE_SOURCES_DEPENDENCY_INVALID"
        )

    site_sources_job_id = job_ids[
        stage_ids.index("site_sources")
    ]

    activation_reference = (
        build_pipeline_activation_reference_v1(
            context=context,
            pipeline="website_knowledge_pipeline",
        )
    )

    return {
        "contract_version":
            "website_knowledge_activation_dependency_v1",
        "pipeline": "website_knowledge_pipeline",
        "workspace_id": context.workspace_id,
        "domain": context.domain,
        "workflow_id": context.workflow_id,
        "correlation_id": intent.correlation_id,
        "activation_reference": activation_reference,
        "dependency_stage": "site_sources",
        "site_sources_job_id": site_sources_job_id,
        "dependency_reference_validated": True,
        "dependency_completion_verified": False,
        "inventory_source": "site_sources",
        "inventory_source_is_filtered_site_pages": False,
        "inventory_availability_verified": False,
        "execution_status":
            "PENDING_AUTHORIZED_EXECUTION_CONNECTION",
        "activation_confirmed": False,
        "runtime_submitted": False,
        "processing_started": False,
        "acquisition_complete": False,
        "pipeline_complete": False,
        "production_authorized": False,
        "downstream_release": False,
    }


def _website_knowledge_activation_from_submission_v1(
    *,
    context,
    activation_reference,
    intent,
    canonical_submission,
):
    """Connect activation identity without premature execution."""

    dependency = (
        _website_knowledge_dependency_from_submission_v1(
            context=context,
            intent=intent,
            canonical_submission=canonical_submission,
        )
    )

    if dependency["activation_reference"] != activation_reference:
        raise ValueError(
            "WEBSITE_KNOWLEDGE_ACTIVATION_REFERENCE_MISMATCH"
        )

    return {
        "pipeline": "website_knowledge_pipeline",
        "workspace_id": context.workspace_id,
        "domain": context.domain,
        "workflow_id": context.workflow_id,
        "activation_reference": activation_reference,
        "status": "waiting_for_dependency",
        "activation_confirmed": True,
        "processing_started": False,
        "processing_complete": False,
        "runtime_submitted": False,
    }


def _confirm_existing_input_pipeline_readiness_v1(
    *,
    context,
    activation_reference,
    pipeline,
    entry_points,
):
    """Confirm structural readiness of existing entry points.

    This is not upload admission, execution authorization,
    document processing or phrase extraction.
    """

    import json
    from pathlib import Path

    from backend.server.pipelines.connect_domain.four_pipeline_activation_coordinator import (
        build_pipeline_activation_reference_v1,
    )

    expected_reference = build_pipeline_activation_reference_v1(
        context=context,
        pipeline=pipeline,
    )

    if activation_reference != expected_reference:
        raise ValueError("INPUT_PIPELINE_REFERENCE_MISMATCH")

    root = Path(
        "backend/server/data/workspaces"
    ).resolve()

    workspace = (
        root / context.workspace_id
    ).resolve()

    if workspace.parent != root:
        raise ValueError("INPUT_PIPELINE_WORKSPACE_INVALID")

    profile = json.loads(
        (workspace / "workspace_profile.json").read_text(
            encoding="utf-8-sig"
        )
    )

    if (
        not isinstance(profile, dict)
        or profile.get("workspace_id") != context.workspace_id
        or str(profile.get("domain") or "").lower()
            != context.domain
        or profile.get("workspace_mode")
            not in ("domain", "connect_domain")
    ):
        raise ValueError("INPUT_PIPELINE_WORKSPACE_MISMATCH")

    if not entry_points or not all(
        callable(entry) for entry in entry_points
    ):
        raise RuntimeError("INPUT_PIPELINE_ENTRY_POINT_UNAVAILABLE")

    return {
        "pipeline": pipeline,
        "workspace_id": context.workspace_id,
        "domain": context.domain,
        "workflow_id": context.workflow_id,
        "activation_reference": activation_reference,
        "ready": True,
        "processing_started": False,
        "processing_complete": False,
        "runtime_submitted": False,
    }


def _uploaded_document_readiness_v1(
    *,
    context,
    activation_reference,
):
    from backend.server.pipelines.upload_document import (
        run_upload_document,
    )

    return _confirm_existing_input_pipeline_readiness_v1(
        context=context,
        activation_reference=activation_reference,
        pipeline="uploaded_document_pipeline",
        entry_points=(run_upload_document,),
    )


def _smart_phrase_readiness_v1(
    *,
    context,
    activation_reference,
):
    from backend.server.pipelines.upload_document.uploaded_document_to_highlight_pipeline.coordinator import (
        run_uploaded_document_to_highlight_pipeline,
    )

    from backend.server.stores.smart_phrase_extractor import (
        extract_smart_phrases,
    )

    return _confirm_existing_input_pipeline_readiness_v1(
        context=context,
        activation_reference=activation_reference,
        pipeline="smart_phrase_extractor_pipeline",
        entry_points=(
            run_uploaded_document_to_highlight_pipeline,
            extract_smart_phrases,
        ),
    )

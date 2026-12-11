"""Internal read-only workspace status projection; not an authorization interface."""
import json
import re
from pathlib import Path
from collections.abc import Mapping
from backend.server.pipelines.connect_domain.coordinator import (
    coordinate_connect_domain_pipeline, ConnectedDomainPipelineCoordinatorError,
)
from backend.server.coordination.universal_workflows.contract import UniversalWorkflowStatus
from backend.server.coordination.workflow_persistence.repository import (
    WorkflowPersistenceNotFoundError, WorkflowPersistenceIntegrityError,
)


def read_connection_status_v1(*, workspace_id, data_root, repository, jobs_reader):
    """Trusted internal callers only. No network, writes, or execution admission."""
    def result(status, reason):
        return {"workspace_id": workspace_id, "connection_status": status,
                "reason": reason}
    if not isinstance(workspace_id, str) or not re.fullmatch(r"ws_[a-z0-9_]+", workspace_id):
        return result("pending", "invalid_workspace_identity")
    try:
        root = Path(data_root).resolve() / "workspaces"
        directory = root / workspace_id
        path = directory / "workspace_profile.json"
        if root.is_symlink() or directory.is_symlink() or path.is_symlink() or directory.resolve().parent != root.resolve():
            return result("pending", "invalid_profile_path")
        profile = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, UnicodeError):
        return result("pending", "profile_unavailable")
    if not isinstance(profile, dict) or profile.get("workspace_id") != workspace_id:
        return result("pending", "profile_identity_mismatch")
    domain = profile.get("domain") or ""
    if not isinstance(domain, str):
        return result("pending", "invalid_domain")
    mode = profile.get("workspace_mode")
    stored = profile.get("connection_status")
    if not domain.strip():
        if mode == "blank" or stored == "disconnected":
            return result("disconnected", "profile_confirms_no_domain")
        return result("pending", "domain_unconfirmed")
    if stored == "disconnected" or mode not in ("domain", "connect_domain"):
        return result("pending", "profile_state_conflict")
    try:
        intent = coordinate_connect_domain_pipeline(workspace_id=workspace_id,
            workspace_name=profile.get("workspace_name"), domain=domain,
            site_url=profile.get("site_url"))
        if intent.workspace_id != workspace_id or intent.domain != domain:
            return result("pending", "canonical_identity_mismatch")
        workflow = repository.load_workflow_record(intent.workflow_id).workflow
    except (ConnectedDomainPipelineCoordinatorError, WorkflowPersistenceNotFoundError,
            WorkflowPersistenceIntegrityError, OSError, ValueError, TypeError):
        return result("pending", "workflow_unavailable")
    if (workflow.workflow_id != intent.workflow_id or workflow.workspace_id != workspace_id
        or workflow.workflow_type != intent.workflow_type or workflow.correlation_id != intent.correlation_id
        or workflow.context.get("domain") != intent.domain
        or workflow.context.get("workspace_id") != workspace_id):
        return result("pending", "workflow_identity_mismatch")
    status = workflow.status
    if not isinstance(status, UniversalWorkflowStatus):
        return result("pending", "unknown_lifecycle")
    if status.name in {"FAILED", "CANCELLED", "ABORTED"}:
        return result("failed", "terminal_workflow_failure")
    if status.name == "COMPLETED":
        return result("pending", "output_readiness_unverified")
    if status.name == "PAUSED":
        return result("pending", "workflow_paused")
    if status.name not in {"CREATED", "READY", "RUNNING", "WAITING", "RECOVERING"}:
        return result("pending", "unknown_lifecycle")
    # Workflow creation precedes canonical submission; require all six native jobs.
    try:
        jobs = jobs_reader()
        if not isinstance(jobs, Mapping):
            return result("pending", "submission_unconfirmed")
        stages = {}
        for key, job in jobs.items():
            meta = job.metadata
            if not isinstance(meta, Mapping):
                continue
            coord = meta.get("coordination")
            if not isinstance(coord, Mapping) or coord.get("workflow_id") != intent.workflow_id:
                continue
            stage = coord.get("stage_id")
            if (stage not in intent.stage_ids or stage in stages or job.job_id != key
                or job.workspace_id != workspace_id or job.job_type != stage + "_stage"
                or coord.get("correlation_id") != intent.correlation_id
                or coord.get("workflow_type") != intent.workflow_type):
                return result("pending", "submission_identity_conflict")
            stages[stage] = job.job_id
        if set(stages) != set(intent.stage_ids):
            return result("pending", "submission_unconfirmed")
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return result("pending", "submission_unavailable")
    return result("processing", "native_submission_confirmed")

"""
LinkCraftor Connect Domain — Pipeline 2

WEBSITE KNOWLEDGE PIPELINE

CONNECT DOMAIN
    -> Site Sources
    -> Site Pages
    -> Enterprise Raw HTML Acquisition
    -> Raw HTML Store
    -> UDARE
    -> Website Article Integrity
    -> Article Validation
    -> Website Unified Content
    -> UUCD
    -> Universal Article Body Store
    -> Certification
    -> Semantic Ready

This coordinator currently creates the existing
website_connection_batch job.

Runtime-foundation expansion is intentionally deferred.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from fastapi import HTTPException




def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_domain(value: str | None) -> str:
    """Validate and canonicalize a public website hostname."""
    import ipaddress
    import re
    from urllib.parse import urlsplit

    raw = str(value or "").strip()

    if not raw:
        raise HTTPException(
            status_code=400,
            detail="domain or url is required",
        )

    def invalid():
        raise HTTPException(
            status_code=400,
            detail="Invalid public domain hostname",
        )

    if (
        "\\" in raw
        or any(character.isspace() for character in raw)
        or (
            "://" in raw
            and not re.match(r"^https?://", raw, re.I)
        )
    ):
        invalid()

    candidate = (
        raw
        if re.match(r"^https?://", raw, re.I)
        else "https://" + raw
    )

    try:
        parsed = urlsplit(candidate)

        if parsed.scheme.lower() not in ("http", "https"):
            invalid()

        hostname = parsed.hostname or ""

        if (
            not hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port is not None
            or parsed.query
            or parsed.fragment
        ):
            invalid()
    except ValueError:
        invalid()

    # Permit one DNS root dot, but not empty interior labels.
    hostname = hostname.lower()

    if hostname.endswith("."):
        hostname = hostname[:-1]

    if hostname.startswith("www."):
        hostname = hostname[4:]

    if len(hostname) > 253:
        invalid()

    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        invalid()

    labels = hostname.split(".")

    if len(labels) < 2:
        invalid()

    if any(
        not 1 <= len(label) <= 63
        or re.fullmatch(
            r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?",
            label,
        ) is None
        for label in labels
    ):
        invalid()

    if re.fullmatch(
        r"(?:[a-z]{2,63}|xn--[a-z0-9-]{2,59})",
        labels[-1],
    ) is None:
        invalid()

    return hostname


def _workspace_id_from_domain(domain: str) -> str:
    normalized = re.sub(
        r"[^a-z0-9]+",
        "_",
        str(domain or "").lower(),
    ).strip("_")

    if not normalized:
        raise HTTPException(
            status_code=400,
            detail="Could not derive workspace_id from domain",
        )

    return f"ws_{normalized}"


def _resolve_workspace_id(
    workspace_id: str | None,
    domain: str,
) -> str:
    """Resolve a safe canonical workspace directory identity."""
    import re

    supplied = str(workspace_id or "").strip()

    if supplied:
        if (
            len(supplied) > 256
            or re.fullmatch(
                r"ws_[a-z0-9_]+",
                supplied,
            ) is None
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "workspace_id must start with ws_ "
                    "and contain only lowercase letters, "
                    "numbers, or underscores"
                ),
            )

        return supplied

    return _workspace_id_from_domain(domain)


def _write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def run_website_knowledge_pipeline(
    *,
    workspace_id: str | None = None,
    domain: str | None = None,
    url: str | None = None,
) -> Dict[str, Any]:
    """
    Start Connect Domain Pipeline 2 — Website Knowledge Pipeline.

    This function records the domain connection and creates the existing
    website_connection_batch job without executing the full workload inside
    the HTTP route.
    """

    clean_domain = _normalize_domain(domain or url)

    resolved_workspace_id = _resolve_workspace_id(
        workspace_id,
        clean_domain,
    )

    connected_at = _now_iso()

    live_domain_payload = {
        "schema_version": "live_domain_connection_v1",
        "workspace_id": resolved_workspace_id,
        "domain": clean_domain,
        "source_type": "website",
        "status": "pending_runtime_integration",
        "connection_status": "pending_runtime_integration",
        "connected_at": connected_at,
        "updated_at": connected_at,
        "pipeline": "website_knowledge_pipeline",
    }

    live_domain_path = (
        Path("backend/server/data/live_domains")
        / f"live_domain_{resolved_workspace_id}.json"
    )

    _write_json(
        live_domain_path,
        live_domain_payload,
    )


    return {
        "ok": False,
        "workspace_id": resolved_workspace_id,
        "domain": clean_domain,
        "connected": True,
        "connection_status": "pending_runtime_integration",
        "execution_status": "PENDING_RUNTIME_INTEGRATION",
        "pipeline": "website_knowledge_pipeline",
        "live_domain_record": str(live_domain_path),
        "job": None,
    }

def prepare_website_knowledge_coordination_v1(
    *,
    workspace_id,
    domain,
    workflow_id,
    site_sources_job_id,
    batch_size=100,
):
    """Prepare the Website Knowledge coordination handoff.

    This entry point does not authorize execution,
    submit jobs or declare acquisition complete.
    """

    from backend.server.workers.website_raw_html_acquisition_orchestrator import (
        prepare_website_knowledge_acquisition_workloads_v1,
    )

    prepared = prepare_website_knowledge_acquisition_workloads_v1(
        workspace_id=workspace_id,
        domain=domain,
        workflow_id=workflow_id,
        site_sources_job_id=site_sources_job_id,
        batch_size=batch_size,
    )

    if prepared.get("ok") is not True:
        raise RuntimeError(
            "WEBSITE_KNOWLEDGE_WORKLOAD_PREPARATION_FAILED"
        )

    if (
        prepared.get("workspace_id") != workspace_id
        or prepared.get("domain") != domain
        or prepared.get("workflow_id") != workflow_id
        or prepared.get("site_sources_job_id")
            != site_sources_job_id
    ):
        raise RuntimeError(
            "WEBSITE_KNOWLEDGE_COORDINATION_IDENTITY_MISMATCH"
        )

    if (
        prepared.get("runtime_submitted") is not False
        or prepared.get("created_job_count") != 0
        or prepared.get("runtime_submission_enabled")
            is not False
    ):
        raise RuntimeError(
            "UNEXPECTED_ACQUISITION_SUBMISSION"
        )

    return {
        "ok": True,
        "pipeline": "website_knowledge_pipeline",
        "workspace_id": workspace_id,
        "domain": domain,
        "workflow_id": workflow_id,
        "site_sources_job_id": site_sources_job_id,
        "inventory_fingerprint":
            prepared["inventory_fingerprint"],
        "eligible_url_count":
            prepared["eligible_url_count"],
        "batch_count": prepared["batch_count"],
        "workloads": prepared["workloads"],
        "coordination_status": "PREPARED",
        "execution_status": "PENDING_RUNTIME_INTEGRATION",
        "runtime_submission_enabled": False,
        "runtime_submitted": False,
        "acquisition_complete": False,
        "downstream_release": False,
    }

def execute_website_knowledge_acquisition_functional_v1(
    *,
    workspace_id,
    domain,
    workflow_id,
    site_sources_job_id,
    acquire_assigned_batch,
    inventory_loader,
    batch_size=100,
):
    """Execute prepared acquisition workloads using supplied dependencies.

    Intended for controlled functional execution.
    Does not grant production authorization, submit runtime
    jobs, or release downstream Website Knowledge stages.
    """

    from collections.abc import Mapping

    from backend.server.workers.website_raw_html_acquisition_orchestrator import (
        invoke_assigned_acquisition_workload_v1,
    )

    if not callable(acquire_assigned_batch):
        raise PermissionError(
            "WEBSITE_KNOWLEDGE_EXECUTION_DEPENDENCY_REQUIRED"
        )

    if not callable(inventory_loader):
        raise ValueError(
            "WEBSITE_KNOWLEDGE_INVENTORY_LOADER_REQUIRED"
        )

    prepared = prepare_website_knowledge_coordination_v1(
        workspace_id=workspace_id,
        domain=domain,
        workflow_id=workflow_id,
        site_sources_job_id=site_sources_job_id,
        batch_size=batch_size,
    )

    if (
        prepared.get("ok") is not True
        or prepared.get("runtime_submitted") is not False
        or prepared.get("runtime_submission_enabled")
            is not False
    ):
        raise RuntimeError(
            "WEBSITE_KNOWLEDGE_PREPARATION_INVALID"
        )

    workloads = prepared["workloads"]

    if len(workloads) != prepared["batch_count"]:
        raise RuntimeError(
            "WEBSITE_KNOWLEDGE_BATCH_COUNT_MISMATCH"
        )

    batch_ids = [
        workload["batch_id"]
        for workload in workloads
    ]

    if len(batch_ids) != len(set(batch_ids)):
        raise RuntimeError(
            "WEBSITE_KNOWLEDGE_DUPLICATE_BATCH"
        )

    assigned_urls = [
        url
        for workload in workloads
        for url in workload["payload"]["assigned_urls"]
    ]

    if (
        len(assigned_urls)
            != prepared["eligible_url_count"]
        or len(assigned_urls)
            != len(set(assigned_urls))
    ):
        raise RuntimeError(
            "WEBSITE_KNOWLEDGE_ASSIGNMENT_COVERAGE_INVALID"
        )

    # Check all workload identities before execution.

    for workload in workloads:

        payload = workload["payload"]

        if (
            payload["workspace_id"] != workspace_id
            or payload["domain"] != domain
            or payload["workflow_id"] != workflow_id
            or payload["inventory_fingerprint"]
                != prepared["inventory_fingerprint"]
            or workload["dependency_job_ids"]
                != [site_sources_job_id]
        ):
            raise RuntimeError(
                "WEBSITE_KNOWLEDGE_WORKLOAD_IDENTITY_MISMATCH"
            )

    completed = []
    completed_urls = 0

    for workload in workloads:

        result = invoke_assigned_acquisition_workload_v1(
            workload=workload,
            acquire_assigned_batch=acquire_assigned_batch,
            inventory_loader=inventory_loader,
        )

        if not isinstance(result, Mapping):
            raise RuntimeError(
                "WEBSITE_KNOWLEDGE_INVALID_BATCH_RESULT"
            )

        if (
            result.get("ok") is not True
            or result.get("status")
                != "ASSIGNED_BATCH_COMPLETE"
            or result.get("workspace_id") != workspace_id
            or result.get("domain") != domain
            or result.get("workflow_id") != workflow_id
            or result.get("batch_id") != workload["batch_id"]
            or result.get("inventory_fingerprint")
                != prepared["inventory_fingerprint"]
            or result.get("downstream_release") is not False
            or result.get("runtime_submitted") is not False
            or result.get("assigned_url_count")
                != len(workload["payload"]["assigned_urls"])
        ):
            raise RuntimeError(
                "WEBSITE_KNOWLEDGE_BATCH_COMPLETION_INVALID"
            )

        completed.append(result)

        completed_urls += result["assigned_url_count"]

    if completed_urls != prepared["eligible_url_count"]:
        raise RuntimeError(
            "WEBSITE_KNOWLEDGE_COMPLETION_COVERAGE_MISMATCH"
        )

    complete = bool(workloads)

    return {
        "ok": True,
        "pipeline": "website_knowledge_pipeline",
        "workspace_id": workspace_id,
        "domain": domain,
        "workflow_id": workflow_id,
        "inventory_fingerprint":
            prepared["inventory_fingerprint"],
        "eligible_url_count":
            prepared["eligible_url_count"],
        "completed_url_count": completed_urls,
        "batch_count": len(workloads),
        "completed_batch_count": len(completed),
        "batch_results": completed,
        "execution_status": (
            "FUNCTIONAL_ACQUISITION_COMPLETE"
            if complete else "NO_ELIGIBLE_URLS"
        ),
        "acquisition_complete": complete,
        "pipeline_complete": False,
        "runtime_submitted": False,
        "production_authorized": False,
        "downstream_release": False,
    }

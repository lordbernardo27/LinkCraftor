from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Set



DATA_ROOT = Path("backend/server/data")


def _safe_workspace_id_v1(workspace_id: str) -> str:
    return str(workspace_id or "").strip().replace("/", "_").replace("\\", "_")




def _raw_html_store_path_v1(workspace_id: str) -> Path:
    return DATA_ROOT / "raw_website_html" / f"raw_website_html_{_safe_workspace_id_v1(workspace_id)}.json"


def _extract_url_v1(page: Any) -> str:
    if isinstance(page, str):
        return page.strip()
    if isinstance(page, dict):
        return str(
            page.get("url")
            or page.get("loc")
            or page.get("canonical_url")
            or page.get("source_url")
            or ""
        ).strip()
    return ""


def _html_id_for_url_v1(url: str) -> str:
    digest = hashlib.sha256(str(url or "").strip().encode("utf-8")).hexdigest()[:16]
    return f"raw_html_{digest}"




def _existing_raw_html_ids_v1(workspace_id: str) -> Set[str]:
    path = _raw_html_store_path_v1(workspace_id)
    if not path.exists():
        return set()

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return set()

    pages = data.get("pages") or {}
    if isinstance(pages, dict):
        return set(pages.keys())

    return set()


def create_raw_html_acquisition_batch_jobs_v1(
    *,
    workspace_id: str,
    batch_size: int = 100,
    checkpoint_every: int = 25,
    sleep_seconds: float = 0.15,
    max_batches: int | None = None,
) -> Dict[str, Any]:
    """
    Fan-out orchestrator for website Raw HTML acquisition.

    Reads Site Pages, subtracts already-acquired Raw HTML records,
    splits remaining URLs into batches, and creates queued jobs.

    Workers should process assigned_urls only.
    Workers should not create successor jobs.
    """

    # Reject invalid batch configuration before
    # loading inventory or preparing acquisition work.
    if type(batch_size) is not int or batch_size <= 0:
        raise ValueError(
            "RAW_HTML_BATCH_SIZE_MUST_BE_POSITIVE_INTEGER"
        )

    if max_batches is not None and (
        type(max_batches) is not int
        or max_batches <= 0
    ):
        raise ValueError(
            "RAW_HTML_MAX_BATCHES_MUST_BE_POSITIVE_INTEGER_OR_NONE"
        )

    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.acquisition_input import (
        load_knowledge_acquisition_pages_v1,
    )
    pages = load_knowledge_acquisition_pages_v1(workspace_id)
    existing_ids = _existing_raw_html_ids_v1(workspace_id)

    remaining = [
        page for page in pages
        if page.get("html_id") not in existing_ids
    ]

    batches = [
        remaining[i:i + int(batch_size)]
        for i in range(0, len(remaining), int(batch_size))
    ]

    if max_batches is not None:
        batches = batches[: int(max_batches)]

    created_jobs = []
    batch_group_id = "raw_html_batch_" + hashlib.sha256(
        f"{workspace_id}:{len(pages)}:{len(existing_ids)}:{len(remaining)}".encode("utf-8")
    ).hexdigest()[:16]

    if batches:
        raise RuntimeError(
            "RAW_HTML_ACQUISITION_PENDING_RUNTIME_INTEGRATION"
        )

    return {
        "ok": True,
        "workspace_id": workspace_id,
        "site_pages_count": len(pages),
        "existing_raw_html_count": len(existing_ids),
        "remaining_raw_html_count": len(remaining),
        "batch_size": int(batch_size),
        "batch_count": len(batches),
        "created_job_count": len(created_jobs),
        "batch_group_id": batch_group_id,
        "created_jobs": created_jobs[:50],
    }

def prepare_website_knowledge_acquisition_workloads_v1(
    *,
    workspace_id,
    domain,
    workflow_id,
    site_sources_job_id,
    batch_size=100,
):
    """Prepare exact acquisition workloads without submitting jobs."""

    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_inventory_repository import (
        load_inventory,
        _safe_workspace,
    )

    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.acquisition_handoff import (
        prepare_knowledge_acquisition_handoff,
    )

    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.runtime_registration import (
        build_acquisition_batch_identity_v1,
        validate_acquisition_runtime_job_v1,
    )

    if type(batch_size) is not int or batch_size <= 0:
        raise ValueError(
            "RAW_HTML_BATCH_SIZE_MUST_BE_POSITIVE_INTEGER"
        )

    for field, value in (
        ("workspace_id", workspace_id),
        ("domain", domain),
        ("workflow_id", workflow_id),
        ("site_sources_job_id", site_sources_job_id),
    ):
        if (
            not isinstance(value, str)
            or not value
            or value != value.strip()
        ):
            raise ValueError("INVALID_" + field.upper())

    if _safe_workspace(workspace_id) != workspace_id:
        raise ValueError("INVALID_WORKSPACE_ID")

    inventory = load_inventory(workspace_id)

    if inventory["domain"] != domain:
        raise PermissionError(
            "ACQUISITION_INVENTORY_DOMAIN_MISMATCH"
        )

    handoff = prepare_knowledge_acquisition_handoff(
        inventory,
        workspace_id=workspace_id,
    )

    encoded_inventory = json.dumps(
        inventory,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")

    fingerprint = hashlib.sha256(
        encoded_inventory
    ).hexdigest()

    eligible = (
        handoff["acquire"] + handoff["inspect"]
    )

    urls = [item["url"] for item in eligible]

    if len(urls) != len(set(urls)):
        raise ValueError(
            "DUPLICATE_ELIGIBLE_ACQUISITION_URL"
        )

    workloads = []

    # Prepare the entire eligible assignment set.
    # Existing persisted records are handled by the
    # acquisition engine's validated resume behavior.

    for start in range(0, len(urls), batch_size):

        assigned = urls[start:start + batch_size]

        payload = {
            "workspace_id": workspace_id,
            "domain": domain,
            "workflow_id": workflow_id,
            "inventory_fingerprint": fingerprint,
            "assigned_urls": assigned,
        }

        batch_id = build_acquisition_batch_identity_v1(
            **payload
        )

        payload["batch_id"] = batch_id

        # Validate the prepared payload without
        # registering or submitting an actual job.

        validate_acquisition_runtime_job_v1(
            job={
                "job_id": "preparation_" + batch_id,
                "job_type": "website_connection_batch",
                "workspace_id": workspace_id,
                "payload": payload,
            }
        )

        workloads.append({
            "job_type": "website_connection_batch",
            "workspace_id": workspace_id,
            "payload": payload,
            "batch_id": batch_id,
            "dependency_job_ids": [
                site_sources_job_id
            ],
            "idempotency_key": batch_id,
        })

    batch_ids = [
        workload["batch_id"]
        for workload in workloads
    ]

    if len(batch_ids) != len(set(batch_ids)):
        raise RuntimeError(
            "DUPLICATE_ACQUISITION_BATCH_IDENTITY"
        )

    assigned_coverage = [
        url
        for workload in workloads
        for url in workload["payload"]["assigned_urls"]
    ]

    if assigned_coverage != urls:
        raise RuntimeError(
            "ACQUISITION_ASSIGNMENT_COVERAGE_MISMATCH"
        )

    return {
        "ok": True,
        "workspace_id": workspace_id,
        "domain": domain,
        "workflow_id": workflow_id,
        "site_sources_job_id": site_sources_job_id,
        "inventory_fingerprint": fingerprint,
        "eligible_url_count": len(urls),
        "batch_count": len(workloads),
        "workloads": workloads,
        "preparation_status": "WORKLOADS_PREPARED",
        "execution_status": "PENDING_RUNTIME_INTEGRATION",
        "runtime_submission_enabled": False,
        "runtime_submitted": False,
        "created_job_count": 0,
        "acquisition_complete": False,
    }

def invoke_assigned_acquisition_workload_v1(
    *,
    workload,
    acquire_assigned_batch,
    inventory_loader,
):
    """Invoke an assigned acquisition using supplied execution dependencies.

    The caller owns the execution authority and isolation boundary.

    This function neither grants authorization nor submits runtime jobs.
    Production callers must use the governed runtime execution pathway.
    """

    from collections.abc import Mapping

    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.runtime_registration import (
        validate_acquisition_runtime_job_v1,
        validate_acquisition_engine_result_v1,
    )

    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.acquisition_handoff import (
        prepare_knowledge_acquisition_handoff,
    )

    if not callable(acquire_assigned_batch):
        raise PermissionError(
            "ACQUISITION_EXECUTION_DEPENDENCY_REQUIRED"
        )

    if not callable(inventory_loader):
        raise ValueError(
            "ACQUISITION_INVENTORY_LOADER_REQUIRED"
        )

    if not isinstance(workload, Mapping):
        raise ValueError(
            "INVALID_ACQUISITION_WORKLOAD"
        )

    payload = workload.get("payload")

    if not isinstance(payload, Mapping):
        raise ValueError(
            "INVALID_ACQUISITION_WORKLOAD_PAYLOAD"
        )

    batch_id = payload.get("batch_id")

    if (
        workload.get("batch_id") != batch_id
        or workload.get("idempotency_key") != batch_id
    ):
        raise ValueError(
            "ACQUISITION_WORKLOAD_IDENTITY_MISMATCH"
        )

    assignment = validate_acquisition_runtime_job_v1(
        job={
            "job_id": "functional_" + str(batch_id),
            "job_type": workload.get("job_type"),
            "workspace_id": workload.get("workspace_id"),
            "payload": dict(payload),
        }
    )

    workspace_id = assignment["workspace_id"]
    domain = assignment["domain"]

    inventory = inventory_loader(workspace_id)

    handoff = prepare_knowledge_acquisition_handoff(
        inventory,
        workspace_id=workspace_id,
    )

    if handoff["domain"] != domain:
        raise PermissionError(
            "ACQUISITION_INVENTORY_DOMAIN_MISMATCH"
        )

    fingerprint = hashlib.sha256(
        json.dumps(
            inventory,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()

    if fingerprint != assignment["inventory_fingerprint"]:
        raise RuntimeError(
            "ACQUISITION_INVENTORY_REVISION_MISMATCH"
        )

    eligible_urls = {
        item["url"]
        for item in (
            handoff["acquire"] + handoff["inspect"]
        )
    }

    if not set(assignment["assigned_urls"]) <= eligible_urls:
        raise PermissionError(
            "ACQUISITION_ASSIGNMENT_OUTSIDE_INVENTORY"
        )

    result = acquire_assigned_batch(
        workspace_id=workspace_id,
        expected_domain=domain,
        assigned_urls=list(assignment["assigned_urls"]),
        dry_run=False,
        resume=True,
        force=False,
    )

    verified = validate_acquisition_engine_result_v1(
        assignment=assignment,
        result=result,
    )

    return {
        "ok": True,
        "workspace_id": workspace_id,
        "domain": domain,
        "workflow_id": assignment["workflow_id"],
        "batch_id": assignment["batch_id"],
        "inventory_fingerprint": fingerprint,
        "assigned_url_count": len(
            assignment["assigned_urls"]
        ),
        "status": "ASSIGNED_BATCH_COMPLETE",
        "acquisition_result": verified,
        "runtime_submitted": False,
        "downstream_release": False,
    }

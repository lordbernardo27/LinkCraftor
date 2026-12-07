"""Website Knowledge acquisition runtime contract.

Production activation remains blocked until trusted
job-specific authorization and worker ownership are integrated.

This module does not register itself, submit jobs,
create a separate queue, or issue authorization.
"""

import hashlib
import json

from collections.abc import Mapping
from urllib.parse import urlsplit


PIPELINE = "website_knowledge_pipeline"
STAGE = "raw_html_acquisition"
JOB_TYPE = "website_connection_batch"

CONTRACT_VERSION = "website_knowledge_acquisition_v1"

REQUIRED_PAYLOAD_FIELDS = (
    "workspace_id",
    "domain",
    "workflow_id",
    "batch_id",
    "inventory_fingerprint",
    "assigned_urls",
)


def _require_text(value, field):

    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
    ):
        raise ValueError("INVALID_" + field.upper())

    return value


def _require_fingerprint(value, field):

    value = _require_text(value, field)

    if (
        len(value) != 64
        or any(c not in "0123456789abcdef" for c in value)
    ):
        raise ValueError("INVALID_" + field.upper())

    return value


def build_acquisition_batch_identity_v1(
    *,
    workspace_id,
    domain,
    workflow_id,
    inventory_fingerprint,
    assigned_urls,
):

    """Produce a content-bound batch identity.

    An identity is not an execution permission.
    """

    document = {
        "version": CONTRACT_VERSION,
        "workspace_id": workspace_id,
        "domain": domain,
        "workflow_id": workflow_id,
        "inventory_fingerprint": inventory_fingerprint,
        "assigned_urls": list(assigned_urls),
    }

    encoded = json.dumps(
        document,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

    return "wk_raw_html_" + hashlib.sha256(encoded).hexdigest()


def validate_acquisition_runtime_job_v1(*, job):

    """Validate job and workload identity without granting permission."""

    if not isinstance(job, Mapping):
        raise ValueError("INVALID_JOB_MAPPING")

    if job.get("job_type") != JOB_TYPE:
        raise ValueError("INVALID_ACQUISITION_JOB_TYPE")

    job_id = _require_text(job.get("job_id"), "job_id")

    workspace_id = _require_text(
        job.get("workspace_id"),
        "workspace_id",
    )

    payload = job.get("payload")

    if not isinstance(payload, Mapping):
        raise ValueError("INVALID_ACQUISITION_PAYLOAD")

    for field in REQUIRED_PAYLOAD_FIELDS:

        if field not in payload:
            raise ValueError("MISSING_PAYLOAD_" + field.upper())

    if payload["workspace_id"] != workspace_id:
        raise PermissionError("ACQUISITION_JOB_WORKSPACE_MISMATCH")

    domain = _require_text(payload["domain"], "domain")

    if domain != domain.lower():
        raise ValueError("INVALID_DOMAIN")

    workflow_id = _require_text(
        payload["workflow_id"],
        "workflow_id",
    )

    fingerprint = _require_fingerprint(
        payload["inventory_fingerprint"],
        "inventory_fingerprint",
    )

    assigned = payload["assigned_urls"]

    if type(assigned) not in (list, tuple) or not assigned:
        raise ValueError("INVALID_ASSIGNED_URLS")

    urls = []

    for url in assigned:

        url = _require_text(url, "assigned_url")

        parsed = urlsplit(url)

        if (
            parsed.scheme != "https"
            or parsed.hostname != domain
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in (None, 443)
            or parsed.fragment
        ):
            raise PermissionError("ASSIGNED_URL_DOMAIN_MISMATCH")

        urls.append(url)

    if len(set(urls)) != len(urls):
        raise ValueError("DUPLICATE_ASSIGNED_URL")

    expected_batch_id = build_acquisition_batch_identity_v1(
        workspace_id=workspace_id,
        domain=domain,
        workflow_id=workflow_id,
        inventory_fingerprint=fingerprint,
        assigned_urls=urls,
    )

    if payload["batch_id"] != expected_batch_id:
        raise ValueError("ACQUISITION_BATCH_IDENTITY_MISMATCH")

    return {
        "job_id": job_id,
        "workspace_id": workspace_id,
        "domain": domain,
        "workflow_id": workflow_id,
        "inventory_fingerprint": fingerprint,
        "batch_id": expected_batch_id,
        "assigned_urls": tuple(urls),
    }


def validate_acquisition_engine_result_v1(
    *,
    assignment,
    result,
):

    """Reject unsuccessful or incomplete acquisition results.

    This validates completion evidence. It does not
    grant permission or authorize downstream release.
    """

    if not isinstance(result, Mapping):
        raise RuntimeError("INVALID_ACQUISITION_ENGINE_RESULT")

    if result.get("ok") is not True:
        raise RuntimeError("ACQUISITION_ENGINE_UNSUCCESSFUL")

    if result.get("dry_run") is not False:
        raise RuntimeError("ACQUISITION_DRY_RUN_NOT_COMPLETION")

    if result.get("workspace_id") != assignment["workspace_id"]:
        raise RuntimeError("ACQUISITION_RESULT_WORKSPACE_MISMATCH")

    if result.get("status") != "ASSIGNED_BATCH_COMPLETE":
        raise RuntimeError("ACQUISITION_BATCH_INCOMPLETE")

    evidence = result.get("input")
    certification = result.get("certification")
    processing = result.get("processing")

    if not all(
        isinstance(item, Mapping)
        for item in (evidence, certification, processing)
    ):
        raise RuntimeError("ACQUISITION_COMPLETION_EVIDENCE_MISSING")

    urls = list(assignment["assigned_urls"])

    if (
        evidence.get("execution_scope") != "assigned_urls"
        or evidence.get("expected_domain") != assignment["domain"]
        or evidence.get("assigned_urls") != urls
        or type(evidence.get("assigned_url_count")) is not int
        or evidence["assigned_url_count"] != len(urls)
    ):
        raise RuntimeError("ACQUISITION_RESULT_ASSIGNMENT_MISMATCH")

    if (
        certification.get("assigned_batch_complete") is not True
        or type(certification.get("assigned_record_count")) is not int
        or certification["assigned_record_count"] != len(urls)
        or type(certification.get("assigned_missing_count")) is not int
        or certification["assigned_missing_count"] != 0
        or certification.get("assigned_missing_ids") != []
        or certification.get("ready_for_ucd_rebuild") is not False
        or type(processing.get("failed")) is not int
        or processing["failed"] != 0
    ):
        raise RuntimeError("ACQUISITION_COMPLETION_NOT_CERTIFIED")

    return result


def execute_website_knowledge_acquisition_job_v1(*, job):

    """Prepared job-aware runtime entry point.

    Keep execution blocked until the trusted authorization,
    persisted claim, inventory revision and lease checks
    are integrated and certified.

    No acquisition engine invocation is permitted yet.
    """

    validate_acquisition_runtime_job_v1(job=job)

    raise PermissionError(
        "WEBSITE_KNOWLEDGE_PRODUCTION_AUTHORIZATION_PENDING"
    )


def build_website_knowledge_runtime_registration_v1():

    """Return registration definition without registering or submitting."""

    return {
        "job_type": JOB_TYPE,
        "handler": (
            "backend.server.pipelines.connect_domain."
            "website_knowledge_pipeline.runtime_registration:"
            "execute_website_knowledge_acquisition_job_v1"
        ),
        "pipeline": PIPELINE,
        "stage": STAGE,
        "description": (
            "Acquire exact assigned Website Knowledge URLs "
            "through the existing acquisition engine."
        ),
        "required_payload_fields": list(REQUIRED_PAYLOAD_FIELDS),
        "predecessor_stages": [],
        "successor_stages": [],
        "idempotency_fields": [
            "workspace_id",
            "workflow_id",
            "batch_id",
        ],
        "retry_policy": {
            "max_attempts": 3,
            "retryable": True,
        },
        "concurrency_policy": {
            "scope": "workspace",
            "max_concurrency": 1,
        },
        "metadata": {
            "contract_version": CONTRACT_VERSION,
            "production_execution_enabled": False,
            "authorization_required": True,
            "authorization_integration_pending": True,
            "persisted_claim_required": True,
            "active_lease_required": True,
            "inventory_revision_required": True,
            "automatic_successor_submission": False,
        },
        "replace": False,
        "persist": False,
    }

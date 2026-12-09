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


def validate_website_knowledge_dependency_evidence_v1(
    *,
    dependency,
    completion_evidence,
    inventory,
):
    """Validate normalized Site Sources completion evidence.

    Evidence must originate from an authoritative runtime
    adapter. This function does not authenticate arbitrary
    caller-supplied evidence or grant production permission.
    """

    import hashlib
    import json
    from collections.abc import Mapping

    if not isinstance(dependency, Mapping):
        raise ValueError(
            "WEBSITE_KNOWLEDGE_DEPENDENCY_REQUIRED"
        )

    if not isinstance(completion_evidence, Mapping):
        raise ValueError(
            "SITE_SOURCES_COMPLETION_EVIDENCE_REQUIRED"
        )

    if not isinstance(inventory, dict):
        raise ValueError(
            "WEBSITE_KNOWLEDGE_INVENTORY_REQUIRED"
        )

    if (
        dependency.get("contract_version")
            != "website_knowledge_activation_dependency_v1"
        or dependency.get("pipeline")
            != "website_knowledge_pipeline"
        or dependency.get("dependency_stage")
            != "site_sources"
        or dependency.get("dependency_reference_validated")
            is not True
        or dependency.get("inventory_source")
            != "site_sources"
        or dependency.get(
            "inventory_source_is_filtered_site_pages"
        ) is not False
    ):
        raise ValueError(
            "WEBSITE_KNOWLEDGE_DEPENDENCY_INVALID"
        )

    identity_fields = (
        "workspace_id",
        "domain",
        "workflow_id",
        "correlation_id",
        "site_sources_job_id",
    )

    for field in identity_fields:

        value = dependency.get(field)

        if (
            not isinstance(value, str)
            or not value
            or value != value.strip()
        ):
            raise ValueError(
                "WEBSITE_KNOWLEDGE_DEPENDENCY_IDENTITY_INVALID"
            )

        if completion_evidence.get(field) != value:
            raise ValueError(
                "SITE_SOURCES_COMPLETION_IDENTITY_MISMATCH"
            )

    if (
        completion_evidence.get("stage") != "site_sources"
        or completion_evidence.get("status") != "completed"
        or completion_evidence.get("success") is not True
        or completion_evidence.get("inventory_persisted")
            is not True
    ):
        raise ValueError(
            "SITE_SOURCES_COMPLETION_NOT_CONFIRMED"
        )

    if (
        inventory.get("schema_version")
            != "website_knowledge_url_inventory_v2"
        or inventory.get("workspace_id")
            != dependency["workspace_id"]
        or inventory.get("domain")
            != dependency["domain"]
        or inventory.get("source") != "site_sources"
        or inventory.get("classification_authority")
            != "website_knowledge_pipeline.url_cleaner"
        or not isinstance(inventory.get("items"), list)
    ):
        raise ValueError(
            "WEBSITE_KNOWLEDGE_INVENTORY_IDENTITY_INVALID"
        )

    actual_fingerprint = hashlib.sha256(
        json.dumps(
            inventory,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()

    if (
        completion_evidence.get("inventory_fingerprint")
        != actual_fingerprint
    ):
        raise ValueError(
            "WEBSITE_KNOWLEDGE_INVENTORY_REVISION_MISMATCH"
        )

    return {
        "ok": True,
        "workspace_id": dependency["workspace_id"],
        "domain": dependency["domain"],
        "workflow_id": dependency["workflow_id"],
        "correlation_id": dependency["correlation_id"],
        "site_sources_job_id":
            dependency["site_sources_job_id"],
        "inventory_fingerprint": actual_fingerprint,
        "completion_evidence_consistent": True,
        "inventory_revision_consistent": True,
        "status": "DEPENDENCY_EVIDENCE_VALIDATED",
        "production_authorized": False,
        "runtime_submitted": False,
        "processing_started": False,
        "acquisition_complete": False,
        "downstream_release": False,
    }


def prepare_acquisition_from_completed_site_sources_v1(
    *,
    dependency,
    batch_size=100,
):
    """Prepare acquisition using persisted Site Sources evidence.

    The canonical job store owns terminal job state.
    The independent inventory repository owns acquisition input.

    This function prepares workloads but does not submit them
    or grant permission to execute them.
    """

    from collections.abc import Mapping
    from dataclasses import asdict, is_dataclass

    from backend.server.orchestration.job_store import (
        get_job,
    )

    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_inventory_repository import (
        load_inventory,
    )

    from backend.server.workers.website_raw_html_acquisition_orchestrator import (
        prepare_website_knowledge_acquisition_workloads_v1,
    )

    if not isinstance(dependency, Mapping):
        raise ValueError(
            "WEBSITE_KNOWLEDGE_DEPENDENCY_REQUIRED"
        )

    if (
        dependency.get("contract_version")
            != "website_knowledge_activation_dependency_v1"
        or dependency.get("pipeline")
            != "website_knowledge_pipeline"
        or dependency.get("dependency_stage")
            != "site_sources"
        or dependency.get("dependency_reference_validated")
            is not True
    ):
        raise ValueError(
            "WEBSITE_KNOWLEDGE_DEPENDENCY_INVALID"
        )

    identity_fields = (
        "workspace_id",
        "domain",
        "workflow_id",
        "correlation_id",
        "site_sources_job_id",
    )

    for field in identity_fields:

        value = dependency.get(field)

        if (
            not isinstance(value, str)
            or not value
            or value != value.strip()
        ):
            raise ValueError(
                "INVALID_DEPENDENCY_IDENTITY_" + field.upper()
            )

    job_id = dependency["site_sources_job_id"]

    persisted_job = get_job(job_id)

    if persisted_job is None:
        raise ValueError(
            "SITE_SOURCES_JOB_NOT_FOUND"
        )

    if is_dataclass(persisted_job) and not isinstance(
        persisted_job, type
    ):
        persisted_job = asdict(persisted_job)

    if not isinstance(persisted_job, Mapping):
        raise ValueError(
            "SITE_SOURCES_JOB_RECORD_INVALID"
        )

    if (
        persisted_job.get("job_id") != job_id
        or persisted_job.get("job_type") != "site_sources_stage"
        or persisted_job.get("workspace_id")
            != dependency["workspace_id"]
        or persisted_job.get("status") != "completed"
    ):
        raise ValueError(
            "SITE_SOURCES_TERMINAL_IDENTITY_MISMATCH"
        )

    payload = persisted_job.get("payload")
    metadata = persisted_job.get("metadata")

    if (
        not isinstance(payload, Mapping)
        or not isinstance(metadata, Mapping)
    ):
        raise ValueError(
            "SITE_SOURCES_PERSISTED_CONTEXT_MISSING"
        )

    # Do not infer workflow or correlation identity from
    # the supplied dependency descriptor.
    #
    # At least one persisted identity source must exist,
    # and all available sources must agree.

    for field in (
        "domain",
        "workflow_id",
        "correlation_id",
    ):

        coordination = metadata.get("coordination", {})

        if not isinstance(coordination, Mapping):
            raise ValueError(
                "SITE_SOURCES_COORDINATION_CONTEXT_INVALID"
            )

        observed = [
            record[field]
            for record in (
                persisted_job,
                payload,
                metadata,
                coordination,
            )
            if field in record
        ]

        if (
            not observed
            or any(
                value != dependency[field]
                for value in observed
            )
        ):
            raise ValueError(
                "SITE_SOURCES_PERSISTED_IDENTITY_MISMATCH_"
                + field.upper()
            )

    receipt = metadata.get(
        "website_knowledge_inventory_evidence"
    )

    if (
        metadata.get("runtime_registration_dispatch")
            != "completed"
        or not isinstance(receipt, Mapping)
        or receipt.get("evidence_available") is not True
        or receipt.get("inventory_persisted") is not True
        or receipt.get("site_sources_job_id") != job_id
        or receipt.get("workspace_id")
            != dependency["workspace_id"]
        or receipt.get("domain")
            != dependency["domain"]
    ):
        raise ValueError(
            "SITE_SOURCES_INVENTORY_COMPLETION_EVIDENCE_MISSING"
        )

    inventory = load_inventory(
        dependency["workspace_id"]
    )

    completion_evidence = {
        "workspace_id": persisted_job["workspace_id"],
        "domain": receipt["domain"],
        "workflow_id": dependency["workflow_id"],
        "correlation_id": dependency["correlation_id"],
        "site_sources_job_id": persisted_job["job_id"],
        "stage": "site_sources",
        "status": persisted_job["status"],
        "success": True,
        "inventory_persisted": receipt["inventory_persisted"],
        "inventory_fingerprint":
            receipt.get("inventory_fingerprint"),
    }

    validated = (
        validate_website_knowledge_dependency_evidence_v1(
            dependency=dependency,
            completion_evidence=completion_evidence,
            inventory=inventory,
        )
    )

    prepared = (
        prepare_website_knowledge_acquisition_workloads_v1(
            workspace_id=validated["workspace_id"],
            domain=validated["domain"],
            workflow_id=validated["workflow_id"],
            site_sources_job_id=validated[
                "site_sources_job_id"
            ],
            batch_size=batch_size,
        )
    )

    if (
        not isinstance(prepared, Mapping)
        or prepared.get("ok") is not True
        or prepared.get("runtime_submitted") is not False
        or prepared.get("runtime_submission_enabled") is not False
        or prepared.get("inventory_fingerprint")
            != validated["inventory_fingerprint"]
    ):
        raise ValueError(
            "WEBSITE_KNOWLEDGE_PREPARATION_REVISION_MISMATCH"
        )

    for field in (
        "workspace_id",
        "domain",
        "workflow_id",
        "site_sources_job_id",
    ):

        if prepared.get(field) != validated[field]:
            raise ValueError(
                "WEBSITE_KNOWLEDGE_PREPARATION_IDENTITY_MISMATCH"
            )

    workloads = prepared.get("workloads")

    if (
        not isinstance(workloads, list)
        or type(prepared.get("batch_count")) is not int
        or prepared["batch_count"] != len(workloads)
    ):
        raise ValueError(
            "WEBSITE_KNOWLEDGE_WORKLOAD_CONTRACT_INVALID"
        )

    return {
        "ok": True,
        "workspace_id": validated["workspace_id"],
        "domain": validated["domain"],
        "workflow_id": validated["workflow_id"],
        "correlation_id": validated["correlation_id"],
        "site_sources_job_id": validated[
            "site_sources_job_id"
        ],
        "inventory_fingerprint":
            validated["inventory_fingerprint"],
        "dependency_completion_verified": True,
        "inventory_revision_verified": True,
        "batch_count": prepared["batch_count"],
        "eligible_url_count": prepared[
            "eligible_url_count"
        ],
        "workloads": workloads,
        "execution_status":
            "VALIDATED_ACQUISITION_WORKLOADS_PREPARED",
        "production_authorized": False,
        "runtime_submitted": False,
        "processing_started": False,
        "acquisition_complete": False,
        "downstream_release": False,
    }


def continue_website_knowledge_from_site_sources_v1(
    *,
    dependency,
    submit_acquisition_workloads,
    batch_size=100,
):
    """Prepare and hand off acquisition work after Site Sources.

    The supplied submission interface must implement canonical,
    idempotent submission and reconciliation of the complete
    workload collection.

    No direct queue creation, raw acquisition execution, or
    independent job persistence is performed here.

    This function is a functional integration interface.
    Production lifecycle invocation requires a separately
    established operational connection.
    """

    from collections.abc import Mapping
    from copy import deepcopy

    def require(condition, message):

        if not condition:
            raise RuntimeError(message)

    require(
        callable(submit_acquisition_workloads),
        "ACQUISITION_SUBMISSION_INTERFACE_UNAVAILABLE",
    )

    require(
        isinstance(dependency, Mapping),
        "SITE_SOURCES_DEPENDENCY_REQUIRED",
    )

    require(
        type(batch_size) is int and batch_size > 0,
        "INVALID_ACQUISITION_BATCH_SIZE",
    )

    prepared = prepare_acquisition_from_completed_site_sources_v1(
        dependency=dependency,
        batch_size=batch_size,
    )

    require(
        isinstance(prepared, Mapping)
        and prepared.get("ok") is True,
        "ACQUISITION_PREPARATION_FAILED",
    )

    require(
        prepared.get("dependency_completion_verified") is True
        and prepared.get("inventory_revision_verified") is True,
        "ACQUISITION_DEPENDENCY_NOT_VERIFIED",
    )

    require(
        prepared.get("runtime_submitted") is False
        and prepared.get("processing_started") is False
        and prepared.get("acquisition_complete") is False,
        "UNEXPECTED_PREPARATION_STATE",
    )

    identity_fields = (
        "workspace_id",
        "domain",
        "workflow_id",
        "correlation_id",
        "site_sources_job_id",
    )

    identity = {}

    for field in identity_fields:

        value = prepared.get(field)

        require(
            isinstance(value, str)
            and bool(value)
            and value == value.strip()
            and value == dependency.get(field),
            "ACQUISITION_IDENTITY_MISMATCH_" + field.upper(),
        )

        identity[field] = value

    fingerprint = prepared.get("inventory_fingerprint")

    require(
        isinstance(fingerprint, str)
        and len(fingerprint) == 64
        and all(
            character in "0123456789abcdef"
            for character in fingerprint
        ),
        "ACQUISITION_INVENTORY_FINGERPRINT_INVALID",
    )

    workloads = prepared.get("workloads")

    require(
        isinstance(workloads, list),
        "ACQUISITION_WORKLOADS_INVALID",
    )

    require(
        type(prepared.get("batch_count")) is int
        and prepared["batch_count"] == len(workloads),
        "ACQUISITION_BATCH_COUNT_MISMATCH",
    )

    eligible_count = prepared.get("eligible_url_count")

    require(
        type(eligible_count) is int
        and eligible_count >= 0,
        "ACQUISITION_ELIGIBLE_COUNT_INVALID",
    )

    batch_ids = set()
    assigned_urls = set()

    # Validate the complete collection before submission.

    for workload in workloads:

        require(
            isinstance(workload, Mapping)
            and workload.get("job_type") == "website_connection_batch"
            and workload.get("workspace_id") == identity["workspace_id"],
            "ACQUISITION_WORKLOAD_IDENTITY_INVALID",
        )

        payload = workload.get("payload")

        require(
            isinstance(payload, Mapping),
            "ACQUISITION_WORKLOAD_PAYLOAD_INVALID",
        )

        for field in (
            "workspace_id",
            "domain",
            "workflow_id",
        ):

            require(
                payload.get(field) == identity[field],
                "ACQUISITION_PAYLOAD_IDENTITY_MISMATCH_"
                + field.upper(),
            )

        require(
            payload.get("inventory_fingerprint") == fingerprint,
            "ACQUISITION_WORKLOAD_REVISION_MISMATCH",
        )

        batch_id = payload.get("batch_id")

        require(
            isinstance(batch_id, str)
            and bool(batch_id)
            and batch_id == workload.get("idempotency_key")
            and batch_id not in batch_ids,
            "ACQUISITION_BATCH_IDENTITY_INVALID",
        )

        require(
            list(workload.get("dependency_job_ids") or ())
            == [identity["site_sources_job_id"]],
            "ACQUISITION_PREDECESSOR_MISMATCH",
        )

        urls = payload.get("assigned_urls")

        require(
            isinstance(urls, (list, tuple))
            and bool(urls),
            "ACQUISITION_ASSIGNED_URLS_INVALID",
        )

        # Reuse the existing runtime workload validator.
        # This validates the assignment, not execution permission.

        validate_acquisition_runtime_job_v1(
            job={
                "job_id": batch_id,
                "job_type": workload["job_type"],
                "workspace_id": workload["workspace_id"],
                "payload": deepcopy(dict(payload)),
            },
        )

        for url in urls:

            require(
                isinstance(url, str)
                and bool(url)
                and url not in assigned_urls,
                "ACQUISITION_DUPLICATE_ASSIGNED_URL",
            )

            assigned_urls.add(url)

        batch_ids.add(batch_id)

    require(
        len(assigned_urls) == eligible_count,
        "ACQUISITION_ASSIGNMENT_COVERAGE_MISMATCH",
    )

    common = {
        **identity,
        "inventory_fingerprint": fingerprint,
        "eligible_url_count": eligible_count,
        "batch_count": len(workloads),
        "dependency_completion_verified": True,
        "inventory_revision_verified": True,
        "processing_started": False,
        "acquisition_complete": False,
        "downstream_release": False,
        "production_authorized": False,
    }

    if not workloads:

        return {
            **common,
            "ok": True,
            "submission_confirmed": False,
            "runtime_submitted": False,
            "created_job_count": 0,
            "reused_job_count": 0,
            "job_ids": [],
            "execution_status": "NO_ELIGIBLE_URLS",
        }

    # Submit the entire validated collection once.
    # The existing submission authority must reconcile
    # existing jobs using their deterministic batch identity.

    receipt = submit_acquisition_workloads(
        workspace_id=identity["workspace_id"],
        domain=identity["domain"],
        workflow_id=identity["workflow_id"],
        correlation_id=identity["correlation_id"],
        site_sources_job_id=identity["site_sources_job_id"],
        inventory_fingerprint=fingerprint,
        workloads=deepcopy(workloads),
    )

    require(
        isinstance(receipt, Mapping)
        and receipt.get("ok") is True,
        "ACQUISITION_SUBMISSION_UNCONFIRMED",
    )

    for field in identity_fields:

        require(
            receipt.get(field) == identity[field],
            "ACQUISITION_SUBMISSION_IDENTITY_MISMATCH_"
            + field.upper(),
        )

    require(
        receipt.get("inventory_fingerprint") == fingerprint,
        "ACQUISITION_SUBMISSION_REVISION_MISMATCH",
    )

    results = receipt.get("results")

    require(
        isinstance(results, list)
        and len(results) == len(workloads),
        "ACQUISITION_SUBMISSION_INCOMPLETE",
    )

    confirmed_batches = set()
    job_ids = set()
    ordered_job_ids = []

    created = 0
    reused = 0

    for result in results:

        require(
            isinstance(result, Mapping),
            "ACQUISITION_SUBMISSION_RESULT_INVALID",
        )

        batch_id = result.get("batch_id")
        job_id = result.get("job_id")

        require(
            isinstance(batch_id, str)
            and batch_id in batch_ids
            and batch_id not in confirmed_batches,
            "ACQUISITION_SUBMITTED_BATCH_MISMATCH",
        )

        require(
            isinstance(job_id, str)
            and bool(job_id)
            and job_id == job_id.strip()
            and job_id not in job_ids,
            "ACQUISITION_SUBMITTED_JOB_ID_INVALID",
        )

        require(
            result.get("workspace_id") == identity["workspace_id"]
            and result.get("job_type") == "website_connection_batch"
            and result.get("inventory_fingerprint") == fingerprint,
            "ACQUISITION_SUBMITTED_JOB_BINDING_MISMATCH",
        )

        was_created = result.get("created")
        was_reused = result.get("reused")

        require(
            type(was_created) is bool
            and type(was_reused) is bool
            and was_created != was_reused,
            "ACQUISITION_SUBMISSION_OUTCOME_INVALID",
        )

        require(
            result.get("persisted") is True
            and result.get("status") in (
                "queued",
                "running",
                "completed",
            ),
            "ACQUISITION_JOB_PERSISTENCE_UNCONFIRMED",
        )

        if was_created:
            created += 1

        if was_reused:
            reused += 1

        confirmed_batches.add(batch_id)
        job_ids.add(job_id)
        ordered_job_ids.append(job_id)

    require(
        confirmed_batches == batch_ids,
        "ACQUISITION_SUBMISSION_COVERAGE_MISMATCH",
    )

    return {
        **common,
        "ok": True,
        "submission_confirmed": True,
        "runtime_submitted": True,
        "created_job_count": created,
        "reused_job_count": reused,
        "job_ids": ordered_job_ids,
        "execution_status": "ACQUISITION_SUBMISSION_CONFIRMED",
    }


def submit_website_knowledge_acquisition_wave_v1(
    *,
    workspace_id,
    domain,
    workflow_id,
    correlation_id,
    site_sources_job_id,
    inventory_fingerprint,
    workloads,
    gateway_options=None,
):
    """Translate acquisition workloads into canonical runtime mappings.

    Universal Coordination retains ownership of execution identity,
    submission, reconciliation and workflow/job correlation.

    This adapter does not execute handlers or enable workers.
    Existing production execution restrictions remain intact.
    """

    from collections.abc import Mapping
    from copy import deepcopy

    from backend.server.coordination.runtime_integration.runtime_job_mapping import (
        RuntimeJobMapping,
        RuntimeJobMappingResult,
        UniversalJobCreationRequest,
    )

    from backend.server.coordination.runtime_integration.runtime_execution_gateway import (
        submit_runtime_execution_wave,
    )

    def require(condition, reason):
        if not condition:
            raise ValueError(reason)

    identity = {
        "workspace_id": workspace_id,
        "domain": domain,
        "workflow_id": workflow_id,
        "correlation_id": correlation_id,
        "site_sources_job_id": site_sources_job_id,
    }

    for field, value in identity.items():

        require(
            isinstance(value, str)
            and bool(value)
            and value == value.strip(),
            "INVALID_ACQUISITION_CONTEXT_" + field.upper(),
        )

    require(
        isinstance(workloads, (list, tuple))
        and bool(workloads),
        "ACQUISITION_WORKLOAD_COLLECTION_REQUIRED",
    )

    require(
        isinstance(inventory_fingerprint, str)
        and len(inventory_fingerprint) == 64
        and all(
            char in "0123456789abcdef"
            for char in inventory_fingerprint
        ),
        "INVALID_ACQUISITION_INVENTORY_REVISION",
    )

    options = (
        {} if gateway_options is None
        else dict(gateway_options)
    )

    require(
        set(options).issubset({
            "submitter",
            "correlation_registry",
            "jobs_reader",
        }),
        "INVALID_GATEWAY_COMPOSITION_OPTIONS",
    )

    mappings = []
    dependencies = {}
    batch_ids = set()
    assigned_urls = set()

    # A stable wave index and deterministic batch stage
    # identifiers allow replay through the same gateway.
    #
    # The canonical gateway, not this adapter, generates
    # the actual runtime execution idempotency key.

    wave_index = 0

    for workload in workloads:

        require(
            isinstance(workload, Mapping)
            and workload.get("workspace_id") == workspace_id
            and workload.get("job_type") == "website_connection_batch",
            "ACQUISITION_WORKLOAD_IDENTITY_MISMATCH",
        )

        payload = workload.get("payload")

        require(
            isinstance(payload, Mapping),
            "ACQUISITION_PAYLOAD_REQUIRED",
        )

        payload = deepcopy(dict(payload))

        for field in (
            "workspace_id",
            "domain",
            "workflow_id",
        ):

            require(
                payload.get(field) == identity[field],
                "ACQUISITION_PAYLOAD_CONTEXT_MISMATCH",
            )

        require(
            payload.get("inventory_fingerprint")
                == inventory_fingerprint,
            "ACQUISITION_INVENTORY_REVISION_MISMATCH",
        )

        batch_id = payload.get("batch_id")

        require(
            isinstance(batch_id, str)
            and bool(batch_id)
            and batch_id == workload.get("idempotency_key")
            and batch_id not in batch_ids,
            "ACQUISITION_BATCH_IDENTITY_MISMATCH",
        )

        require(
            tuple(workload.get("dependency_job_ids") or ())
                == (site_sources_job_id,),
            "ACQUISITION_PREDECESSOR_MISMATCH",
        )

        validate_acquisition_runtime_job_v1(
            job={
                "job_id": batch_id,
                "job_type": "website_connection_batch",
                "workspace_id": workspace_id,
                "payload": payload,
            }
        )

        for url in payload["assigned_urls"]:

            require(
                url not in assigned_urls,
                "DUPLICATE_ACQUISITION_URL",
            )

            assigned_urls.add(url)

        batch_ids.add(batch_id)

        # Each acquisition batch is a separate mapping.
        # Distinct stage IDs prevent same-stage collisions.

        stage_id = batch_id

        metadata = {
            "coordination": {
                "workflow_id": workflow_id,
                "correlation_id": correlation_id,
                "stage_id": stage_id,
                "stage_version": CONTRACT_VERSION,
                "workflow_type": "connect_domain",
                "wave_index": wave_index,
            },
            "website_knowledge_acquisition": {
                "batch_id": batch_id,
                "domain": domain,
                "inventory_fingerprint":
                    inventory_fingerprint,
                "site_sources_job_id":
                    site_sources_job_id,
            },
        }

        request = UniversalJobCreationRequest(
            workspace_id=workspace_id,
            job_type="website_connection_batch",
            payload=payload,
            metadata=metadata,
            pipeline="website_knowledge_pipeline",
            stage="raw_html_acquisition",
            enqueue=True,
        )

        require(
            request.idempotency_key is None,
            "COORDINATION_EXECUTION_KEY_MUST_BE_CANONICAL",
        )

        mapping = RuntimeJobMapping(
            workflow_id=workflow_id,
            correlation_id=correlation_id,
            stage_id=stage_id,
            wave_index=wave_index,
            creation_request=request,
        )

        mappings.append(mapping)

        dependencies[stage_id] = (
            site_sources_job_id,
        )

    stage_ids = tuple(
        mapping.stage_id
        for mapping in mappings
    )

    mapping_result = RuntimeJobMappingResult(
        workflow_id=workflow_id,
        mapping_count=len(mappings),
        mappings=tuple(mappings),
        stage_ids=stage_ids,
    )

    ensure_website_knowledge_acquisition_registration_v1()

    wave = submit_runtime_execution_wave(
        mapping_result=mapping_result,
        dependency_job_ids_by_stage=dependencies,
        execution_semantics="parallel_eligible",
        **options,
    )

    require(
        wave.workflow_id == workflow_id
        and tuple(wave.stage_ids) == stage_ids
        and wave.submission_count == len(mappings),
        "CANONICAL_ACQUISITION_WAVE_MISMATCH",
    )

    require(
        len(wave.submissions) == len(mappings),
        "CANONICAL_ACQUISITION_WAVE_INCOMPLETE",
    )

    results = []

    for stage_id, submission in zip(
        stage_ids,
        wave.submissions,
    ):

        require(
            submission.stage_id == stage_id,
            "CANONICAL_ACQUISITION_STAGE_MISMATCH",
        )

        require(
            isinstance(submission.job_id, str)
            and bool(submission.job_id),
            "CANONICAL_ACQUISITION_JOB_ID_REQUIRED",
        )

        require(
            submission.queued is True,
            "CANONICAL_ACQUISITION_QUEUE_UNCONFIRMED",
        )

        results.append({
            "batch_id": stage_id,
            "job_id": submission.job_id,
            "workspace_id": workspace_id,
            "job_type": "website_connection_batch",
            "inventory_fingerprint":
                inventory_fingerprint,
            "created": submission.created,
            "reused": submission.reused_existing_job,
            "persisted": True,
            "status": "queued",
        })

    require(
        len({
            result["job_id"]
            for result in results
        }) == len(results),
        "DUPLICATE_CANONICAL_ACQUISITION_JOB",
    )

    return {
        **identity,
        "inventory_fingerprint": inventory_fingerprint,
        "ok": True,
        "results": results,
    }


def ensure_website_knowledge_acquisition_registration_v1():
    """Ensure acquisition registration before submission.

    Reuse the existing runtime registry and preserve
    existing production execution restrictions.
    """

    from collections.abc import Mapping

    from backend.server.runtime.universal_runtime_registration import (
        ensure_persisted_runtime_registrations_loaded,
        get_runtime_registration,
        register_runtime_handler,
    )

    definition = (
        build_website_knowledge_runtime_registration_v1()
    )

    if (
        definition.get("persist") is not False
        or definition.get("replace") is not False
        or definition.get("metadata", {}).get(
            "production_execution_enabled"
        ) is not False
    ):
        raise RuntimeError(
            "ACQUISITION_REGISTRATION_CONTRACT_CHANGED"
        )

    handler = definition.get("handler")

    # Existing registration definitions may supply
    # a string reference rather than a callable.

    if isinstance(handler, str):

        expected_handler_ref = handler.strip()

    elif callable(handler):

        module = getattr(handler, "__module__", None)
        qualified = getattr(handler, "__qualname__", None)

        if not module or not qualified:
            raise RuntimeError(
                "ACQUISITION_REGISTRATION_HANDLER_INVALID"
            )

        expected_handler_ref = (
            module + ":" + qualified
        )

    else:

        raise RuntimeError(
            "ACQUISITION_REGISTRATION_HANDLER_INVALID"
        )

    if (
        not expected_handler_ref
        or ":" not in expected_handler_ref
    ):
        raise RuntimeError(
            "ACQUISITION_REGISTRATION_HANDLER_REFERENCE_INVALID"
        )

    ensure_persisted_runtime_registrations_loaded()

    registration = get_runtime_registration(
        definition["job_type"]
    )

    if registration is None:

        register_runtime_handler(
            **definition
        )

        registration = get_runtime_registration(
            definition["job_type"]
        )

    if not isinstance(registration, Mapping):

        raise RuntimeError(
            "ACQUISITION_REGISTRATION_UNAVAILABLE"
        )

    for field in (
        "job_type",
        "pipeline",
        "stage",
    ):

        if registration.get(field) != definition.get(field):

            raise RuntimeError(
                "ACQUISITION_REGISTRATION_CONFLICT_"
                + field.upper()
            )

    metadata = registration.get("metadata")

    if not isinstance(metadata, Mapping):

        raise RuntimeError(
            "ACQUISITION_REGISTRATION_METADATA_MISSING"
        )

    for field, expected in definition["metadata"].items():

        if metadata.get(field) != expected:

            raise RuntimeError(
                "ACQUISITION_REGISTRATION_METADATA_CONFLICT_"
                + field.upper()
            )

    if registration.get("handler_ref") != expected_handler_ref:

        raise RuntimeError(
            "ACQUISITION_REGISTRATION_HANDLER_CONFLICT"
        )

    return registration


def continue_website_knowledge_from_completed_job_v1(
    *,
    site_sources_job_id,
):
    """Continue Website Knowledge from persisted completion.

    The canonical job store supplies the predecessor identity.
    Existing acquisition preparation validates the inventory
    revision and completion evidence before submission.

    This function does not execute acquisition handlers or
    modify existing production execution restrictions.
    """

    from collections.abc import Mapping
    from dataclasses import asdict, is_dataclass

    from backend.server.orchestration.job_store import (
        get_job,
    )

    from backend.server.pipelines.connect_domain.four_pipeline_activation_coordinator import (
        FourPipelineActivationContext,
        build_pipeline_activation_reference_v1,
    )

    def require(condition, message):

        if not condition:
            raise ValueError(message)

    require(
        isinstance(site_sources_job_id, str)
        and bool(site_sources_job_id)
        and site_sources_job_id == site_sources_job_id.strip(),
        "INVALID_SITE_SOURCES_JOB_ID",
    )

    persisted = get_job(site_sources_job_id)

    require(
        persisted is not None,
        "SITE_SOURCES_COMPLETION_NOT_FOUND",
    )

    if is_dataclass(persisted):

        persisted = asdict(persisted)

    require(
        isinstance(persisted, Mapping)
        and persisted.get("job_id") == site_sources_job_id
        and persisted.get("job_type") == "site_sources_stage"
        and persisted.get("status") == "completed",
        "SITE_SOURCES_COMPLETION_REQUIRED",
    )

    workspace_id = persisted.get("workspace_id")
    payload = persisted.get("payload")
    metadata = persisted.get("metadata")

    require(
        isinstance(workspace_id, str)
        and bool(workspace_id)
        and workspace_id == workspace_id.strip()
        and isinstance(payload, Mapping)
        and isinstance(metadata, Mapping),
        "SITE_SOURCES_CONTEXT_INVALID",
    )

    coordination = metadata.get("coordination")

    require(
        isinstance(coordination, Mapping)
        and coordination.get("workflow_type") == "connect_domain"
        and coordination.get("stage_id") == "site_sources",
        "SITE_SOURCES_COORDINATION_CONTEXT_INVALID",
    )

    receipt = metadata.get(
        "website_knowledge_inventory_evidence"
    )

    require(
        metadata.get("runtime_registration_dispatch")
            == "completed"
        and isinstance(receipt, Mapping)
        and receipt.get("evidence_available") is True
        and receipt.get("inventory_persisted") is True
        and receipt.get("site_sources_job_id") == site_sources_job_id
        and receipt.get("workspace_id") == workspace_id,
        "SITE_SOURCES_INVENTORY_EVIDENCE_REQUIRED",
    )

    identity = {}

    for field in (
        "domain",
        "workflow_id",
        "correlation_id",
    ):

        observed = [
            item[field]
            for item in (
                persisted,
                payload,
                metadata,
                coordination,
            )
            if field in item
        ]

        require(
            bool(observed)
            and all(
                isinstance(value, str)
                and bool(value)
                and value == value.strip()
                for value in observed
            )
            and all(
                value == observed[0]
                for value in observed
            ),
            "SITE_SOURCES_CONTEXT_MISMATCH_" + field.upper(),
        )

        identity[field] = observed[0]

    domain = identity["domain"]

    require(
        receipt.get("domain") == domain,
        "SITE_SOURCES_INVENTORY_DOMAIN_MISMATCH",
    )

    fingerprint = receipt.get("inventory_fingerprint")

    require(
        isinstance(fingerprint, str)
        and len(fingerprint) == 64
        and all(
            char in "0123456789abcdef"
            for char in fingerprint
        ),
        "SITE_SOURCES_INVENTORY_REVISION_INVALID",
    )

    # The existing activation reference uses workspace,
    # domain, workflow and pipeline identity.
    #
    # Display-only context fields are not part of that
    # deterministic reference.

    context = FourPipelineActivationContext(
        workspace_id=workspace_id,
        workspace_name=workspace_id,
        domain=domain,
        site_url="https://" + domain,
        workflow_id=identity["workflow_id"],
    )

    activation_reference = (
        build_pipeline_activation_reference_v1(
            context=context,
            pipeline="website_knowledge_pipeline",
        )
    )

    dependency = {
        "contract_version":
            "website_knowledge_activation_dependency_v1",

        "pipeline":
            "website_knowledge_pipeline",

        "workspace_id": workspace_id,
        "domain": domain,
        "workflow_id": identity["workflow_id"],
        "correlation_id": identity["correlation_id"],

        "activation_reference": activation_reference,

        "dependency_stage": "site_sources",
        "site_sources_job_id": site_sources_job_id,

        "dependency_reference_validated": True,
        "dependency_completion_verified": False,

        "inventory_source": "site_sources",
        "inventory_source_is_filtered_site_pages": False,
        "inventory_availability_verified": False,

        "activation_confirmed": False,
        "runtime_submitted": False,
        "processing_started": False,
        "acquisition_complete": False,
        "pipeline_complete": False,
        "production_authorized": False,
        "downstream_release": False,
    }

    # The existing continuation independently reloads
    # and validates the predecessor and inventory evidence.

    return continue_website_knowledge_from_site_sources_v1(
        dependency=dependency,
        submit_acquisition_workloads=(
            submit_website_knowledge_acquisition_wave_v1
        ),
    )


def _build_acquisition_workload_from_runtime_job_v1(
    *,
    job,
):
    """Adapt canonical acquisition job identity.

    The canonical runtime execution identity remains
    separate from the acquisition batch identity.

    This adapter grants no execution permission and
    does not invoke acquisition or submit jobs.
    """

    assignment = validate_acquisition_runtime_job_v1(
        job=job,
    )

    batch_id = assignment["batch_id"]

    return {
        "job_type": job["job_type"],
        "workspace_id": assignment["workspace_id"],
        "batch_id": batch_id,
        "idempotency_key": batch_id,
        "payload": dict(job["payload"]),
    }


from collections.abc import Mapping
from pathlib import Path

PIPELINE = "website_source_pipeline"

VALIDATION_JOB = "article_validation_population_v3"
WUC_JOB = "website_unified_content_population_v1"
UUCD_JOB = "website_knowledge_uucd_convergence_v1"


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _identity(value, name):
    _require(
        isinstance(value, str)
        and bool(value)
        and value.strip() == value,
        "Invalid identity: " + name,
    )
    return value


def _count(value, name):
    _require(
        type(value) is int and value > 0,
        "Invalid population count: " + name,
    )
    return value


def _payload(job, expected_type):

    _require(
        isinstance(job, Mapping),
        "Runtime job must be a mapping.",
    )

    _require(
        job.get("job_type") == expected_type,
        "Unexpected runtime job type.",
    )

    payload = job.get("payload")

    _require(
        isinstance(payload, Mapping),
        "Runtime payload is missing.",
    )

    workspace = _identity(
        job.get("workspace_id"),
        "workspace_id",
    )

    _require(
        payload.get("workspace_id") == workspace,
        "Workspace identity mismatch.",
    )

    return dict(payload)


def build_wuc_successor_payload_v1(
    *,
    workspace_id,
    validation_result,
):

    workspace_id = _identity(
        workspace_id, "workspace_id"
    )

    _require(
        isinstance(validation_result, Mapping),
        "Article Validation result is missing.",
    )

    _require(
        validation_result.get("workspace_id")
        == workspace_id,
        "Article Validation workspace mismatch.",
    )

    _require(
        type(validation_result.get("fail_count")) is int
        and validation_result["fail_count"] == 0,
        "Article Validation contains failures.",
    )

    count = _count(
        validation_result.get("pass_count"),
        "pass_count",
    )

    _require(
        validation_result.get("processed_count") == count,
        "Article Validation population mismatch.",
    )

    return {
        "workspace_id": workspace_id,
        "article_validation_run_id": _identity(
            validation_result.get("run_id"),
            "article_validation_run_id",
        ),
        "article_validation_certificate_id": _identity(
            validation_result.get("certificate_id"),
            "article_validation_certificate_id",
        ),
        "expected_pass_count": count,
    }


def build_uucd_successor_payload_v1(
    *,
    workspace_id,
    wuc_result,
):

    _require(
        isinstance(wuc_result, Mapping),
        "WUC result is missing.",
    )

    _require(
        wuc_result.get("workspace_id") == workspace_id,
        "WUC workspace mismatch.",
    )

    _require(
        wuc_result.get("certificate_status")
        == "CERTIFIED",
        "WUC population is not certified.",
    )

    _require(
        wuc_result.get("accounting_pass") is True,
        "WUC population accounting failed.",
    )

    count = _count(
        wuc_result.get("pass_count"),
        "pass_count",
    )

    _require(
        wuc_result.get("input_count") == count
        and wuc_result.get("processed_count") == count
        and wuc_result.get("fail_count") == 0
        and wuc_result.get("full_body_handoff_ready_count")
        == count,
        "WUC population mismatch.",
    )

    return {
        "workspace_id": workspace_id,
        "article_validation_run_id": _identity(
            wuc_result.get("article_validation_run_id"),
            "article_validation_run_id",
        ),
        "article_validation_certificate_id": _identity(
            wuc_result.get(
                "article_validation_certificate_id"
            ),
            "article_validation_certificate_id",
        ),
        "wuc_run_id": _identity(
            wuc_result.get("run_id"),
            "wuc_run_id",
        ),
        "wuc_certificate_id": _identity(
            wuc_result.get("certificate_id"),
            "wuc_certificate_id",
        ),
        "expected_pass_count": count,
    }


def execute_wuc_runtime_job_v1(job):

    payload = _payload(job, WUC_JOB)

    from backend.server.website_unified_content.wuc_population_runner_v1 import (
        run_wuc_population_v1,
    )

    result = run_wuc_population_v1(
        workspace_id=payload["workspace_id"],
        expected_pass_count=_count(
            payload.get("expected_pass_count"),
            "expected_pass_count",
        ),
        run_id=_identity(
            job.get("job_id"),
            "job_id",
        ),
        article_validation_run_id=_identity(
            payload.get("article_validation_run_id"),
            "article_validation_run_id",
        ),
        article_validation_certificate_id=_identity(
            payload.get(
                "article_validation_certificate_id"
            ),
            "article_validation_certificate_id",
        ),
    )

    _require(
        isinstance(result, Mapping),
        "Invalid WUC execution result.",
    )

    result = dict(result)

    result["article_validation_run_id"] = (
        payload["article_validation_run_id"]
    )

    result["article_validation_certificate_id"] = (
        payload["article_validation_certificate_id"]
    )

    build_uucd_successor_payload_v1(
        workspace_id=payload["workspace_id"],
        wuc_result=result,
    )

    return result


def downstream_registration_definitions_v1():

    return (
        {
            "job_type": WUC_JOB,
            "handler": execute_wuc_runtime_job_v1,
            "pipeline": PIPELINE,
            "stage": "website_unified_content",
            "predecessor_stages": (
                "article_validation",
            ),
            "successor_stages": (
                "website_knowledge_uucd",
            ),
            "required_payload_fields": (
                "workspace_id",
                "article_validation_run_id",
                "article_validation_certificate_id",
                "expected_pass_count",
            ),
        },

        {
            "job_type": UUCD_JOB,
            "handler": execute_website_uucd_population_job_v1,
            "pipeline": PIPELINE,
            "stage": UUCD_STAGE,
            "predecessor_stages": (
                WUC_STAGE,
            ),
            "successor_stages": (),
            "required_payload_fields": (
                "workspace_id",
                "article_validation_run_id",
                "article_validation_certificate_id",
                "wuc_run_id",
                "wuc_certificate_id",
                "expected_pass_count",
                "storage_enabled",
            ),
        },
    )


VALIDATION_STAGE = "article_validation"
WUC_STAGE = "website_unified_content"
UUCD_STAGE = "website_knowledge_uucd"


def resolve_downstream_successor_v1(
    *,
    job,
    stage_result,
    submit_authorized,
):

    _require(
        isinstance(job, Mapping),
        "Invalid predecessor job.",
    )

    _require(
        isinstance(stage_result, Mapping),
        "Invalid predecessor result.",
    )

    _require(
        callable(submit_authorized),
        "Authorized submission interface required.",
    )

    _require(
        job.get("status") == "completed",
        "Predecessor completion required.",
    )

    workspace = _identity(
        job.get("workspace_id"),
        "workspace_id",
    )

    parent_id = _identity(
        job.get("job_id"),
        "job_id",
    )

    payload = job.get("payload")

    _require(
        isinstance(payload, Mapping),
        "Predecessor payload missing.",
    )

    _require(
        payload.get("workspace_id") == workspace,
        "Predecessor workspace mismatch.",
    )

    if payload.get("auto_continue") is False:
        return {
            "ok": True,
            "created": False,
            "status": "AUTO_CONTINUATION_DISABLED",
        }

    stage = job.get("stage")

    if stage in (
        "certification",
        "website_article_integrity_certification",
    ):

        _require(
            stage_result.get("ok") is True,
            "Integrity certification unsuccessful.",
        )

        document = stage_result.get("result")

        _require(
            isinstance(document, Mapping),
            "Integrity certification result missing.",
        )

        _require(
            document.get("workspace_id") == workspace,
            "Integrity certification workspace mismatch.",
        )

        certificate = _identity(
            document.get("certificate_id"),
            "integrity_certificate_id",
        )

        next_type = VALIDATION_JOB
        next_stage = VALIDATION_STAGE

        next_payload = {
            "workspace_id": workspace,
            "integrity_certificate_id": certificate,
        }

    elif stage == VALIDATION_STAGE:

        next_type = WUC_JOB
        next_stage = WUC_STAGE

        next_payload = build_wuc_successor_payload_v1(
            workspace_id=workspace,
            validation_result=stage_result,
        )

    elif stage == WUC_STAGE:

        next_type = UUCD_JOB
        next_stage = UUCD_STAGE

        next_payload = build_uucd_successor_payload_v1(
            workspace_id=workspace,
            wuc_result=stage_result,
        )

    elif stage == UUCD_STAGE:

        return {
            "ok": True,
            "created": False,
            "status": "PIPELINE_COMPLETE",
        }

    else:
        raise ValueError(
            "Unsupported predecessor stage."
        )

    for field in (
        "workflow_id",
        "correlation_id",
        "domain",
        "integrity_run_id",
    ):

        value = payload.get(field)

        if value is not None:
            next_payload[field] = value

    next_payload["workspace_id"] = workspace
    next_payload["auto_continue"] = True
    next_payload["previous_stage"] = stage
    next_payload["stage"] = next_stage
    next_payload["job_type"] = next_type

    # LC_UUCD_STORAGE_PERMISSION_PROPAGATION_V1
    if next_type == UUCD_JOB:
        if payload.get('storage_enabled') is not True:
            return {
                'ok': True,
                'created': False,
                'status': 'STORAGE_AUTHORIZATION_REQUIRED',
            }
        next_payload['storage_enabled'] = payload['storage_enabled']
    return submit_authorized(
        predecessor_job_id=parent_id,
        workspace_id=workspace,
        job_type=next_type,
        stage=next_stage,
        payload=next_payload,
    )


# LC_WEBSITE_UUCD_POPULATION_HANDLER_V1

def execute_website_uucd_population_job_v1(job):
    """Execute an authorized website UUCD population.

    Invocation is owned by the existing downstream execution
    boundary. No successor submission occurs here.
    """

    from pathlib import Path

    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.website_knowledge_uucd_adapter_v1 import (
        converge_certified_website_population_v1,
    )

    payload = _payload(job, UUCD_JOB)

    workspace = _identity(
        payload.get("workspace_id"),
        "workspace_id",
    )

    _require(
        job.get("workspace_id") == workspace,
        "Website UUCD job workspace mismatch.",
    )

    expected = _count(
        payload.get("expected_pass_count"),
        "expected_pass_count",
    )

    validation_run = _identity(
        payload.get("article_validation_run_id"),
        "article_validation_run_id",
    )

    validation_certificate = _identity(
        payload.get("article_validation_certificate_id"),
        "article_validation_certificate_id",
    )

    _identity(
        payload.get("wuc_run_id"),
        "wuc_run_id",
    )

    _identity(
        payload.get("wuc_certificate_id"),
        "wuc_certificate_id",
    )

    # Preserve explicit storage authorization.
    _require(
        payload.get("storage_enabled") is True,
        "Website UUCD storage authorization required.",
    )

    root = Path(__file__).resolve().parents[5]

    _require(
        (root / "backend/server/main.py").is_file(),
        "Canonical website project root is invalid.",
    )

    from backend.server.website_unified_content.certified_wuc_input import (
        load_article_validation_pass_contract_v1,
    )

    contract = load_article_validation_pass_contract_v1(
        workspace,
        expected_pass_count=expected,
        article_validation_run_id=validation_run,
        article_validation_certificate_id=validation_certificate,
    )

    _require(
        contract.get("pass_count") == expected
        and contract.get("workspace_id") == workspace
        and contract.get("fail_count") == 0,
        "Website UUCD certified population mismatch.",
    )

    result = converge_certified_website_population_v1(
        workspace_id=workspace,
        project_root=root,
        article_validation_run_id=validation_run,
        article_validation_certificate_id=validation_certificate,
        storage_enabled=True,
    )

    _require(
        isinstance(result, Mapping)
        and result.get("status")
            == "WEBSITE_UUCD_POPULATION_COMPLETE"
        and result.get("workspace_id") == workspace
        and result.get("expected_count") == expected
        and result.get("converged_count") == expected,
        "Website UUCD population completion failed.",
    )

    completion = result.get("corpus_completion")

    _require(
        isinstance(completion, Mapping)
        and completion.get("status")
            == "VERIFIED_UUCD_CORPUS_COMPLETION_COMPLETE",
        "Automatic corpus completion evidence missing.",
    )

    return dict(result)

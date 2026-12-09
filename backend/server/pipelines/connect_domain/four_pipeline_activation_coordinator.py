"""Centralized Connect Domain four-pipeline activation contract.

This component coordinates activation interfaces only.

It does not allocate workspaces, create runtime infrastructure,
persist jobs, grant authorization, process uploaded documents,
or execute linking and extraction algorithms.

Durable duplicate prevention belongs to the existing activation
authorities consuming the deterministic activation references.
"""

from __future__ import annotations

import hashlib
import json
import re

from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import urlsplit


ACTIVATION_CONTRACT_VERSION = (
    "four_pipeline_activation_v1"
)

PIPELINE_ORDER = (
    "linking_target_pipeline",
    "website_knowledge_pipeline",
    "uploaded_document_pipeline",
    "smart_phrase_extractor_pipeline",
)

AUTOMATIC_PIPELINES = (
    "linking_target_pipeline",
    "website_knowledge_pipeline",
)

INPUT_DEPENDENT_PIPELINES = {
    "uploaded_document_pipeline": "document_upload",
    "smart_phrase_extractor_pipeline": "usable_content",
}

ACCEPTED_AUTOMATIC_STATUSES = frozenset({
    "submitted",
    "processing",
    "completed",
    "already_active",
    "waiting_for_dependency",
    "blocked",
    "failed",
})


class FourPipelineActivationError(RuntimeError):
    """Invalid activation identity or activation contract."""


def _require_text(value, field):

    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
    ):
        raise FourPipelineActivationError(
            "INVALID_ACTIVATION_" + field.upper()
        )

    return value


@dataclass(frozen=True)
class FourPipelineActivationContext:

    workspace_id: str
    workspace_name: str
    domain: str
    site_url: str
    workflow_id: str

    def __post_init__(self):

        for field in (
            "workspace_id",
            "workspace_name",
            "domain",
            "site_url",
            "workflow_id",
        ):

            _require_text(
                getattr(self, field),
                field,
            )

        if not re.fullmatch(
            r"[A-Za-z0-9_-]+",
            self.workspace_id,
        ):
            raise FourPipelineActivationError(
                "INVALID_ACTIVATION_WORKSPACE_ID"
            )

        if (
            self.domain != self.domain.lower()
            or any(
                char.isspace()
                for char in self.domain
            )
        ):
            raise FourPipelineActivationError(
                "INVALID_ACTIVATION_DOMAIN"
            )

        try:

            parsed = urlsplit(self.site_url)
            port = parsed.port

        except ValueError as exc:

            raise FourPipelineActivationError(
                "INVALID_ACTIVATION_SITE_URL"
            ) from exc

        if (
            parsed.scheme not in ("http", "https")
            or parsed.hostname != self.domain
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
            or port not in (None, 80, 443)
        ):
            raise FourPipelineActivationError(
                "ACTIVATION_DOMAIN_URL_MISMATCH"
            )


def build_pipeline_activation_reference_v1(
    *,
    context,
    pipeline,
):

    if not isinstance(
        context,
        FourPipelineActivationContext,
    ):
        raise FourPipelineActivationError(
            "INVALID_ACTIVATION_CONTEXT"
        )

    if pipeline not in PIPELINE_ORDER:

        raise FourPipelineActivationError(
            "UNKNOWN_ACTIVATION_PIPELINE"
        )

    payload = {
        "contract_version": ACTIVATION_CONTRACT_VERSION,
        "workspace_id": context.workspace_id,
        "domain": context.domain,
        "workflow_id": context.workflow_id,
        "pipeline": pipeline,
    }

    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    return (
        "four_pipeline_"
        + hashlib.sha256(encoded).hexdigest()
    )


def _base_pipeline_state(context, pipeline):

    automatic = pipeline in AUTOMATIC_PIPELINES

    return {
        "pipeline": pipeline,
        "workspace_id": context.workspace_id,
        "domain": context.domain,
        "workflow_id": context.workflow_id,
        "activation_reference":
            build_pipeline_activation_reference_v1(
                context=context,
                pipeline=pipeline,
            ),
        "activation_mode": (
            "automatic"
            if automatic
            else "input_dependent"
        ),
        "status": "not_activated",
        "activation_confirmed": False,
        "processing_started": False,
        "processing_complete": False,
        "runtime_submitted": False,
        "input_required":
            INPUT_DEPENDENT_PIPELINES.get(pipeline),
        "error_code": None,
    }


def _activate_automatic_pipeline(
    *,
    context,
    pipeline,
    activation_authority,
):

    state = _base_pipeline_state(
        context,
        pipeline,
    )

    if not callable(activation_authority):

        state.update({
            "status": "blocked",
            "error_code":
                "ACTIVATION_AUTHORITY_NOT_CONNECTED",
        })

        return state

    try:

        response = activation_authority(
            context=context,
            activation_reference=(
                state["activation_reference"]
            ),
        )

        if not isinstance(response, Mapping):

            raise FourPipelineActivationError(
                "INVALID_ACTIVATION_RESPONSE"
            )

        for field, expected in (
            ("workspace_id", context.workspace_id),
            ("domain", context.domain),
            ("workflow_id", context.workflow_id),
            ("pipeline", pipeline),
            (
                "activation_reference",
                state["activation_reference"],
            ),
        ):

            if response.get(field) != expected:

                raise FourPipelineActivationError(
                    "ACTIVATION_RESPONSE_IDENTITY_MISMATCH"
                )

        status = response.get("status")

        if status not in ACCEPTED_AUTOMATIC_STATUSES:

            raise FourPipelineActivationError(
                "INVALID_PIPELINE_ACTIVATION_STATUS"
            )

        for field in (
            "activation_confirmed",
            "processing_started",
            "processing_complete",
            "runtime_submitted",
        ):

            if type(response.get(field)) is not bool:

                raise FourPipelineActivationError(
                    "INVALID_ACTIVATION_STATUS_EVIDENCE"
                )

        confirmed = response["activation_confirmed"]
        started = response["processing_started"]
        complete = response["processing_complete"]
        submitted = response["runtime_submitted"]

        if complete and not started:

            raise FourPipelineActivationError(
                "INCONSISTENT_COMPLETION_EVIDENCE"
            )

        if status == "completed" and not complete:

            raise FourPipelineActivationError(
                "UNCONFIRMED_PIPELINE_COMPLETION"
            )

        if complete and status not in (
            "completed",
            "already_active",
        ):

            raise FourPipelineActivationError(
                "INCONSISTENT_COMPLETION_STATUS"
            )

        if status == "processing" and not started:

            raise FourPipelineActivationError(
                "UNCONFIRMED_PROCESSING_STATUS"
            )

        if status == "submitted" and not submitted:

            raise FourPipelineActivationError(
                "UNCONFIRMED_RUNTIME_SUBMISSION"
            )

        if status in (
            "submitted",
            "processing",
            "completed",
            "already_active",
            "waiting_for_dependency",
        ) and not confirmed:

            raise FourPipelineActivationError(
                "UNCONFIRMED_PIPELINE_ACTIVATION"
            )

        if status in ("blocked", "failed") and confirmed:

            raise FourPipelineActivationError(
                "INCONSISTENT_ACTIVATION_STATUS"
            )

        if status == "blocked" and (
            started or complete or submitted
        ):

            raise FourPipelineActivationError(
                "CONTRADICTORY_BLOCKED_ACTIVATION_EVIDENCE"
            )

        if status == "already_active" and not (
            submitted or started
        ):

            raise FourPipelineActivationError(
                "ALREADY_ACTIVE_WITHOUT_EXECUTION_EVIDENCE"
            )

        if status == "waiting_for_dependency" and (
            started or complete
        ):

            raise FourPipelineActivationError(
                "PREMATURE_PIPELINE_PROCESSING"
            )

        state.update({
            "status": status,
            "activation_confirmed": confirmed,
            "processing_started": started,
            "processing_complete": complete,
            "runtime_submitted": submitted,
            "error_code": (
                "PIPELINE_ACTIVATION_BLOCKED"
                if status == "blocked"
                else "PIPELINE_ACTIVATION_FAILED"
                if status == "failed"
                else None
            ),
        })

        return state

    except Exception:

        # A failing authority may already have performed
        # some work. Never claim that nothing occurred
        # or automatically retry its submission.

        state.update({
            "status": "activation_unconfirmed",
            "activation_confirmed": False,
            "processing_started": None,
            "processing_complete": None,
            "runtime_submitted": None,
            "error_code":
                "PIPELINE_ACTIVATION_REQUIRES_RECONCILIATION",
        })

        return state


def _activate_input_dependent_pipeline(
    *,
    context,
    pipeline,
    readiness_authority,
):

    state = _base_pipeline_state(
        context,
        pipeline,
    )

    if not callable(readiness_authority):

        state.update({
            "status": "readiness_unconfirmed",
            "error_code":
                "READINESS_AUTHORITY_NOT_CONNECTED",
        })

        return state

    try:

        response = readiness_authority(
            context=context,
            activation_reference=(
                state["activation_reference"]
            ),
        )

        if not isinstance(response, Mapping):

            raise FourPipelineActivationError(
                "INVALID_READINESS_RESPONSE"
            )

        if (
            response.get("workspace_id")
                != context.workspace_id
            or response.get("domain")
                != context.domain
            or response.get("workflow_id")
                != context.workflow_id
            or response.get("pipeline") != pipeline
            or response.get("activation_reference")
                != state["activation_reference"]
        ):

            raise FourPipelineActivationError(
                "READINESS_IDENTITY_MISMATCH"
            )

        if (
            response.get("ready") is not True
            or response.get("processing_started")
                is not False
            or response.get("runtime_submitted")
                is not False
            or response.get("processing_complete", False)
                is not False
        ):

            raise FourPipelineActivationError(
                "UNCONFIRMED_OR_PREMATURE_READINESS"
            )

        state.update({
            "status": "ready_awaiting_input",
            "activation_confirmed": True,
        })

        return state

    except Exception:

        state.update({
            "status": "readiness_unconfirmed",
            "processing_started": None,
            "processing_complete": None,
            "runtime_submitted": None,
            "error_code":
                "PIPELINE_READINESS_REQUIRES_RECONCILIATION",
        })

        return state


def activate_four_pipelines_v1(
    *,
    context,
    linking_target_activation=None,
    website_knowledge_activation=None,
    uploaded_document_readiness=None,
    smart_phrase_readiness=None,
):

    """Coordinate four existing activation authorities.

    This function does not implement a separate submission
    registry. Each connected authority is responsible for
    durable idempotency and reconciliation.
    """

    if not isinstance(
        context,
        FourPipelineActivationContext,
    ):

        raise FourPipelineActivationError(
            "INVALID_ACTIVATION_CONTEXT"
        )

    authorities = {
        "linking_target_pipeline":
            linking_target_activation,

        "website_knowledge_pipeline":
            website_knowledge_activation,

        "uploaded_document_pipeline":
            uploaded_document_readiness,

        "smart_phrase_extractor_pipeline":
            smart_phrase_readiness,
    }

    pipelines = {}

    for pipeline in PIPELINE_ORDER:

        if pipeline in AUTOMATIC_PIPELINES:

            state = _activate_automatic_pipeline(
                context=context,
                pipeline=pipeline,
                activation_authority=(
                    authorities[pipeline]
                ),
            )

        else:

            state = _activate_input_dependent_pipeline(
                context=context,
                pipeline=pipeline,
                readiness_authority=(
                    authorities[pipeline]
                ),
            )

        pipelines[pipeline] = state

    confirmed_count = sum(
        state["activation_confirmed"] is True
        for state in pipelines.values()
    )

    if confirmed_count == len(PIPELINE_ORDER):

        collective_status = "activation_confirmed"

    elif confirmed_count:

        collective_status = "partial_activation"

    else:

        collective_status = "activation_unconfirmed"

    return {
        "contract_version":
            ACTIVATION_CONTRACT_VERSION,

        "workspace_id": context.workspace_id,
        "workspace_name": context.workspace_name,
        "domain": context.domain,
        "site_url": context.site_url,
        "workflow_id": context.workflow_id,

        "pipeline_count": len(PIPELINE_ORDER),
        "confirmed_pipeline_count": confirmed_count,

        "activation_status": collective_status,

        "all_pipelines_activated":
            confirmed_count == len(PIPELINE_ORDER),

        "automatic_processing_complete": all(
            pipelines[pipeline]["processing_complete"]
                is True
            for pipeline in AUTOMATIC_PIPELINES
        ),

        "input_dependent_pipelines_ready": all(
            pipelines[pipeline]["status"]
                == "ready_awaiting_input"
            for pipeline in INPUT_DEPENDENT_PIPELINES
        ),

        "pipelines": pipelines,
    }

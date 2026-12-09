"""AK.6: verify externally issued, narrowly scoped worker execution grants.

THIS MODULE CANNOT ISSUE GRANTS. It only verifies signatures using an externally
provisioned Ed25519 public key. The private signing key must stay OUTSIDE the
worker environment and repository. No key or grant => PermissionError.

This is authorization verification, NOT independent worker-process authentication.
Production requires a separately trusted issuer and deployment/IAM controls.
"""
from __future__ import annotations

import base64
import json
import os
import time
from collections.abc import Mapping

from backend.server.runtime.universal_runtime_worker_scope_contract import (
    EXPECTED_SCOPE, STAGES, WORKSPACE_ID, WORKFLOW_ID,
)

WORKER_ID = "universal_runtime_worker_v1"
KEY_ENV = "LC_AK6_AUTHORITY_PUBLIC_KEY_B64"
GRANTS_ENV = "LC_AK6_SIGNED_JOB_GRANTS_JSON"
_MAX_WINDOW_SECONDS = 900


def _decoded(value: str) -> bytes:
    if not isinstance(value, str) or not value or len(value) > 8192:
        raise PermissionError("AK6_DENY_INVALID_ENCODING")
    try:
        return base64.b64decode(value, validate=True)
    except (ValueError, Exception) as exc:
        raise PermissionError("AK6_DENY_INVALID_ENCODING") from exc


def _canonical(payload: Mapping) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def require_signed_ak6_execution_authority(*, job, worker_id: str, action: str, phase: str = "claim") -> str:
    """Deny if grant, job identity, state, or signature cannot be verified.

    Queue invokes this UNDER its claim lock, before registration policy/mutation.
    Handler invokes before either registered handler entry point.
    """
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    if action not in ("claim", "execute") or worker_id != WORKER_ID:
        raise PermissionError("AK6_DENY_WORKER_OR_ACTION")
    if not isinstance(job, Mapping):
        # OrchestrationJob is a canonical dataclass, not a user mapping.
        job_id = getattr(job, "job_id", None)
        workspace_id = getattr(job, "workspace_id", None)
        stage = getattr(job, "job_type", None)
        metadata = getattr(job, "metadata", None)
        status = getattr(job, "status", None)
    else:
        job_id = job.get("job_id")
        workspace_id = job.get("workspace_id")
        stage = job.get("job_type") or job.get("stage")
        metadata = job.get("metadata")
        status = job.get("status")

    if job_id not in EXPECTED_SCOPE or workspace_id != WORKSPACE_ID:
        raise PermissionError("AK6_DENY_JOB_WORKSPACE")
    expected = next((x for x in STAGES if x[1] == job_id), None)
    if expected is None or stage != expected[0] or not isinstance(metadata, Mapping):
        raise PermissionError("AK6_DENY_STAGE_METADATA")
    ref = metadata.get("stage_reference")
    coordination = metadata.get("coordination")
    if not isinstance(ref, Mapping) or not isinstance(coordination, Mapping):
        raise PermissionError("AK6_DENY_LINEAGE_MISSING")
    if (ref.get("handler_ref") != expected[2]
        or ref.get("registration_fingerprint") != expected[3]
        or coordination.get("workflow_id") != WORKFLOW_ID
        or coordination.get("workflow_type") != "connect_domain"):
        raise PermissionError("AK6_DENY_LINEAGE")

    if action == "claim":
        if status != "queued":
            raise PermissionError("AK6_DENY_NOT_QUEUED")
    else:
        # No invocation merely because a caller constructed job mapping.
        if status != "running" or metadata.get("claimed_by_dequeue") is not True:
            raise PermissionError("AK6_DENY_NOT_CLAIMED")
        if metadata.get("worker_id") != WORKER_ID:
            raise PermissionError("AK6_DENY_CLAIM_WORKER")
        if not metadata.get("lease_id") or metadata.get("assigned_worker_id") != WORKER_ID:
            raise PermissionError("AK6_DENY_LEASE_BINDING")

    public_key_b64 = os.environ.get(KEY_ENV, "")
    grants_raw = os.environ.get(GRANTS_ENV, "")
    if not public_key_b64 or not grants_raw:
        raise PermissionError("AK6_DENY_AUTHORITY_UNPROVISIONED")
    raw_public = _decoded(public_key_b64)
    if len(raw_public) != 32 or len(grants_raw) > 120000:
        raise PermissionError("AK6_DENY_AUTHORITY_CONFIG")
    try:
        grants = json.loads(grants_raw)
    except (ValueError, TypeError) as exc:
        raise PermissionError("AK6_DENY_GRANT_DOCUMENT") from exc
    if not isinstance(grants, dict) or set(grants) - EXPECTED_SCOPE:
        raise PermissionError("AK6_DENY_GRANT_COLLECTION")
    envelope = grants.get(job_id)
    if not isinstance(envelope, dict) or set(envelope) != {"payload", "signature"}:
        raise PermissionError("AK6_DENY_GRANT_ABSENT")
    payload = envelope["payload"]
    if not isinstance(payload, dict):
        raise PermissionError("AK6_DENY_GRANT_PAYLOAD")
    required = {"version", "job_id", "workspace_id", "workflow_id", "stage",
                "handler_ref", "registration_fingerprint", "worker_id",
                "not_before", "expires_at", "nonce", "actions"}
    if set(payload) != required:
        raise PermissionError("AK6_DENY_GRANT_FIELDS")
    if (payload["version"] != "AK6-ED25519-v1"
        or payload["job_id"] != job_id
        or payload["workspace_id"] != WORKSPACE_ID
        or payload["workflow_id"] != WORKFLOW_ID
        or payload["stage"] != expected[0]
        or payload["handler_ref"] != expected[2]
        or payload["registration_fingerprint"] != expected[3]
        or payload["worker_id"] != WORKER_ID
        or payload["actions"] != ["claim", "execute"]
        or not isinstance(payload["nonce"], str)
        or len(payload["nonce"]) < 32):
        raise PermissionError("AK6_DENY_GRANT_BINDING")
    start, end = payload["not_before"], payload["expires_at"]
    if (type(start) is not int or type(end) is not int
        or end <= start or end - start > _MAX_WINDOW_SECONDS):
        raise PermissionError("AK6_DENY_WINDOW")
    now = int(time.time())
    if now < start or now >= end:
        raise PermissionError("AK6_DENY_GRANT_EXPIRED")
    signature = _decoded(envelope["signature"])
    if len(signature) != 64:
        raise PermissionError("AK6_DENY_SIGNATURE_FORMAT")
    try:
        Ed25519PublicKey.from_public_bytes(raw_public).verify(signature, _canonical(payload))
    except (InvalidSignature, ValueError) as exc:
        raise PermissionError("AK6_DENY_SIGNATURE_INVALID") from exc
    if action == "execute":
        # AK6_AUTHORITATIVE_PERSISTED_LEASE_ENFORCED
        # Never trust self-declared claimed status or lease metadata.
        from backend.server.runtime.security.ak6_authoritative_lease import (
            require_persisted_ak6_lease,
        )
        require_persisted_ak6_lease(job=job, worker_id=worker_id)
    # AK6_FOUR_CONTROLS_OPERATIONAL_BOUNDARY
    # Attested worker SID, protected pinned issuer, durable replay/revocation.
    from backend.server.runtime.security.ak6_operational_trust import (
        require_operational_ak6_trust,
    )
    return require_operational_ak6_trust(
        job=job, worker_id=worker_id, action=action, phase=phase,
        payload=payload, public_key_bytes=raw_public, nonce=payload["nonce"],
    )


def verify_dynamic_execution_grant_evidence_v1(
    *,
    envelope,
    authoritative_binding,
    trusted_public_key_bytes,
    now_epoch,
):
    """Verify cryptographic and identity consistency.

    This function is a verification primitive only.

    The authoritative binding and pinned public key MUST
    originate from trusted application infrastructure.

    This function does not establish customer authentication,
    authenticate the worker process, claim a job, verify a
    persisted lease, consume a nonce, or grant execution.

    Production execution must additionally enforce those
    requirements through the existing security authorities.
    """

    import base64
    import json
    import re

    from collections.abc import Mapping

    from cryptography.exceptions import InvalidSignature

    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PublicKey,
    )

    def deny(reason):
        raise PermissionError(
            "DYNAMIC_GRANT_DENY_" + reason
        )

    if (
        not isinstance(envelope, Mapping)
        or set(envelope) != {
            "payload",
            "signature",
        }
    ):
        deny("ENVELOPE")

    if not isinstance(
        authoritative_binding,
        Mapping,
    ):
        deny("AUTHORITATIVE_BINDING")

    if (
        type(trusted_public_key_bytes) is not bytes
        or len(trusted_public_key_bytes) != 32
    ):
        deny("TRUSTED_KEY")

    if (
        type(now_epoch) is not int
        or now_epoch < 0
    ):
        deny("CLOCK")

    identity_fields = (
        "principal_id",
        "tenant_id",
        "workspace_id",
        "domain",
        "workflow_id",
        "correlation_id",
        "job_id",
        "job_type",
        "handler_ref",
        "registration_fingerprint",
        "authorization_decision_id",
        "worker_id",
    )

    required_fields = set(
        identity_fields
    ) | {
        "version",
        "not_before",
        "expires_at",
        "nonce",
        "actions",
    }

    payload = envelope["payload"]

    if (
        not isinstance(payload, dict)
        or set(payload) != required_fields
    ):
        deny("PAYLOAD_FIELDS")

    if payload["version"] != (
        "LINKCRAFTOR-DYNAMIC-ED25519-v1"
    ):
        deny("VERSION")

    for field in identity_fields:

        expected = authoritative_binding.get(field)
        supplied = payload[field]

        for value in (expected, supplied):

            if (
                not isinstance(value, str)
                or not value
                or value != value.strip()
                or len(value) > 2048
                or any(
                    ord(character) < 32
                    or ord(character) == 127
                    for character in value
                )
            ):
                deny("IDENTITY_" + field.upper())

        if supplied != expected:

            deny("BINDING_" + field.upper())

    fingerprint = payload[
        "registration_fingerprint"
    ]

    if re.fullmatch(
        r"[0-9a-f]{64}",
        fingerprint,
    ) is None:

        deny("REGISTRATION_FINGERPRINT")

    if payload["actions"] != [
        "claim",
        "execute",
    ]:

        deny("ACTIONS")

    nonce = payload["nonce"]

    if (
        not isinstance(nonce, str)
        or re.fullmatch(
            r"[0-9a-f]{64}",
            nonce,
        ) is None
    ):

        deny("NONCE")

    start = payload["not_before"]
    end = payload["expires_at"]

    if (
        type(start) is not int
        or type(end) is not int
        or start < 0
        or end <= start
        or end - start > 900
    ):

        deny("VALIDITY_WINDOW")

    if not start <= now_epoch < end:

        deny("EXPIRED_OR_NOT_YET_VALID")

    signature_text = envelope["signature"]

    if (
        not isinstance(signature_text, str)
        or len(signature_text) > 128
    ):

        deny("SIGNATURE_FORMAT")

    try:

        signature = base64.b64decode(
            signature_text,
            validate=True,
        )

    except (ValueError, TypeError) as exc:

        raise PermissionError(
            "DYNAMIC_GRANT_DENY_SIGNATURE_ENCODING"
        ) from exc

    if len(signature) != 64:

        deny("SIGNATURE_LENGTH")

    try:

        canonical = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")

        Ed25519PublicKey.from_public_bytes(
            trusted_public_key_bytes
        ).verify(
            signature,
            canonical,
        )

    except (
        InvalidSignature,
        ValueError,
        TypeError,
        UnicodeError,
    ) as exc:

        raise PermissionError(
            "DYNAMIC_GRANT_DENY_SIGNATURE_INVALID"
        ) from exc

    return {
        "ok": True,
        **{
            field: payload[field]
            for field in identity_fields
        },
        "nonce": nonce,
        "not_before": start,
        "expires_at": end,
        "signature_verified": True,
        "identity_binding_verified": True,
        "validity_window_verified": True,
        "trusted_issuer_provisioning_verified": False,
        "customer_authentication_verified": False,
        "worker_authentication_verified": False,
        "persisted_claim_verified": False,
        "active_lease_verified": False,
        "replay_protection_verified": False,
        "execution_authorized": False,
    }

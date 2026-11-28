
"""Fail-closed, job-scoped signed UDARE claim authorization.

This verifies permission to claim a job. It does not authenticate
the running OS process or authorize reconstruction execution.
"""
from __future__ import annotations

import base64
import json
import os
from datetime import datetime, timezone
from collections.abc import Mapping

PUBLIC_KEY_ENV = "UDARE_CLAIM_PUBLIC_KEY_B64"
GRANTS_ENV = "UDARE_CLAIM_GRANTS_JSON"
VERSION = "UDARE-ED25519-CLAIM-v1"

def _decode(value):
    try:
        return base64.b64decode(value, validate=True)
    except Exception as exc:
        raise PermissionError("UDARE_DENY_INVALID_SIGNATURE_ENCODING") from exc

def _timestamp(value):
    if not isinstance(value, str):
        raise PermissionError("UDARE_DENY_GRANT_TIME")
    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise PermissionError("UDARE_DENY_GRANT_TIME") from exc
    if parsed.tzinfo is None:
        raise PermissionError("UDARE_DENY_GRANT_TIMEZONE")
    return parsed.astimezone(timezone.utc)

def require_signed_udare_claim_authority(*, job, worker_id):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PublicKey,
    )

    job_id = getattr(job, "job_id", None)
    workspace_id = getattr(job, "workspace_id", None)
    job_type = getattr(job, "job_type", None)
    status = getattr(job, "status", None)

    if (
        not isinstance(job_id, str) or not job_id
        or not isinstance(workspace_id, str) or not workspace_id
        or job_type != "udare_reconstruction"
        or status != "queued"
        or not isinstance(worker_id, str) or not worker_id.strip()
    ):
        raise PermissionError("UDARE_DENY_CLAIM_IDENTITY")

    public_b64 = os.environ.get(PUBLIC_KEY_ENV, "")
    grants_raw = os.environ.get(GRANTS_ENV, "")

    if not public_b64 or not grants_raw:
        raise PermissionError("UDARE_DENY_CLAIM_AUTHORITY_UNPROVISIONED")

    if len(grants_raw) > 120000:
        raise PermissionError("UDARE_DENY_GRANT_COLLECTION_SIZE")

    public_bytes = _decode(public_b64)
    if len(public_bytes) != 32:
        raise PermissionError("UDARE_DENY_PUBLIC_KEY")

    try:
        collection = json.loads(grants_raw)
    except (TypeError, ValueError) as exc:
        raise PermissionError("UDARE_DENY_GRANT_DOCUMENT") from exc

    if not isinstance(collection, dict):
        raise PermissionError("UDARE_DENY_GRANT_COLLECTION")

    envelope = collection.get(job_id)

    if not isinstance(envelope, dict) or set(envelope) != {
        "payload", "signature"
    }:
        raise PermissionError("UDARE_DENY_GRANT_ABSENT")

    payload = envelope["payload"]

    required = {
        "version", "job_id", "workspace_id", "job_type",
        "worker_id", "action", "not_before", "expires_at", "nonce"
    }

    if not isinstance(payload, dict) or set(payload) != required:
        raise PermissionError("UDARE_DENY_GRANT_FIELDS")

    if (
        payload["version"] != VERSION
        or payload["job_id"] != job_id
        or payload["workspace_id"] != workspace_id
        or payload["job_type"] != "udare_reconstruction"
        or payload["worker_id"] != worker_id
        or payload["action"] != "claim"
        or not isinstance(payload["nonce"], str)
        or len(payload["nonce"]) < 16
    ):
        raise PermissionError("UDARE_DENY_GRANT_SCOPE")

    started = _timestamp(payload["not_before"])
    expires = _timestamp(payload["expires_at"])
    now = datetime.now(timezone.utc)

    if (
        started > now or expires <= now
        or expires <= started
        or (expires - started).total_seconds() > 3600
    ):
        raise PermissionError("UDARE_DENY_GRANT_WINDOW")

    message = json.dumps(
        payload, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    try:
        signature = _decode(envelope["signature"])
        Ed25519PublicKey.from_public_bytes(
            public_bytes
        ).verify(signature, message)
    except (InvalidSignature, ValueError, TypeError) as exc:
        raise PermissionError("UDARE_DENY_GRANT_SIGNATURE") from exc

    return True

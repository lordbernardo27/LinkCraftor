from __future__ import annotations

import re

from dataclasses import dataclass
from typing import Mapping, Any


_SHA256 = re.compile(r"^[0-9a-f]{64}$")

PREPARED = "PREPARED"
SOURCE_COMMITTED = "SOURCE_COMMITTED"
UDUC_COMMITTED = "UDUC_COMMITTED"
CONVERGENCE_COMPLETED = "CONVERGENCE_COMPLETED"
COMPLETED = "COMPLETED"
RECONCILIATION_REQUIRED = "RECONCILIATION_REQUIRED"


_ALLOWED_TRANSITIONS = {
    PREPARED: frozenset({
        SOURCE_COMMITTED,
        RECONCILIATION_REQUIRED,
    }),
    SOURCE_COMMITTED: frozenset({
        UDUC_COMMITTED,
        RECONCILIATION_REQUIRED,
    }),
    UDUC_COMMITTED: frozenset({
        CONVERGENCE_COMPLETED,
        RECONCILIATION_REQUIRED,
    }),
    CONVERGENCE_COMPLETED: frozenset({
        COMPLETED,
        RECONCILIATION_REQUIRED,
    }),
    COMPLETED: frozenset(),
    RECONCILIATION_REQUIRED: frozenset(),
}


class UploadRecoveryContractError(ValueError):
    """Invalid or unsafe upload recovery state."""


@dataclass(frozen=True)
class UploadRecoveryIdentity:
    workspace_id: str
    content_hash: str


def validate_recovery_identity(
    *,
    workspace_id: str,
    content_hash: str,
) -> UploadRecoveryIdentity:
    from backend.server.universal_unified_content_document.uucd_persistence_v1 import (
        _require_workspace_id,
    )

    try:
        workspace = _require_workspace_id(workspace_id)
    except Exception as exc:
        raise UploadRecoveryContractError(
            "Invalid recovery workspace identity."
        ) from exc

    if (
        not isinstance(content_hash, str)
        or _SHA256.fullmatch(content_hash) is None
    ):
        raise UploadRecoveryContractError(
            "Invalid recovery content hash."
        )

    return UploadRecoveryIdentity(
        workspace_id=workspace,
        content_hash=content_hash,
    )


def validate_recovery_state(state: str) -> str:
    if (
        not isinstance(state, str)
        or state not in _ALLOWED_TRANSITIONS
    ):
        raise UploadRecoveryContractError(
            "Unknown recovery journal state."
        )

    return state


def require_recovery_transition(
    *,
    current_state: str,
    next_state: str,
) -> None:
    current = validate_recovery_state(current_state)
    following = validate_recovery_state(next_state)

    if following not in _ALLOWED_TRANSITIONS[current]:
        raise UploadRecoveryContractError(
            "Recovery state transition is not permitted."
        )


def validate_recovery_record(
    record: Mapping[str, Any],
) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise UploadRecoveryContractError(
            "Recovery record must be an object."
        )

    required_keys = {
        "schema_version",
        "workspace_id",
        "content_hash",
        "state",
        "transaction_id",
        "created_at",
        "updated_at",
        "document_id",
        "stored_name",
    }

    if set(record) != required_keys:
        raise UploadRecoveryContractError(
            "Recovery record field contract mismatch."
        )

    if record["schema_version"] != 1:
        raise UploadRecoveryContractError(
            "Unsupported recovery schema version."
        )

    validate_recovery_identity(
        workspace_id=record["workspace_id"],
        content_hash=record["content_hash"],
    )

    state = validate_recovery_state(record["state"])

    for key in (
        "transaction_id",
        "created_at",
        "updated_at",
    ):
        value = record[key]

        if (
            not isinstance(value, str)
            or not value
            or len(value) > 128
        ):
            raise UploadRecoveryContractError(
                f"Invalid recovery field: {key}"
            )

    document_id = record["document_id"]
    stored_name = record["stored_name"]

    if not isinstance(document_id, str):
        raise UploadRecoveryContractError(
            "Invalid recovery document identity."
        )

    if not isinstance(stored_name, str):
        raise UploadRecoveryContractError(
            "Invalid recovery stored filename."
        )

    if len(document_id) > 256 or len(stored_name) > 256:
        raise UploadRecoveryContractError(
            "Recovery identity field exceeds limit."
        )

    if stored_name and (
        stored_name in {".", ".."}
        or "/" in stored_name
        or chr(92) in stored_name
        or ":" in stored_name
    ):
        raise UploadRecoveryContractError(
            "Unsafe recovery stored filename."
        )

    if state in {
        SOURCE_COMMITTED,
        UDUC_COMMITTED,
        CONVERGENCE_COMPLETED,
        COMPLETED,
    } and (not document_id or not stored_name):
        raise UploadRecoveryContractError(
            "Committed recovery state requires source identity."
        )

    # PREPARED may contain a planned identity before source commit.
    # A planned identity is NOT proof that storage has committed.
    # Both identity fields must be present together.
    if state == PREPARED and bool(document_id) != bool(stored_name):
        raise UploadRecoveryContractError(
            "Prepared recovery identity must be complete or absent."
        )

    # Incomplete PREPARED identities remain readable for legacy
    # reconciliation. New journal creation must require both fields
    # before the upload pipeline can be activated.

    return dict(record)

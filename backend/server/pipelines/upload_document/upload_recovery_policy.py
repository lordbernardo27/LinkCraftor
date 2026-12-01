from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from backend.server.pipelines.upload_document.upload_recovery_journal_contract import (
    PREPARED,
    COMPLETED,
    validate_recovery_record,
)

from backend.server.pipelines.upload_document.upload_recovery_evidence_reader import (
    ABSENT,
    MATCHED,
    ORPHAN_SOURCE,
    MISSING_SOURCE,
    IDENTITY_CONFLICT,
    UploadRecoveryEvidence,
)


class UploadRecoveryPolicyError(RuntimeError):
    """Recovery evidence or journal identity is inconsistent."""


@dataclass(frozen=True)
class UploadRecoveryDecision:
    decision_code: str
    journal_state: str
    evidence_classification: str
    transaction_id: str
    document_id: str
    retry_allowed: bool
    source_delete_allowed: bool
    journal_advance_allowed: bool
    reconciliation_required: bool


def evaluate_upload_recovery(
    *,
    journal: Mapping[str, Any],
    evidence: UploadRecoveryEvidence,
) -> UploadRecoveryDecision:
    """
    Classify interrupted upload evidence without taking action.

    No result authorizes automatic retry, deletion, or
    journal advancement.

    Caller must hold the workspace content-transaction lock.
    """

    try:
        record = validate_recovery_record(journal)
    except Exception as exc:
        raise UploadRecoveryPolicyError(
            "Invalid recovery journal."
        ) from exc

    if not isinstance(evidence, UploadRecoveryEvidence):
        raise UploadRecoveryPolicyError(
            "Invalid recovery evidence."
        )

    if (
        evidence.workspace_id != record["workspace_id"]
        or evidence.document_id != record["document_id"]
        or evidence.stored_name != record["stored_name"]
    ):
        raise UploadRecoveryPolicyError(
            "Journal and storage evidence identities differ."
        )

    classification = evidence.classification

    valid_classifications = {
        ABSENT,
        MATCHED,
        ORPHAN_SOURCE,
        MISSING_SOURCE,
        IDENTITY_CONFLICT,
    }

    if classification not in valid_classifications:
        raise UploadRecoveryPolicyError(
            "Unknown recovery evidence classification."
        )

    expected_flags = {
        ABSENT: (False, False),
        MATCHED: (True, True),
        ORPHAN_SOURCE: (False, True),
        MISSING_SOURCE: (True, False),
    }

    if classification in expected_flags:
        expected = expected_flags[classification]

        if (
            evidence.registry_present,
            evidence.source_present,
        ) != expected:
            raise UploadRecoveryPolicyError(
                "Contradictory recovery evidence flags."
            )

    if classification == IDENTITY_CONFLICT:
        decision_code = "IDENTITY_CONFLICT_REVIEW"

    elif classification == ORPHAN_SOURCE:
        decision_code = "ORPHAN_SOURCE_REVIEW"

    elif classification == MISSING_SOURCE:
        decision_code = "MISSING_SOURCE_REVIEW"

    elif classification == ABSENT:
        if record["state"] == PREPARED:
            decision_code = "PREPARED_ABSENT_REVIEW"
        else:
            decision_code = "COMMITTED_STATE_ABSENT_REVIEW"

    elif record["state"] == PREPARED:
        decision_code = "PREPARED_SOURCE_PRESENT_REVIEW"

    elif record["state"] == COMPLETED:
        decision_code = "COMPLETED_INTEGRITY_REVIEW"

    else:
        decision_code = "INCOMPLETE_TRANSACTION_REVIEW"

    return UploadRecoveryDecision(
        decision_code=decision_code,
        journal_state=record["state"],
        evidence_classification=classification,
        transaction_id=record["transaction_id"],
        document_id=record["document_id"],
        retry_allowed=False,
        source_delete_allowed=False,
        journal_advance_allowed=False,
        reconciliation_required=True,
    )

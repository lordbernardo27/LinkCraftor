
from __future__ import annotations

import hashlib
import json

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Dict, Optional
from .security_exception_registry import get_security_exception_registry
from .security_risk_acceptance import get_security_risk_acceptance_workflow
from .security_risk_registry import get_security_risk_registry
from .security_unauthorized_asset_governance import SecurityUnauthorizedAssetGovernance
from .security_unauthorized_asset_evidence import SecurityUnauthorizedAssetEvidence


class SecurityUnauthorizedAssetRemovalRegistry:
    """
    Non-destructive remediation case governance.

    Operational authorization and execution are deliberately
    unavailable until independent authority adapters exist.
    """

    ALLOWED_STATUSES = {
        "requested",
        "under-investigation",
        "awaiting-authorization",
        "authorized",
        "execution-reported",
        "verification-pending",
        "verified",
        "closed",
        "rejected",
        "cancelled",
        "deferred-under-exception",
    }

    BLOCKED_WITHOUT_EXTERNAL_AUTHORITY = {
        "authorized",
        "execution-reported",
        "verification-pending",
        "verified",
        "closed",
        "deferred-under-exception",
    }

    def __init__(self, path: Optional[Path] = None):
        base = Path(__file__).with_name("data")
        self.path = Path(
            path if path is not None
            else base / "security_unauthorized_asset_removal.json"
        )
        self._lock = RLock()
        self._data = self._load()

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _required(value, name):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(name + " must be a nonempty string")
        return value.strip()

    @classmethod
    def deterministic_id(
        cls, *, source_component, source_asset_id, case_type
    ):
        parts = [
            cls._required(source_component, "source_component").lower(),
            cls._required(source_asset_id, "source_asset_id").upper(),
            cls._required(case_type, "case_type").lower(),
        ]
        digest = hashlib.sha256(
            "|".join(parts).encode("utf-8")
        ).hexdigest()[:12].upper()
        return "SEC-UAR-" + digest

    @staticmethod
    def _empty():
        return {
            "schema_version": "1.0.0",
            "architecture_id": "platform-security-architecture",
            "component_id": "3.1.19",
            "registry_name": "LinkCraftor Unauthorized Asset Removal",
            "execution_policy": "governance-only-no-destructive-execution",
            "authorization_policy": "external-verification-required",
            "cases": {},
        }


    @classmethod
    def _validate_case_history(cls, record):
        """
        Validate persisted lifecycle structure and continuity.

        Structural validation is not cryptographic tamper evidence.
        """
        history = record.get("history")

        if not isinstance(history, list) or not history:
            raise ValueError("Remediation audit history is empty")

        allowed_transitions = {
            "requested": {
                "under-investigation", "rejected", "cancelled",
            },
            "under-investigation": {
                "awaiting-authorization", "rejected", "cancelled",
            },
            "awaiting-authorization": {
                "under-investigation", "rejected", "cancelled",
            },
        }

        def parse_timestamp(value):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Missing audit timestamp")
            try:
                parsed = datetime.fromisoformat(value)
            except ValueError as exc:
                raise ValueError("Malformed audit timestamp") from exc
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError("Audit timestamp lacks timezone")
            return parsed

        requested_at = parse_timestamp(record.get("requested_at"))
        previous_timestamp = None
        current_status = None

        for index, entry in enumerate(history):
            if not isinstance(entry, dict):
                raise ValueError("Malformed audit history entry")

            for field in (
                "actor_reference",
                "reason",
                "evidence_reference",
            ):
                value = entry.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        "Missing audit history field: " + field
                    )

            timestamp = parse_timestamp(entry.get("timestamp"))

            if (
                previous_timestamp is not None
                and timestamp < previous_timestamp
            ):
                raise ValueError("Audit timestamps are out of order")

            previous_timestamp = timestamp
            old_status = entry.get("previous_status")
            new_status = entry.get("new_status")

            if index == 0:
                if old_status is not None or new_status != "requested":
                    raise ValueError("Invalid remediation creation event")

                if timestamp != requested_at:
                    raise ValueError("Creation timestamp mismatch")

                if entry["actor_reference"] != record.get("requested_by"):
                    raise ValueError("Creation actor mismatch")

                if entry["evidence_reference"] != record.get(
                    "finding_reference"
                ):
                    raise ValueError("Creation evidence mismatch")

            else:
                if old_status != current_status:
                    raise ValueError("Broken audit transition continuity")

                if new_status == old_status:
                    if (
                        entry["reason"] != "governance-reference-review"
                        or current_status not in {
                            "under-investigation",
                            "awaiting-authorization",
                        }
                    ):
                        raise ValueError(
                            "Unauthorized same-status audit entry"
                        )
                elif new_status not in allowed_transitions.get(
                    current_status, set()
                ):
                    raise ValueError("Unauthorized persisted transition")

            current_status = new_status

        if current_status != record.get("case_status"):
            raise ValueError("Case status contradicts audit history")

        if current_status in cls.BLOCKED_WITHOUT_EXTERNAL_AUTHORITY:
            raise ValueError(
                "Persisted execution status requires unavailable authority"
            )

    def _load(self):
        if not self.path.exists():
            return self._empty()

        data = json.loads(
            self.path.read_text(encoding="utf-8-sig")
        )
        if not isinstance(data, dict):
            raise ValueError("Remediation store must be an object")
        if not isinstance(data.get("cases"), dict):
            raise ValueError("Remediation cases must be an object")

        for case_id, record in data["cases"].items():
            if not isinstance(record, dict):
                raise ValueError("Malformed remediation case")
            if record.get("remediation_case_id") != case_id:
                raise ValueError("Remediation case identity mismatch")
            if record.get("case_status") not in self.ALLOWED_STATUSES:
                raise ValueError("Invalid persisted case status")
            if not isinstance(record.get("history"), list):
                raise ValueError("Missing remediation audit history")

        for record in data["cases"].values():
            self._validate_case_history(record)

        return data

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(
            self.path.suffix + ".tmp"
        )
        try:
            temporary.write_text(
                json.dumps(
                    self._data,
                    indent=2,
                    sort_keys=True,
                    ensure_ascii=False,
                ) + "\n",
                encoding="utf-8",
            )
            temporary.replace(self.path)
        finally:
            if temporary.exists():
                temporary.unlink()

    def request(
        self,
        *,
        source_component: str,
        source_asset_id: str,
        asset_type: str,
        case_type: str,
        finding_reference: str,
        finding_evidence: str,
        reason: str,
        requested_by: str,
        proposed_action: str,
        affected_environment: str,
    ) -> Dict[str, Any]:

        values = {
            "source_component": source_component,
            "source_asset_id": source_asset_id,
            "asset_type": asset_type,
            "case_type": case_type,
            "finding_reference": finding_reference,
            "finding_evidence": finding_evidence,
            "reason": reason,
            "requested_by": requested_by,
            "proposed_action": proposed_action,
            "affected_environment": affected_environment,
        }

        normalized = {
            field: self._required(value, field)
            for field, value in values.items()
        }

        evidence_result = SecurityUnauthorizedAssetEvidence().verify(
            source_component=normalized["source_component"],
            source_asset_id=normalized["source_asset_id"],
            finding_reference=normalized["finding_reference"],
            affected_environment=normalized["affected_environment"],
        )

        if (
            not isinstance(evidence_result, dict)
            or evidence_result.get("verified") is not True
            or evidence_result.get("operational_removal_authorized") is not False
        ):
            raise PermissionError(
                "Authoritative source verification failed closed"
            )

        case_id = self.deterministic_id(
            source_component=normalized["source_component"],
            source_asset_id=normalized["source_asset_id"],
            case_type=normalized["case_type"],
        )

        now = self._now()
        record = {
            **normalized,
            "remediation_case_id": case_id,
            "architecture_id": "platform-security-architecture",
            "component_id": "3.1.19",
            "case_status": "requested",
            "requested_at": now,
            "source_evidence_verified_at": now,
            "source_environment_verified": (
                evidence_result.get("environment_verified") is True
            ),
            "asset_owner_reference": None,
            "control_owner_reference": None,
            "control_reference": None,
            "risk_reference": None,
            "exception_reference": None,
            "risk_acceptance_reference": None,
            "operational_authorization_reference": None,
            "operational_approver": None,
            "operational_approval_evidence": None,
            "execution_authority": None,
            "execution_reference": None,
            "execution_evidence": None,
            "verification_authority": None,
            "verification_evidence": None,
            "closure_evidence": None,
            "history": [{
                "previous_status": None,
                "new_status": "requested",
                "actor_reference": normalized["requested_by"],
                "timestamp": now,
                "reason": normalized["reason"],
                "evidence_reference": normalized["finding_reference"],
            }],
        }

        with self._lock:
            if case_id in self._data["cases"]:
                raise ValueError(
                    "Remediation case already exists: " + case_id
                )
            self._data["cases"][case_id] = record
            try:
                self._save()
            except Exception:
                del self._data["cases"][case_id]
                raise
            return deepcopy(record)

    def get(self, remediation_case_id: str) -> Dict[str, Any]:
        case_id = self._required(
            remediation_case_id, "remediation_case_id"
        ).upper()
        with self._lock:
            if case_id not in self._data["cases"]:
                raise KeyError("Remediation case not found: " + case_id)
            return deepcopy(self._data["cases"][case_id])

    def list(self, *, case_status=None):
        with self._lock:
            records = deepcopy(list(self._data["cases"].values()))
        if case_status is not None:
            records = [
                record for record in records
                if record["case_status"] == case_status
            ]
        return records

    def transition(
        self,
        remediation_case_id: str,
        *,
        new_status: str,
        actor_reference: str,
        reason: str,
        evidence_reference: str,
    ) -> Dict[str, Any]:

        new_status = self._required(
            new_status, "new_status"
        ).lower()
        actor = self._required(
            actor_reference, "actor_reference"
        )
        reason = self._required(reason, "reason")
        evidence = self._required(
            evidence_reference, "evidence_reference"
        )

        if new_status not in self.ALLOWED_STATUSES:
            raise ValueError("Invalid remediation status")

        if new_status in self.BLOCKED_WITHOUT_EXTERNAL_AUTHORITY:
            raise PermissionError(
                "Independent operational authorization or "
                "verification adapter is not integrated"
            )

        transitions = {
            "requested": {
                "under-investigation",
                "rejected",
                "cancelled",
            },
            "under-investigation": {
                "awaiting-authorization",
                "rejected",
                "cancelled",
            },
            "awaiting-authorization": {
                "under-investigation",
                "rejected",
                "cancelled",
            },
        }

        case_id = self._required(
            remediation_case_id, "remediation_case_id"
        ).upper()

        with self._lock:
            if case_id not in self._data["cases"]:
                raise KeyError("Remediation case not found: " + case_id)

            record = self._data["cases"][case_id]
            current = record["case_status"]

            if new_status not in transitions.get(current, set()):
                raise ValueError(
                    "Unauthorized remediation transition: "
                    + current + " -> " + new_status
                )

            before = deepcopy(record)

            record["case_status"] = new_status
            record["history"].append({
                "previous_status": current,
                "new_status": new_status,
                "actor_reference": actor,
                "timestamp": self._now(),
                "reason": reason,
                "evidence_reference": evidence,
            })

            try:
                self._save()
            except Exception:
                self._data["cases"][case_id] = before
                raise

            return deepcopy(record)


    def review_governance(
        self,
        remediation_case_id,
        *,
        actor_reference,
        evidence_reference,
        exception_id=None,
        control_id=None,
        acceptance_id=None,
        risk_id=None,
    ):
        """
        Validate and record governance references.

        This never grants operational authorization.
        References must be revalidated before future use.
        """
        actor = self._required(actor_reference, "actor_reference")
        evidence = self._required(
            evidence_reference, "evidence_reference"
        )
        case_id = self._required(
            remediation_case_id, "remediation_case_id"
        ).upper()

        if not exception_id and not acceptance_id:
            raise ValueError("At least one governance reference is required")

        validator = SecurityUnauthorizedAssetGovernance()

        with self._lock:
            if case_id not in self._data["cases"]:
                raise KeyError("Remediation case not found: " + case_id)

            record = self._data["cases"][case_id]

            if record["case_status"] not in {
                "under-investigation",
                "awaiting-authorization",
            }:
                raise ValueError(
                    "Governance review requires an active investigation"
                )

            if actor == record["requested_by"]:
                raise PermissionError(
                    "Requester cannot independently review own case"
                )

            if record.get("source_environment_verified") is not True:
                raise PermissionError(
                    "Governance review requires independently "
                    "verified source environment"
                )

            checked_exception = None
            checked_acceptance = None

            if exception_id is not None:
                control_id = self._required(control_id, "control_id")
                checked_exception = self._required(
                    exception_id, "exception_id"
                ).upper()

                if not validator.check_exception(
                    registry=get_security_exception_registry(),
                    exception_id=checked_exception,
                    source_asset_id=record["source_asset_id"],
                    environment=record["affected_environment"],
                    control_id=control_id,
                ):
                    raise PermissionError(
                        "Exception reference failed authoritative validation"
                    )

            if acceptance_id is not None:
                risk_id = self._required(risk_id, "risk_id")
                checked_acceptance = self._required(
                    acceptance_id, "acceptance_id"
                ).upper()

                if not validator.check_risk_acceptance(
                    registry=get_security_risk_acceptance_workflow(),
                    acceptance_id=checked_acceptance,
                    risk_id=risk_id,
                ):
                    raise PermissionError(
                        "Risk acceptance failed authoritative validation"
                    )

            if checked_acceptance is not None:
                if not validator.check_risk_asset_scope(
                    registry=get_security_risk_registry(),
                    risk_id=risk_id,
                    source_component=record["source_component"],
                    source_asset_id=record["source_asset_id"],
                    environment=record["affected_environment"],
                ):
                    raise PermissionError(
                        "Risk does not authoritatively cover "
                        "this remediation asset and environment"
                    )

            before = deepcopy(record)
            now = self._now()

            if checked_exception is not None:
                record["exception_reference"] = checked_exception
                record["control_reference"] = control_id

            if checked_acceptance is not None:
                record["risk_acceptance_reference"] = checked_acceptance
                record["risk_reference"] = risk_id

            record["last_governance_review_at"] = now
            record["history"].append({
                "previous_status": record["case_status"],
                "new_status": record["case_status"],
                "actor_reference": actor,
                "timestamp": now,
                "reason": "governance-reference-review",
                "evidence_reference": evidence,
            })

            try:
                self._save()
            except Exception:
                self._data["cases"][case_id] = before
                raise

            return deepcopy(record)

    def count(self):
        with self._lock:
            return len(self._data["cases"])


_default_registry = None


def get_security_unauthorized_asset_removal_registry():
    global _default_registry
    if _default_registry is None:
        _default_registry = SecurityUnauthorizedAssetRemovalRegistry()
    return _default_registry

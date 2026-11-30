"""Read-only Phase 3 evidence integrity and freshness assessment.

No trusted fingerprint baseline or approved freshness policy is implied.
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from backend.server.architecture_registry.security_phase3_evidence_collector import (
    SecurityPhase3EvidenceCollector,
)


class SecurityPhase3IntegrityFreshness:
    SOURCES = SecurityPhase3EvidenceCollector.SOURCES

    def __init__(self, data_dir=None):
        self.data_dir = (
            Path(data_dir)
            if data_dir is not None
            else Path(__file__).with_name("data")
        )

    @staticmethod
    def timestamp_field(key):
        return isinstance(key, str) and (
            key.endswith("_at")
            or key.endswith("_timestamp")
            or key == "timestamp"
        )

    @staticmethod
    def parse_timestamp(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("invalid timestamp value")
        date = datetime.fromisoformat(
            value.strip().replace("Z", "+00:00")
        )
        if date.tzinfo is None or date.utcoffset() is None:
            raise ValueError("timezone missing")
        return date.astimezone(timezone.utc)

    def assess(
        self,
        *,
        trusted_fingerprints=None,
        freshness_policy=None,
        now=None,
    ):
        if freshness_policy is not None:
            raise ValueError(
                "Freshness policy approval and provenance not implemented"
            )

        observed_now = (
            datetime.now(timezone.utc)
            if now is None else now
        )
        if (
            not isinstance(observed_now, datetime)
            or observed_now.tzinfo is None
            or observed_now.utcoffset() is None
        ):
            raise ValueError("Assessment clock must be timezone-aware")

        observed_now = observed_now.astimezone(timezone.utc)

        results = []

        for component_id, filename, collection in self.SOURCES:
            path = self.data_dir / filename

            item = {
                "component_id": component_id,
                "source_reference": filename,
                "record_count": None,
                "sha256": None,
                "integrity_state": "source-evidence-missing",
                "freshness_state": "unknown-no-approved-policy",
                "timestamp_fields": [],
                "timestamp_values_checked": 0,
                "timestamp_findings": [],
                "record_timestamps_present": False,
                "trusted_integrity_verified": False,
                "freshness_verified": False,
                "certification_granted": False,
            }

            try:
                raw = path.read_bytes()
            except OSError:
                results.append(item)
                continue

            digest = hashlib.sha256(raw).hexdigest()
            item["sha256"] = digest
            item["integrity_state"] = "fingerprinted-unattested"

            if trusted_fingerprints is not None:
                expected_digest = trusted_fingerprints.get(filename)
                if expected_digest is None:
                    item["integrity_state"] = (
                        "trusted-baseline-missing"
                    )
                elif expected_digest != digest:
                    item["integrity_state"] = (
                        "fingerprint-baseline-mismatch"
                    )
                else:
                    # Baseline equality is not independent attestation.
                    item["integrity_state"] = (
                        "baseline-match-unattested"
                    )

            try:
                payload = json.loads(raw.decode("utf-8-sig"))
            except (UnicodeError, ValueError):
                item["integrity_state"] = "invalid-json"
                results.append(item)
                continue

            if not isinstance(payload, dict):
                item["integrity_state"] = "invalid-root"
                results.append(item)
                continue

            records = payload.get(collection)
            valid = (
                payload.get("architecture_id")
                    == "platform-security-architecture"
                and payload.get("component_id") == component_id
                and payload.get("schema_version") == "1.0.0"
                and isinstance(records, dict)
            )

            if not valid:
                item["integrity_state"] = (
                    "source-identity-or-schema-invalid"
                )
                results.append(item)
                continue

            item["record_count"] = len(records)
            fields = set()
            findings = []
            parsed_count = 0

            def inspect_object(obj, label):
                nonlocal parsed_count

                if not isinstance(obj, dict):
                    return

                parsed = {}

                for key, value in obj.items():
                    if not self.timestamp_field(key):
                        continue

                    fields.add(key)

                    if value is None:
                        continue

                    try:
                        date = self.parse_timestamp(value)
                        parsed[key] = date
                        parsed_count += 1

                        if date > observed_now:
                            findings.append(
                                "future-timestamp:" + label + ":" + key
                            )
                    except (ValueError, TypeError, OverflowError):
                        findings.append(
                            "invalid-timestamp:" + label + ":" + key
                        )

                if (
                    "first_seen_at" in parsed
                    and "last_seen_at" in parsed
                    and parsed["first_seen_at"] > parsed["last_seen_at"]
                ):
                    findings.append(
                        "reversed-seen-chronology:" + label
                    )

            inspect_object(payload, "store")

            for record_id, record in records.items():
                if not isinstance(record, dict):
                    findings.append("invalid-record-object")
                    continue

                record_label = "record"
                inspect_object(record, record_label)

            if component_id == "3.1.18":
                inspect_object(
                    payload.get("latest_snapshot"), "snapshot"
                )
                inspect_object(
                    payload.get("latest_run"), "run"
                )

            item["timestamp_fields"] = sorted(fields)
            item["timestamp_values_checked"] = parsed_count
            item["record_timestamps_present"] = bool(
                any(
                    self.timestamp_field(key)
                    for record in records.values()
                    if isinstance(record, dict)
                    for key in record
                )
            )
            item["timestamp_findings"] = findings

            if findings:
                item["freshness_state"] = (
                    "timestamp-evidence-invalid"
                )
            else:
                item["freshness_state"] = (
                    "unknown-no-approved-policy"
                )

            results.append(item)

        return {
            "architecture_id": "platform-security-architecture",
            "scope": "PSA-3.1.1-through-3.1.19",
            "components": results,
            "trusted_integrity_attestation": False,
            "freshness_policy_approved": False,
            "certification_decision": "assessment-incomplete",
            "production_security_certification": False,
            "source_records_modified": False,
        }

"""Read-only PSA Phase 3 structural evidence collector.

Collection does not constitute security certification.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from backend.server.architecture_registry.security_phase3_dependency_verifier import (
    verify_dependency_inventory,
)
from backend.server.architecture_registry.security_phase3_remediation_verifier import (
    verify_remediation_qualification,
)


class SecurityPhase3EvidenceCollector:
    ARCHITECTURE_ID = "platform-security-architecture"

    SOURCES = (
        ("3.1.1", "security_hardware_assets.json", "assets"),
        ("3.1.2", "security_software_assets.json", "assets"),
        ("3.1.3", "security_cloud_resources.json", "resources"),
        ("3.1.4", "security_applications.json", "applications"),
        ("3.1.5", "security_services.json", "services"),
        ("3.1.6", "security_apis.json", "apis"),
        ("3.1.7", "security_data_assets.json", "data_assets"),
        ("3.1.8", "security_identities.json", "identities"),
        ("3.1.9", "security_domains.json", "domains"),
        ("3.1.10", "security_certificates.json", "certificates"),
        ("3.1.11", "security_third_party_integrations.json", "integrations"),
        ("3.1.12", "security_open_source_components.json", "components"),
        ("3.1.13", "security_internet_exposed_assets.json", "observations"),
        ("3.1.14", "security_shadow_infrastructure.json", "findings"),
        ("3.1.15", "security_shadow_apis.json", "findings"),
        ("3.1.16", "security_asset_ownership.json", "assignments"),
        ("3.1.17", "security_asset_criticality.json", "classifications"),
        ("3.1.18", "security_attack_surface_monitoring.json", "events"),
        ("3.1.19", "security_unauthorized_asset_removal.json", "cases"),
    )

    def __init__(
        self,
        data_dir=None,
        project_root=None,
        registry_path=None,
    ):
        self.data_dir = (
            Path(data_dir)
            if data_dir is not None
            else Path(__file__).with_name("data")
        )
        self.project_root = (
            Path(project_root)
            if project_root is not None
            else Path(__file__).resolve().parents[3]
        )
        self.registry_path = (
            Path(registry_path)
            if registry_path is not None
            else Path(__file__).with_name("architecture_registry.json")
        )

    def collect(self):
        results = []

        for component_id, filename, collection in self.SOURCES:
            path = self.data_dir / filename

            result = {
                "component_id": component_id,
                "source_reference": filename,
                "collection": collection,
                "record_count": None,
                "sha256": None,
                "evidence_state": "source-evidence-missing",
                "reason": "source-store-unavailable",
                "operational_evidence_verified": False,
                "production_security_certification": False,
            }

            try:
                raw = path.read_bytes()
            except OSError:
                results.append(result)
                continue

            result["sha256"] = hashlib.sha256(raw).hexdigest()

            try:
                payload = json.loads(raw.decode("utf-8-sig"))
            except (UnicodeError, ValueError):
                result["evidence_state"] = "evidence-inconsistent"
                result["reason"] = "invalid-json"
                results.append(result)
                continue

            if not isinstance(payload, dict):
                result["evidence_state"] = "evidence-inconsistent"
                result["reason"] = "invalid-root"
                results.append(result)
                continue

            records = payload.get(collection)

            if not (
                payload.get("architecture_id") == self.ARCHITECTURE_ID
                and payload.get("component_id") == component_id
                and payload.get("schema_version") == "1.0.0"
                and isinstance(records, dict)
            ):
                result["evidence_state"] = "evidence-inconsistent"
                result["reason"] = "schema-or-identity-mismatch"
                results.append(result)
                continue

            result["record_count"] = len(records)
            result["evidence_state"] = (
                "structure-verified-operation-unverified"
            )
            result["reason"] = "source-structure-only"

            if component_id == "3.1.12":
                verification = verify_dependency_inventory(
                    self.project_root,
                    path,
                )

                result["dependency_verification"] = verification

                if verification["verified"] is True:
                    result["reason"] = (
                        "scoped-manifest-consistency-verified"
                    )
                elif verification["reason"].startswith(
                    "verification-error-FileNotFoundError"
                ):
                    result["evidence_state"] = (
                        "source-evidence-missing"
                    )
                    result["reason"] = (
                        "authoritative-dependency-source-missing"
                    )
                else:
                    result["evidence_state"] = (
                        "evidence-inconsistent"
                    )
                    result["reason"] = (
                        "dependency-verification-failed"
                    )

                # Manifest consistency does not prove full
                # operational inventory coverage or freshness.
                result["operational_evidence_verified"] = False

            if component_id == "3.1.18":
                snapshot = payload.get("latest_snapshot")
                latest_run = payload.get("latest_run")

                if not (
                    isinstance(snapshot, dict)
                    and isinstance(snapshot.get("initialized"), bool)
                    and isinstance(snapshot.get("sources"), dict)
                    and (
                        latest_run is None
                        or isinstance(latest_run, dict)
                    )
                ):
                    result["evidence_state"] = "evidence-inconsistent"
                    result["reason"] = "invalid-monitoring-schema"
                else:
                    result["evidence_state"] = (
                        "execution-evidence-unverified"
                    )

                    if not snapshot["initialized"] and latest_run is None:
                        result["reason"] = "no-completed-monitoring-run"

                    elif not snapshot["initialized"] or latest_run is None:
                        result["evidence_state"] = "evidence-inconsistent"
                        result["reason"] = "monitoring-lifecycle-contradiction"

                    else:
                        required = (
                            "run_id", "run_status", "baseline",
                            "observed_at", "source_counts",
                            "source_errors", "added_count",
                            "changed_count", "removed_count",
                            "event_count",
                        )

                        valid = all(
                            key in latest_run for key in required
                        )

                        status = latest_run.get("run_status")
                        errors = latest_run.get("source_errors")
                        counts = latest_run.get("source_counts")

                        valid = valid and (
                            status in ("complete", "incomplete")
                            and isinstance(latest_run.get("run_id"), str)
                            and bool(latest_run["run_id"].strip())
                            and type(latest_run.get("baseline")) is bool
                            and isinstance(errors, list)
                            and isinstance(counts, dict)
                        )

                        if valid:
                            numeric = (
                                "added_count", "changed_count",
                                "removed_count", "event_count",
                            )
                            valid = all(
                                type(latest_run[key]) is int
                                and latest_run[key] >= 0
                                for key in numeric
                            )

                        if valid:
                            valid = latest_run["event_count"] == sum(
                                latest_run[key] for key in (
                                    "added_count",
                                    "changed_count",
                                    "removed_count",
                                )
                            )

                        if valid:
                            valid = all(
                                count is None
                                or (
                                    type(count) is int
                                    and count >= 0
                                )
                                for count in counts.values()
                            )

                        if valid:
                            try:
                                observed = datetime.fromisoformat(
                                    latest_run["observed_at"].replace(
                                        "Z", "+00:00"
                                    )
                                )
                                valid = (
                                    observed.tzinfo is not None
                                    and observed.utcoffset() is not None
                                    and snapshot.get("observed_at")
                                        == latest_run["observed_at"]
                                )
                            except (AttributeError, ValueError, TypeError):
                                valid = False

                        if valid:
                            valid = (
                                (status == "complete" and not errors)
                                or (status == "incomplete" and bool(errors))
                            )

                        if not valid:
                            result["evidence_state"] = (
                                "evidence-inconsistent"
                            )
                            result["reason"] = (
                                "invalid-monitoring-run-contract"
                            )
                        elif status == "incomplete":
                            result["reason"] = (
                                "monitoring-run-incomplete"
                            )
                        else:
                            result["reason"] = (
                                "completed-run-source-coverage-unverified"
                            )

            if component_id == "3.1.19":
                if (
                    payload.get("execution_policy")
                    != "governance-only-no-destructive-execution"
                    or payload.get("authorization_policy")
                    != "external-verification-required"
                ):
                    result["evidence_state"] = "evidence-inconsistent"
                    result["reason"] = "remediation-safety-boundary"
                else:
                    verification = verify_remediation_qualification(
                        self.registry_path,
                        path,
                    )
                    result["remediation_verification"] = verification

                    if verification["verified"] is True:
                        result["evidence_state"] = (
                            "qualified-scope-verified"
                        )
                        result["reason"] = (
                            "governance-only-qualification-consistent"
                        )
                    elif verification["reason"].startswith(
                        "verification-error-FileNotFoundError"
                    ):
                        result["evidence_state"] = (
                            "source-evidence-missing"
                        )
                        result["reason"] = (
                            "remediation-certification-source-missing"
                        )
                    elif verification["reason"] == (
                        "case-history-verification-required"
                    ):
                        result["evidence_state"] = (
                            "structure-verified-operation-unverified"
                        )
                        result["reason"] = (
                            "remediation-case-history-unverified"
                        )
                    else:
                        result["evidence_state"] = (
                            "evidence-inconsistent"
                        )
                        result["reason"] = (
                            "remediation-qualification-invalid"
                        )

                result["operational_evidence_verified"] = False
                result["production_security_certification"] = False

            results.append(result)

        # Import at collection time to avoid a module import cycle.
        from backend.server.architecture_registry.security_phase3_integrity_freshness import (
            SecurityPhase3IntegrityFreshness,
        )

        integrity_freshness_assessment = (
            SecurityPhase3IntegrityFreshness(
                data_dir=self.data_dir
            ).assess()
        )

        checked = integrity_freshness_assessment["components"]
        lookup = {
            item["component_id"]: item
            for item in checked
        }

        if len(checked) != len(self.SOURCES) or len(lookup) != len(checked):
            raise ValueError("Integrity evidence coverage mismatch")

        for result in results:
            corroboration = lookup.get(result["component_id"])

            if corroboration is None:
                result["evidence_state"] = "source-evidence-missing"
                result["reason"] = "integrity-assessment-missing"
                result["operational_evidence_verified"] = False
                result["production_security_certification"] = False
                continue

            result["integrity_freshness"] = {
                "integrity_state": corroboration["integrity_state"],
                "freshness_state": corroboration["freshness_state"],
                "timestamp_values_checked":
                    corroboration["timestamp_values_checked"],
                "timestamp_findings":
                    corroboration["timestamp_findings"],
                "trusted_integrity_verified":
                    corroboration["trusted_integrity_verified"],
                "freshness_verified":
                    corroboration["freshness_verified"],
            }

            if (
                corroboration["source_reference"]
                != result["source_reference"]
            ):
                result["evidence_state"] = "evidence-inconsistent"
                result["reason"] = "integrity-source-identity-mismatch"

            elif corroboration["sha256"] != result["sha256"]:
                result["evidence_state"] = "evidence-inconsistent"
                result["reason"] = "source-changed-during-assessment"

            elif corroboration["integrity_state"] == (
                "source-evidence-missing"
            ):
                result["evidence_state"] = "source-evidence-missing"
                result["reason"] = "integrity-source-missing"

            elif corroboration["integrity_state"] != (
                "fingerprinted-unattested"
            ):
                result["evidence_state"] = "evidence-inconsistent"
                result["reason"] = "integrity-source-invalid"

            elif corroboration["freshness_state"] == (
                "timestamp-evidence-invalid"
            ):
                result["evidence_state"] = "evidence-stale-or-unknown"
                result["reason"] = "timestamp-evidence-invalid"

            # Valid timestamps and matching local hashes do not
            # establish trusted integrity, freshness, or operations.
            result["operational_evidence_verified"] = False
            result["production_security_certification"] = False

        return {
            "architecture_id": self.ARCHITECTURE_ID,
            "scope": "PSA-3.1.1-through-3.1.19",
            "evidence": results,
            "certification_decision": "assessment-incomplete",
            "production_security_certification": False,
            "source_records_modified": False,
        }

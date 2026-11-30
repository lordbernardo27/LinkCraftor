"""Read-only verification of PSA 3.1.19 qualification metadata."""

import json
from datetime import datetime, timezone
from pathlib import Path


REQUIRED_LIMITATIONS = frozenset({
    "no-operational-asset-deletion",
    "no-independent-execution-authorization",
    "authenticated-principal-enforcement-deferred",
    "cryptographic-audit-integrity-deferred",
    "production-deployment-not-certified",
})


def verify_remediation_qualification(registry_path, store_path):
    result = {
        "component_id": "3.1.19",
        "verified": False,
        "qualification_scope": None,
        "limitations": [],
        "case_count": None,
        "case_evidence_verified": False,
        "operational_execution_authorized": False,
        "production_security_certification": False,
        "reason": "qualification-unverified",
    }

    try:
        registry = json.loads(
            Path(registry_path).read_text(encoding="utf-8-sig")
        )
        store = json.loads(
            Path(store_path).read_text(encoding="utf-8-sig")
        )

        architecture = registry["architectures"][
            "platform-security-architecture"
        ]

        components = architecture["components"]

        matches = [
            item for item in components
            if isinstance(item, dict)
            and item.get("component_id") == "3.1.19"
        ]

        if len(matches) != 1:
            result["reason"] = "registration-missing-or-duplicated"
            return result

        component = matches[0]
        limitations = component.get("certification_limitations")

        if not isinstance(limitations, list):
            result["reason"] = "invalid-certification-limitations"
            return result

        if (
            len(limitations) != len(REQUIRED_LIMITATIONS)
            or set(limitations) != REQUIRED_LIMITATIONS
        ):
            result["reason"] = "qualification-limitations-mismatch"
            return result

        result["limitations"] = sorted(limitations)

        certified_at = component.get("certified_at")

        if not isinstance(certified_at, str):
            result["reason"] = "certification-timestamp-missing"
            return result

        try:
            date = datetime.fromisoformat(
                certified_at.replace("Z", "+00:00")
            )
        except ValueError:
            result["reason"] = "certification-timestamp-invalid"
            return result

        if (
            date.tzinfo is None
            or date.utcoffset() is None
            or date.astimezone(timezone.utc)
                > datetime.now(timezone.utc)
        ):
            result["reason"] = "certification-timestamp-invalid"
            return result

        cases = store.get("cases")

        if not isinstance(cases, dict):
            result["reason"] = "remediation-cases-invalid"
            return result

        result["case_count"] = len(cases)

        correct = (
            architecture.get("certification_state")
                == "phase-2-risk-threat-certified"
            and architecture.get("integration_state")
                == "phase-3-asset-attack-surface-in-progress"
            and component.get("integration_state")
                == "qualified-certified-governance-only"
            and component.get("certification_scope")
                == "non-destructive-investigation-and-governance"
            and component.get("certification_result")
                == "18-of-18-final-regression-pass"
            and store.get("architecture_id")
                == "platform-security-architecture"
            and store.get("component_id") == "3.1.19"
            and store.get("schema_version") == "1.0.0"
            and store.get("execution_policy")
                == "governance-only-no-destructive-execution"
            and store.get("authorization_policy")
                == "external-verification-required"
        )

        if not correct:
            result["reason"] = "qualification-contract-mismatch"
            return result

        result["qualification_scope"] = (
            "non-destructive-investigation-and-governance"
        )

        if cases:
            result["reason"] = "case-history-verification-required"
            return result

        result["verified"] = True
        result["reason"] = "qualified-metadata-consistent"
        return result

    except (OSError, ValueError, TypeError, KeyError) as exc:
        result["reason"] = (
            "verification-error-" + type(exc).__name__
        )
        return result

from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import sys

assert sys.flags.optimize == 0

root = Path.cwd().resolve()
reports = root / "certification_reports/phase12"

front = root / "frontend/public/assets/js/app.js"
back = root / "backend/server/routes/workspace_autosave.py"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

checks = []

def check(name, condition):
    assert condition, name
    checks.append(name)
    print("[PASS]", name, flush=True)

print("=" * 72)
print("12.11B - FINAL BROWSER ROUNDTRIP INTEGRATION GATE")
print("=" * 72)

# ============================================================
# 1. RECONCILE BROWSER QUALIFICATION EVIDENCE
# ============================================================

qpath = reports / (
    "PHASE12_11B_BROWSER_ROUNDTRIP_"
    "20261216_190808_766044.json"
)

qraw = qpath.read_bytes()
q = load(qpath)

check(
    "Complete browser roundtrip qualification: 19/19",
    q["status"] == "PASS_EXTENDED_BROWSER_ROUNDTRIP"
    and q["expected_checks"] == 19
    and q["checks_executed"] == 19
    and q["checks_passed"] == 19
    and q["checks_failed"] == 0
    and q["qualification_complete"] is True
    and len(q["checks"]) == 19
    and all(
        item["status"] == "PASS"
        for item in q["checks"]
    )
)

groups = {
    "NATIVE_PREVIEW": 4,
    "BROWSER_ROUNDTRIP": 10,
    "DISK_PROTECTION": 5
}

check(
    "All three qualification groups reconciled",
    all(
        sum(
            item["group"] == group
            for item in q["checks"]
        ) == count
        for group, count in groups.items()
    )
)

check(
    "All ten browser roundtrip scenarios verified",
    {
        item["name"].split(" ", 1)[0]
        for item in q["checks"]
        if item["group"] == "BROWSER_ROUNDTRIP"
    } == {
        "B" + str(i).zfill(2)
        for i in range(1, 11)
    }
)

check(
    "Actual Editor and native backend evidence verified",
    q["browser_result"]["status"] == "PASS"
    and not q["browser_result"].get("errors", [])
    and q["actual_editor_browser_tested"] is True
    and q["native_backend_tested"] is True
    and q["synthetic_rich_editor_state_tested"] is True
)

# ============================================================
# 2. RECONCILE NATIVE PERSISTENCE INTEGRATION GATE
# ============================================================

gate_path = reports / (
    "PHASE12_11A_FINAL_INTEGRATION_GATE_"
    "20261216_190415_149921.json"
)

gate_raw = gate_path.read_bytes()
gate = load(gate_path)

check(
    "Batch A integration lineage verified",
    q["previous_gate"] == gate_path.name
    and sha(gate_raw) == q["previous_gate_sha256"]
    and gate["phase12_11A_integration_gate_passed"] is True
)

check(
    "P05 correction and installed schema verified",
    gate["p05_document_field_correction_qualified"] is True
    and gate["document_extension_persistence_qualified"] is True
    and gate["document_code_persistence_qualified"] is True
    and gate["backend_candidate_installed"] is True
    and gate["installed_source_matches_qualified_candidate"] is True
)

check(
    "Previous installation journal committed",
    load(
        Path(gate["installation_journal"])
    )["state"] == "COMMITTED_LOCAL"
)

check(
    "Cumulative successful checks reconciled: 1202",
    gate["cumulative_successful_checks"] == 1183
    and q["previous_successful_checks"] == 1183
    and 1183 + q["checks_passed"] == 1202
)

# ============================================================
# 3. VERIFY EXACT EXECUTED BROWSER HARNESS
# ============================================================

harness = reports / "testing_harnesses" / (
    "phase12_11B_browser_roundtrip_"
    "20261216_190759_541842.py"
)

harness_raw = harness.read_bytes()

check(
    "Exact executed browser harness verified",
    sha(harness_raw) ==
        "d3bb920951d03d0869d5805f5feb34123"
        "81878726f5f63c28b9b1444f53bee70"
)

# ============================================================
# 4. VERIFY INSTALLED APPLICATION BASELINE
# ============================================================

protected = gate["protected_files"]

check(
    "Protected application baseline reconciled",
    protected == q["protected_files"]
)

def verify_protected():
    for relative, expected in protected.items():

        path = (root / relative).resolve()

        assert path.is_relative_to(root), relative
        assert path.is_file(), relative

        assert sha(path.read_bytes()) == expected, (
            "Protected source changed: " + relative
        )

verify_protected()

check(
    "All protected application files verified",
    True
)

check(
    "Exact browser-qualified frontend remains installed",
    sha(front.read_bytes()) ==
        q["installed_frontend_sha256"] ==
        gate["frontend_sha256"]
)

check(
    "Exact browser-qualified backend remains installed",
    sha(back.read_bytes()) ==
        q["installed_backend_sha256"] ==
        gate["backend_sha256"] ==
        "1812678a4c9449ea118a0a9018161d4c6"
        "e541bd36ea562a4c418c7904bb78630"
)

check(
    "Qualification boundaries preserved",
    q["application_files_modified"] == 0
    and q["customer_data_modified"] is False
    and q["phase12_11B_integration_gate_passed"] is False
    and q["phase12_11_integration_gate_passed"] is False
    and q["production_activation"] is False
)

# ============================================================
# 5. FINAL BROWSER ROUNDTRIP CERTIFICATION
# ============================================================

assert len(checks) == 14

verify_protected()

assert qpath.read_bytes() == qraw
assert gate_path.read_bytes() == gate_raw
assert harness.read_bytes() == harness_raw

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

report_path = reports / (
    "PHASE12_11B_FINAL_INTEGRATION_GATE_" +
    stamp + ".json"
)

record = {
    "phase": "12.11B",
    "status": "PASS_PHASE12_11B_BROWSER_ROUNDTRIP_GATE",

    "qualification_report": qpath.name,
    "qualification_report_sha256": sha(qraw),

    "previous_gate": gate_path.name,
    "previous_gate_sha256": sha(gate_raw),

    "harness_path": str(harness),
    "harness_sha256": sha(harness_raw),

    "previous_successful_checks": 1202,
    "browser_qualification_checks_passed": 19,
    "final_integration_checks_passed": len(checks),
    "cumulative_successful_checks": 1202 + len(checks),

    "complete_supported_document_fields_roundtrip_qualified": True,
    "nested_metadata_roundtrip_qualified": True,
    "document_extension_roundtrip_qualified": True,
    "document_code_roundtrip_qualified": True,
    "last_engine_run_roundtrip_qualified": True,
    "accepted_links_roundtrip_qualified": True,
    "rejected_links_roundtrip_qualified": True,
    "manual_links_roundtrip_qualified": True,
    "decisions_roundtrip_qualified": True,

    "independent_document_updates_qualified": True,
    "untouched_document_preservation_qualified": True,
    "session_isolation_qualified": True,
    "workspace_isolation_qualified": True,
    "intentional_state_clearing_qualified": True,
    "cleared_state_resurrection_prevention_qualified": True,
    "post_logout_restoration_qualified": True,

    "actual_editor_browser_tested": True,
    "native_backend_tested": True,
    "synthetic_rich_editor_state_tested": True,

    "actual_link_decision_ui_creation_tested": False,
    "browser_crash_recovery_qualified": False,
    "actual_network_interruption_qualified": False,
    "production_deployment_certified": False,

    "corrections_required_in_tested_scope": False,
    "actual_browser_rerun_during_final_gate": False,

    "frontend_sha256": sha(front.read_bytes()),
    "backend_sha256": sha(back.read_bytes()),

    "protected_files": protected,
    "checks": checks,

    "application_files_modified": 0,
    "customer_data_modified": False,

    "phase12_11B_integration_gate_passed": True,
    "phase12_11B_scoped_browser_certification_complete": True,

    "phase12_11_integration_gate_passed": False,
    "production_activation": False
}

created = False

try:

    with report_path.open("x", encoding="utf-8") as handle:

        created = True

        json.dump(
            record,
            handle,
            indent=2,
            ensure_ascii=True
        )

        handle.flush()
        os.fsync(handle.fileno())

    assert load(report_path) == record

    verify_protected()

    assert qpath.read_bytes() == qraw
    assert gate_path.read_bytes() == gate_raw
    assert harness.read_bytes() == harness_raw

except BaseException:

    if created:
        report_path.unlink(missing_ok=True)

    raise

print()
print("=" * 72)
print("12.11B FINAL INTEGRATION GATE: PASS")
print("=" * 72)
print("Complete supported document roundtrip: QUALIFIED")
print("Nested metadata roundtrip: QUALIFIED")
print("Retained engine-state roundtrip: QUALIFIED")
print("Decision roundtrip: QUALIFIED")
print("Session and workspace isolation: QUALIFIED")
print("Cleared-state protection: QUALIFIED")
print("Post-logout restoration: QUALIFIED")
print("Previous successful checks: 1202")
print("Final integration checks:", len(checks))
print("Cumulative successful checks:", 1202 + len(checks))
print("Application files modified: 0")
print("Protected files: UNCHANGED")
print("12.11B: SCOPED BROWSER CERTIFICATION COMPLETE")
print("12.11C: READY")
print("PRODUCTION ACTIVATION: NO-GO")
print("REPORT:", report_path)
print("=" * 72)
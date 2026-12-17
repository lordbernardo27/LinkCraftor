from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import sys
import os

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
print("12.10 - FINAL RESTORATION INTEGRATION GATE")
print("=" * 72)

# ============================================================
# 1. RECONCILE RESTORATION QUALIFICATION
# ============================================================

qpath = reports / (
    "PHASE12_10_RESTORATION_ASSESSMENT_"
    "20261216_180057_831704.json"
)

qraw = qpath.read_bytes()
q = load(qpath)

check(
    "Complete restoration qualification: 23/23",
    q["status"] == "PASS_RESTORATION_ASSESSMENT"
    and q["expected_checks"] == 23
    and q["checks_executed"] == 23
    and q["checks_passed"] == 23
    and q["checks_failed"] == 0
    and q["qualification_complete"] is True
    and len(q["checks"]) == 23
    and all(x["status"] == "PASS" for x in q["checks"])
)

groups = {
    "NATIVE_PREVIEW": 4,
    "BROWSER_RESTORATION": 14,
    "DISK_PROTECTION": 5
}

check(
    "All three qualification groups verified",
    all(
        sum(
            x["group"] == group for x in q["checks"]
        ) == count
        for group, count in groups.items()
    )
)

check(
    "All fourteen restoration scenarios verified",
    {
        x["name"].split(" ", 1)[0]
        for x in q["checks"]
        if x["group"] == "BROWSER_RESTORATION"
    } == {
        "R" + str(i).zfill(2)
        for i in range(1, 15)
    }
)

check(
    "Actual Editor and native backend evidence verified",
    q["browser_result"]["status"] == "PASS"
    and not q["browser_result"].get("errors", [])
    and q["actual_editor_browser_tested"] is True
    and q["native_backend_tested"] is True
)

# ============================================================
# 2. RECONCILE PREVIOUS INTEGRATION GATE
# ============================================================

gate_path = reports / q["previous_gate"]

check(
    "Phase 12.9 integration lineage verified",
    gate_path.name ==
        "PHASE12_9_FINAL_INTEGRATION_GATE_20261216_163200_568182.json"
    and sha(gate_path.read_bytes()) ==
        q["previous_gate_sha256"]
)

gate = load(gate_path)

check(
    "Previous successful checks reconciled: 1127",
    gate["phase12_9_integration_gate_passed"] is True
    and gate["cumulative_successful_checks"] == 1104
    and q["previous_successful_checks"] == 1104
    and 1104 + q["checks_passed"] == 1127
)

check(
    "Previous installation journal committed",
    load(Path(gate["installation_journal"]))[
        "state"
    ] == "COMMITTED_LOCAL"
)

# ============================================================
# 3. VERIFY EXECUTED RESTORATION HARNESS
# ============================================================

harness = reports / "restoration_harnesses" / (
    "phase12_10_restoration_assessment_"
    "20261216_180043_456211.py"
)

harness_raw = harness.read_bytes()

check(
    "Exact executed restoration harness verified",
    sha(harness_raw) ==
        "f7f8f4db2104b459e1696306ef567a2df"
        "9a11a6e997b9fa05d2bfb0cca4b9f7c"
)

# ============================================================
# 4. VERIFY INSTALLED APPLICATION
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
    "All installed protected application files verified",
    True
)

check(
    "Actual qualified frontend and backend remain installed",
    sha(front.read_bytes()) ==
        q["installed_frontend_sha256"] ==
        gate["frontend_sha256"]
    and sha(back.read_bytes()) ==
        q["installed_backend_sha256"] ==
        gate["backend_sha256"]
)

check(
    "Qualification and production boundaries preserved",
    q["application_files_modified"] == 0
    and q["customer_data_modified"] is False
    and q["phase12_10_integration_gate_passed"] is False
    and q["production_activation"] is False
)

# ============================================================
# 5. CREATE FINAL RESTORATION CERTIFICATION
# ============================================================

assert len(checks) == 12

verify_protected()

assert qpath.read_bytes() == qraw
assert harness.read_bytes() == harness_raw

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

report_path = reports / (
    "PHASE12_10_FINAL_INTEGRATION_GATE_" +
    stamp + ".json"
)

record = {
    "phase": "12.10",
    "status": "PASS_PHASE12_10_SCOPED_LOCAL_RESTORATION_GATE",

    "qualification_report": qpath.name,
    "qualification_report_sha256": sha(qraw),

    "previous_gate": gate_path.name,
    "previous_gate_sha256": sha(gate_path.read_bytes()),

    "harness_path": str(harness),
    "harness_sha256": sha(harness_raw),

    "previous_successful_checks": 1127,
    "restoration_qualification_checks_passed": 23,
    "final_integration_checks_passed": len(checks),
    "cumulative_successful_checks": 1127 + len(checks),

    "multi_document_restoration_qualified": True,
    "document_identity_and_order_qualified": True,
    "article_edit_restoration_qualified": True,
    "active_document_restoration_qualified": True,
    "duplicate_restoration_prevention_qualified": True,
    "session_isolation_qualified": True,
    "workspace_isolation_qualified": True,
    "pending_changes_before_replacement_qualified": True,
    "malformed_restoration_protection_qualified": True,
    "restored_revision_continuity_qualified": True,
    "post_logout_restoration_qualified": True,
    "post_restoration_manual_save_qualified": True,

    "existing_restoration_architecture_preserved": True,
    "restoration_corrections_required_in_tested_scope": False,
    "actual_browser_qualification_completed": True,

    "frontend_sha256": sha(front.read_bytes()),
    "backend_sha256": sha(back.read_bytes()),

    "protected_files": protected,
    "checks": checks,

    "application_files_modified": 0,
    "customer_data_modified": False,

    "complete_arbitrary_document_metadata_qualified": False,
    "all_engine_specific_state_restoration_qualified": False,
    "unacknowledged_browser_crash_recovery_qualified": False,
    "distributed_storage_qualified": False,
    "production_deployment_certified": False,

    "phase12_10_integration_gate_passed": True,
    "phase12_10_scoped_local_certification_complete": True,
    "production_activation": False
}

try:

    with report_path.open(
        "x", encoding="utf-8"
    ) as handle:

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

except BaseException:

    report_path.unlink(missing_ok=True)
    raise

print()
print("=" * 72)
print("12.10 FINAL RESTORATION INTEGRATION GATE: PASS")
print("=" * 72)
print("Restoration architecture: QUALIFIED")
print("Existing autosave architecture: PRESERVED")
print("Corrections required in tested scope: NONE")
print("Previous successful checks: 1127")
print("Final integration checks:", len(checks))
print("Cumulative successful checks:", 1127 + len(checks))
print("Application files modified: 0")
print("Protected files: UNCHANGED")
print("PHASE 12.10: SCOPED LOCAL CERTIFICATION COMPLETE")
print("PHASE 12.11: READY")
print("PRODUCTION ACTIVATION: NO-GO")
print("REPORT:", report_path)
print("=" * 72)
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import sys
import uuid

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

def atomic_write(path, raw):
    temp = path.with_name(
        path.name + "." + uuid.uuid4().hex + ".tmp"
    )

    try:
        with temp.open("xb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())

        assert temp.read_bytes() == raw
        os.replace(temp, path)
        assert path.read_bytes() == raw
    finally:
        temp.unlink(missing_ok=True)

def write_json(path, value):
    atomic_write(
        path,
        json.dumps(value, indent=2).encode("utf-8")
    )
    assert load(path) == value

print("=" * 72)
print("12.8 - FINAL INSTALLATION AND INTEGRATION GATE")
print("=" * 72)

# 1. Reconcile successful qualification.

qpath = reports / (
    "PHASE12_8_BROWSER_QUALIFICATION_"
    "20261215_234105_038884.json"
)

q = load(qpath)

check(
    "Complete browser qualification: 16/16",
    q["status"] == "PASS_LOGOUT_MANUAL_SAVE_CANDIDATE"
    and q["expected_checks"] == 16
    and q["checks_executed"] == 16
    and q["checks_passed"] == 16
    and len(q["checks"]) == 16
    and all(x["status"] == "PASS" for x in q["checks"])
)

expected_groups = {
    "NATIVE_PREVIEW": 4,
    "BROWSER_LOGOUT_MANUAL_SAVE": 7,
    "DISK_PROTECTION": 5
}

check(
    "All qualification groups verified",
    all(
        sum(x["group"] == group for x in q["checks"]) == count
        for group, count in expected_groups.items()
    )
)

check(
    "All seven actual browser scenarios verified",
    {
        x["name"].split(" ", 1)[0]
        for x in q["checks"]
        if x["group"] == "BROWSER_LOGOUT_MANUAL_SAVE"
    } == {"M" + str(i).zfill(2) for i in range(1, 8)}
    and q["browser_result"]["status"] == "PASS"
)

assessment_path = reports / q["assessment_report"]

check(
    "Functional assessment lineage verified",
    sha(assessment_path.read_bytes()) ==
        q["assessment_report_sha256"]
)

assessment = load(assessment_path)

check(
    "Previous functional assessment: 12/12",
    assessment["status"] == "PASS_LOGOUT_FLUSH_CONTRACTS"
    and assessment["checks_passed"] == 12
    and assessment["checks_failed"] == 0
)

gate_path = reports / q["previous_gate"]

check(
    "Phase 12.7 integration lineage verified",
    sha(gate_path.read_bytes()) == q["previous_gate_sha256"]
)

gate = load(gate_path)

check(
    "Previous successful checks reconciled: 1032",
    gate["phase12_7_integration_gate_passed"] is True
    and gate["cumulative_successful_checks"] == 1004
    and q["previous_successful_checks"] == 1016
    and 1004 + 12 + 16 == 1032
)

harness = reports / "logout_harnesses" / (
    "phase12_8_browser_qualification_"
    "20261215_234044_347125.py"
)

harness_raw = harness.read_bytes()

check(
    "Executed browser harness verified",
    sha(harness_raw) ==
        "ea3d8f284ecb557ff14ef529e663ffe68"
        "dd8076a45a86d34db2b7625a09abcf1"
)

check(
    "Qualification boundaries preserved",
    q["frontend_candidate_installed"] is False
    and q["application_files_modified"] == 0
    and q["production_activation"] is False
)

# 2. Verify installed source and exact candidate.

protected = gate["protected_files"]

check(
    "Protected baseline reconciled",
    protected == q["protected_files"]
        == assessment["protected_files"]
)

def verify_protected(skip_front=False):
    for relative, expected in protected.items():
        path = (root / relative).resolve()

        assert path.is_relative_to(root), relative

        if skip_front and path == front.resolve():
            continue

        assert sha(path.read_bytes()) == expected, relative

verify_protected()

check("All protected application files verified", True)

original = front.read_bytes()

check(
    "Installed frontend and backend verified",
    sha(original) == q["installed_frontend_sha256"]
    and sha(back.read_bytes()) == q["installed_backend_sha256"]
)

candidate = Path(q["frontend_candidate_path"]).resolve()

expected_candidate = reports / "logout_candidates" / (
    "app.phase12_8_manual_save_"
    "20261215_234044_347125.candidate"
)

check(
    "Exact qualified candidate located",
    candidate == expected_candidate.resolve()
)

replacement = candidate.read_bytes()

check(
    "Qualified candidate hash verified",
    sha(replacement) == q["frontend_candidate_sha256"]
    and sha(replacement) in harness_raw.decode("utf-8-sig")
)

check(
    "Manual-save addition preserves existing frontend",
    replacement.startswith(original)
    and replacement.count(
        b"// LC_PHASE12_MANUAL_SAVE_V1_BEGIN"
    ) == 1
    and replacement.count(
        b"// LC_PHASE12_MANUAL_SAVE_V1_END"
    ) == 1
)

# 3. Prepare rollback protection.

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup_dir = reports / "logout_backups" / (
    "phase12_8_" + stamp
)

backup_dir.mkdir(parents=True, exist_ok=False)

backup = backup_dir / "app.js.before.bak"

atomic_write(backup, original)

check(
    "Rollback backup verified",
    backup.read_bytes() == original
)

journal_path = backup_dir / "installation_journal.json"

journal = {
    "phase": "12.8",
    "state": "PREPARED",
    "target": str(front),
    "backup": str(backup),
    "original_sha256": sha(original),
    "candidate_sha256": sha(replacement),
    "qualification_report": qpath.name,
    "qualification_report_sha256": sha(qpath.read_bytes()),
    "production_activation": False
}

def journal_state(state):
    journal["state"] = state
    write_json(journal_path, journal)

journal_state("PREPARED")

check("Installation recovery journal prepared", True)

report_path = reports / (
    "PHASE12_8_FINAL_INTEGRATION_GATE_" + stamp + ".json"
)

# 4. Install and verify.

verify_protected()

assert front.read_bytes() == original

try:
    journal_state("INSTALLING")

    atomic_write(front, replacement)

    check(
        "Exact manual-save candidate installed",
        front.read_bytes() == replacement
    )

    journal_state("INSTALLED_TESTING")

    verify_protected(skip_front=True)

    check("All non-target protected files unchanged", True)

    check(
        "Backend transaction recovery remains unchanged",
        sha(back.read_bytes()) == q["installed_backend_sha256"]
    )

    check(
        "Original backup and qualification candidate preserved",
        backup.read_bytes() == original
        and candidate.read_bytes() == replacement
    )

    updated = dict(protected)

    updated[front.relative_to(root).as_posix()] = sha(replacement)

    for relative, expected in updated.items():
        assert sha((root / relative).read_bytes()) == expected

    check("Final installed application baseline verified", True)

    record = {
        "phase": "12.8",
        "status": "PASS_PHASE12_8_SCOPED_LOCAL_LOGOUT_GATE",

        "qualification_report": qpath.name,
        "qualification_report_sha256": sha(qpath.read_bytes()),

        "assessment_report": assessment_path.name,
        "assessment_report_sha256": sha(assessment_path.read_bytes()),

        "previous_gate": gate_path.name,
        "previous_gate_sha256": sha(gate_path.read_bytes()),

        "previous_successful_checks": 1032,
        "functional_checks_passed": 12,
        "browser_qualification_checks_passed": 16,
        "final_integration_checks_passed": len(checks),
        "cumulative_successful_checks": 1032 + len(checks),

        "manual_save_shortcut_qualified": True,
        "conditional_logout_qualified": True,
        "failed_save_logout_protection_qualified": True,
        "duplicate_save_prevention_qualified": True,
        "shared_persistence_authority_qualified": True,

        "frontend_candidate_installed": True,
        "installed_source_matches_qualified_candidate": True,
        "actual_browser_rerun_during_installation": False,

        "frontend_sha256": sha(replacement),
        "backend_sha256": sha(back.read_bytes()),
        "frontend_backup": str(backup),
        "frontend_backup_sha256": sha(original),

        "protected_files": updated,
        "installation_journal": str(journal_path),
        "checks": checks,

        "application_files_modified": 1,
        "customer_data_modified": False,

        "actual_network_interruption_qualified": False,
        "production_authentication_logout_qualified": False,
        "production_deployment_certified": False,

        "phase12_8_integration_gate_passed": True,
        "phase12_8_scoped_local_certification_complete": True,
        "production_activation": False
    }

    write_json(report_path, record)
    journal_state("COMMITTED_LOCAL")

except BaseException:

    print("[ROLLBACK] Restoring original frontend", flush=True)

    try:
        assert backup.read_bytes() == original

        current = front.read_bytes()

        assert current in (original, replacement), (
            "Unexpected external source modification"
        )

        if current != original:
            atomic_write(front, original)

        verify_protected()

        report_path.unlink(missing_ok=True)
        journal_state("ROLLED_BACK")

        print("[PASS] Original frontend restored")

    except BaseException as error:

        journal["rollback_error"] = str(error)
        journal_state("MANUAL_RECOVERY_REQUIRED")

        print("BACKUP:", backup)
        raise

    raise

print()
print("=" * 72)
print("12.8 FINAL INTEGRATION GATE: PASS")
print("=" * 72)
print("Manual Save Ctrl+S: INSTALLED")
print("Conditional logout persistence: QUALIFIED")
print("Shared autosave authority: PRESERVED")
print("Previous successful checks: 1032")
print("Final integration checks:", len(checks))
print("Cumulative successful checks:", 1032 + len(checks))
print("Application files modified: 1")
print("Other protected files: UNCHANGED")
print("Installation journal: COMMITTED_LOCAL")
print("PHASE 12.8: SCOPED LOCAL CERTIFICATION COMPLETE")
print("PHASE 12.9: READY")
print("PRODUCTION ACTIVATION: NO-GO")
print("REPORT:", report_path)
print("=" * 72)
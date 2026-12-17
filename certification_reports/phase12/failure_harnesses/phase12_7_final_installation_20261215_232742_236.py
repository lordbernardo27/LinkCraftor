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
route = root / "backend/server/routes/workspace_autosave.py"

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
print("12.7 - PROTECTED RECOVERY INSTALLATION")
print("=" * 72)

# 1. Verify qualification evidence.

qpath = reports / (
    "PHASE12_7_RECOVERY_QUALIFICATION_"
    "20261215_232309_819378.json"
)

q = load(qpath)

check(
    "Complete recovery qualification: 28/28",
    q["status"] == "PASS_TRANSACTION_RECOVERY_CANDIDATE"
    and q["expected_checks"] == 28
    and q["checks_executed"] == 28
    and q["checks_passed"] == 28
    and q["checks_failed"] == 0
    and len(q["checks"]) == 28
    and all(x["status"] == "PASS" for x in q["checks"])
    and {
        x["name"].split(" ", 1)[0]
        for x in q["checks"]
    } == {
        "F" + str(i).zfill(2)
        for i in range(1, 29)
    }
)

assessment_path = reports / q["assessment_report"]

check(
    "Original assessment lineage verified",
    sha(assessment_path.read_bytes()) ==
        q["assessment_report_sha256"]
)

assessment = load(assessment_path)

check(
    "All five original failures reconciled",
    {
        x["name"].split(" ", 1)[0]
        for x in assessment["checks"]
        if x["status"] == "FAIL"
    } == {"F08", "F09", "F12", "F13", "F16"}
)

previous_path = reports / q["previous_gate"]

check(
    "Previous integration gate verified",
    sha(previous_path.read_bytes()) ==
        q["previous_gate_sha256"]
)

previous = load(previous_path)

check(
    "Previous 956-check baseline preserved",
    previous["phase12_6_integration_gate_passed"] is True
    and previous["cumulative_successful_checks"] == 956
    and q["previous_successful_checks"] == 956
)

check(
    "Qualification boundaries verified",
    q["candidate_installed"] is False
    and q["application_files_modified"] == 0
    and q["customer_data_modified"] is False
    and q["temporary_storage_released"] is True
    and q["production_activation"] is False
)

harness = reports / "failure_harnesses" / (
    "phase12_7_recovery_qualification_R1_"
    "20261215_232153_582160.py"
)

harness_raw = harness.read_bytes()

check(
    "Executed qualification harness verified",
    sha(harness_raw) ==
        "527a3ea4be640ba73498a85a02e801487"
        "16248e7ee82f509288b3e09b84f10ac"
)

# 2. Verify exact source and candidate.

protected = previous["protected_files"]

check(
    "Protected baseline reconciled",
    protected == q["protected_files"]
        == assessment["protected_files"]
)

def verify_protected(skip_route=False):
    for relative, expected in protected.items():

        path = (root / relative).resolve()

        assert path.is_relative_to(root), relative

        if skip_route and path == route.resolve():
            continue

        assert sha(path.read_bytes()) == expected, relative

verify_protected()
check("All installed protected files verified", True)

original = route.read_bytes()

check(
    "Installed backend source verified",
    sha(original) == q["installed_route_sha256"]
)

candidate = Path(q["candidate_path"]).resolve()

expected_candidate = reports / "failure_candidates" / (
    "workspace_autosave.phase12_7_R1_"
    "20261215_232153_582160.candidate"
)

check(
    "Exact corrected candidate location verified",
    candidate == expected_candidate.resolve()
)

replacement = candidate.read_bytes()

check(
    "Exact qualified candidate hash verified",
    sha(replacement) == q["candidate_sha256"]
    and sha(replacement) in harness_raw.decode("utf-8-sig")
)

compile(replacement, str(route), "exec")
check("Candidate Python syntax verified", True)

# 3. Prepare rollback protection.

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup_dir = reports / "failure_backups" / (
    "phase12_7_" + stamp
)

backup_dir.mkdir(parents=True, exist_ok=False)

backup = backup_dir / "workspace_autosave.py.before.bak"

atomic_write(backup, original)

check(
    "Rollback backup verified",
    backup.read_bytes() == original
)

journal_path = backup_dir / "installation_journal.json"

journal = {
    "phase": "12.7",
    "state": "PREPARED",
    "target": str(route),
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
check("Installation journal prepared", True)

report_path = reports / (
    "PHASE12_7_FINAL_INTEGRATION_GATE_" + stamp + ".json"
)

# 4. Install and close the scoped integration gate.

verify_protected()

assert route.read_bytes() == original

try:
    journal_state("INSTALLING")

    atomic_write(route, replacement)

    check(
        "Exact recovery candidate installed",
        route.read_bytes() == replacement
    )

    journal_state("INSTALLED_TESTING")

    compile(route.read_bytes(), str(route), "exec")

    check("Installed backend syntax verified", True)

    verify_protected(skip_route=True)

    check("All non-target protected files unchanged", True)

    check(
        "Qualification candidate and backup preserved",
        candidate.read_bytes() == replacement
        and backup.read_bytes() == original
    )

    updated = dict(protected)

    updated[route.relative_to(root).as_posix()] = sha(replacement)

    for relative, expected in updated.items():
        assert sha((root / relative).read_bytes()) == expected

    check("Final installed baseline verified", True)

    record = {
        "phase": "12.7",
        "status": "PASS_PHASE12_7_SCOPED_LOCAL_RECOVERY_GATE",

        "qualification_report": qpath.name,
        "qualification_report_sha256": sha(qpath.read_bytes()),

        "previous_gate": previous_path.name,
        "previous_gate_sha256": sha(previous_path.read_bytes()),

        "previous_successful_checks": 984,
        "candidate_qualification_checks_passed": 28,
        "final_integration_checks_passed": len(checks),
        "cumulative_successful_checks": 984 + len(checks),

        "transaction_recovery_qualified": True,
        "existing_session_rollback_qualified": True,
        "first_save_recovery_qualified": True,
        "interrupted_rollback_qualified": True,
        "invalid_recovery_journal_protection_qualified": True,
        "lost_acknowledgement_protection_qualified": True,

        "candidate_installed": True,
        "installed_source_matches_qualified_candidate": True,
        "native_regression_rerun_during_installation": False,

        "protected_files": updated,
        "installation_journal": str(journal_path),
        "checks": checks,

        "application_files_modified": 1,
        "customer_data_modified": False,

        "actual_process_termination_qualified": False,
        "physical_power_loss_qualified": False,
        "distributed_storage_qualified": False,
        "production_deployment_certified": False,

        "phase12_7_integration_gate_passed": True,
        "phase12_7_scoped_local_certification_complete": True,
        "production_activation": False
    }

    write_json(report_path, record)
    journal_state("COMMITTED_LOCAL")

except BaseException:

    print("[ROLLBACK] Restoring original backend", flush=True)

    try:
        assert backup.read_bytes() == original

        current = route.read_bytes()

        assert current in (original, replacement), (
            "Unexpected external modification"
        )

        if current != original:
            atomic_write(route, original)

        verify_protected()

        report_path.unlink(missing_ok=True)
        journal_state("ROLLED_BACK")

        print("[PASS] Original backend restored")

    except BaseException as error:

        journal["rollback_error"] = str(error)
        journal_state("MANUAL_RECOVERY_REQUIRED")

        print("BACKUP:", backup)
        raise

    raise

print()
print("=" * 72)
print("12.7 FINAL INTEGRATION GATE: PASS")
print("=" * 72)
print("Transaction recovery: INSTALLED")
print("Existing-session rollback: QUALIFIED")
print("First-save recovery: QUALIFIED")
print("Previous successful checks: 984")
print("Final integration checks:", len(checks))
print("Cumulative successful checks:", 984 + len(checks))
print("Application files modified: 1")
print("Other protected files: UNCHANGED")
print("Installation journal: COMMITTED_LOCAL")
print("PHASE 12.7: SCOPED LOCAL CERTIFICATION COMPLETE")
print("PHASE 12.8: READY")
print("PRODUCTION ACTIVATION: NO-GO")
print("REPORT:", report_path)
print("=" * 72)
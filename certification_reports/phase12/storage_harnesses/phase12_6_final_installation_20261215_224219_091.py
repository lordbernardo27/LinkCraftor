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

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

checks = []

def check(name, condition):
    assert condition, name
    checks.append(name)
    print("[PASS]", name, flush=True)

def atomic_write(path, data):
    temp = path.with_name(
        path.name + "." + uuid.uuid4().hex + ".tmp"
    )
    try:
        with temp.open("xb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())

        assert temp.read_bytes() == data
        os.replace(temp, path)
        assert path.read_bytes() == data
    finally:
        temp.unlink(missing_ok=True)

def write_json(path, data):
    atomic_write(
        path,
        json.dumps(data, indent=2).encode("utf-8")
    )
    assert load(path) == data

print("=" * 72)
print("12.6 - FINAL STORAGE INSTALLATION AND INTEGRATION GATE")
print("=" * 72)

# 1. Verify successful qualification.

qualification_path = reports / (
    "PHASE12_6_STORAGE_QUALIFICATION_"
    "20261215_221435_485253.json"
)

q = load(qualification_path)

check(
    "Storage qualification: 26/26",
    q["status"] == "PASS_STORAGE_CORRECTION_CANDIDATES"
    and q["checks_executed"] == 26
    and q["checks_passed"] == 26
    and q["checks_failed"] == 0
    and q["checks_require_review"] == 0
    and len(q["checks"]) == 26
    and all(x["status"] == "PASS" for x in q["checks"])
    and {
        x["name"].split(" ", 1)[0]
        for x in q["checks"]
    } == {
        "S" + str(i).zfill(2)
        for i in range(1, 27)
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
    "Both original defects reconciled",
    assessment["checks_failed"] == 2
    and {
        x["name"].split(" ", 1)[0]
        for x in assessment["checks"]
        if x["status"] == "FAIL"
    } == {"S03", "S15"}
)

previous_path = reports / q["previous_gate"]

check(
    "Previous integration gate hash verified",
    sha(previous_path.read_bytes()) ==
        q["previous_gate_sha256"]
)

previous = load(previous_path)

check(
    "Previous 903-check baseline verified",
    previous["phase12_5_integration_gate_passed"] is True
    and previous["cumulative_successful_checks"] == 903
    and q["previous_successful_checks"] == 903
)

check(
    "Qualification boundaries preserved",
    q["backend_candidates_installed"] is False
    and q["application_files_modified"] == 0
    and q["customer_data_modified"] is False
    and q["temporary_storage_released"] is True
    and q["production_activation"] is False
)

harness = reports / "storage_harnesses" / (
    "phase12_6_storage_qualification_"
    "20261215_221429_445740.py"
)

check(
    "Executed qualification harness preserved",
    sha(harness.read_bytes()) ==
        "d8a893a7626587c8ea3dcfcc00d18d5759"
        "276a29e128275b30a645d0cdc8f421"
)

# 2. Verify exact candidates and protected source.

targets = {
    "backend/server/stores/workspace_session_store.py",
    "backend/server/routes/workspace_autosave.py"
}

check(
    "Exactly two authorized backend targets",
    set(q["candidate_files"]) == targets
)

protected = previous["protected_files"]

check(
    "Protected baseline reconciled",
    protected == q["protected_files"]
        == assessment["protected_files"]
)

protected_paths = {
    (root / relative).resolve(): expected
    for relative, expected in protected.items()
}

target_paths = {
    (root / relative).resolve()
    for relative in targets
}

def verify_protected(skip_targets=False):
    for path, expected in protected_paths.items():
        assert path.is_relative_to(root), path

        if skip_targets and path in target_paths:
            continue

        assert sha(path.read_bytes()) == expected, path

verify_protected()
check("All installed protected files verified", True)

originals = {}
candidates = {}
candidate_paths = {}

for relative in sorted(targets):

    path = (root / relative).resolve()
    evidence = q["candidate_files"][relative]
    candidate = Path(evidence["path"]).resolve()

    assert candidate.is_relative_to(
        (reports / "storage_candidates").resolve()
    )

    original = path.read_bytes()
    replacement = candidate.read_bytes()

    check(
        "Original source verified: " + path.name,
        sha(original) == evidence["original_sha256"]
        == assessment["source_inventory"][relative]["sha256"]
    )

    check(
        "Exact qualified candidate verified: " + path.name,
        sha(replacement) == evidence["sha256"]
        == q["source_inventory"][relative]["sha256"]
    )

    compile(replacement, str(path), "exec")

    check("Candidate syntax: " + path.name, True)

    originals[path] = original
    candidates[path] = replacement
    candidate_paths[path] = candidate

# 3. Back up BOTH files before installing either.

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup_dir = reports / "storage_backups" / (
    "phase12_6_" + stamp
)

backup_dir.mkdir(parents=True, exist_ok=False)

backups = {}

for path, original in originals.items():

    backup = backup_dir / (path.name + ".before.bak")

    atomic_write(backup, original)

    check(
        "Rollback backup verified: " + path.name,
        backup.read_bytes() == original
    )

    backups[path] = backup

journal_path = backup_dir / "installation_journal.json"

journal = {
    "phase": "12.6",
    "state": "PREPARED",
    "targets": [
        {
            "path": str(path),
            "backup": str(backups[path]),
            "original_sha256": sha(originals[path]),
            "candidate_sha256": sha(candidates[path])
        }
        for path in originals
    ],
    "production_activation": False
}

def journal_state(state):
    journal["state"] = state
    write_json(journal_path, journal)

journal_state("PREPARED")
check("Recovery journal verified", True)

report_path = reports / (
    "PHASE12_6_FINAL_INTEGRATION_GATE_" + stamp + ".json"
)

# 4. Install and verify both qualified files.

verify_protected()

for path, original in originals.items():
    assert path.read_bytes() == original

try:
    journal_state("INSTALLING")

    for path, replacement in candidates.items():

        atomic_write(path, replacement)

        check(
            "Qualified candidate installed: " + path.name,
            path.read_bytes() == replacement
        )

        compile(path.read_bytes(), str(path), "exec")

        check("Installed syntax: " + path.name, True)

    journal_state("INSTALLED_TESTING")

    verify_protected(skip_targets=True)

    check("All non-target protected files unchanged", True)

    for path in originals:

        check(
            "Candidate and backup preserved: " + path.name,
            candidate_paths[path].read_bytes() == candidates[path]
            and backups[path].read_bytes() == originals[path]
            and path.read_bytes() == candidates[path]
        )

    updated_protected = {
        path.relative_to(root).as_posix(): expected
        for path, expected in protected_paths.items()
    }

    for path, replacement in candidates.items():

        updated_protected[
            path.relative_to(root).as_posix()
        ] = sha(replacement)

    for relative, expected in updated_protected.items():
        assert sha((root / relative).read_bytes()) == expected

    check("Final installed storage baseline verified", True)

    record = {
        "phase": "12.6",
        "status": "PASS_PHASE12_6_SCOPED_LOCAL_STORAGE_GATE",

        "qualification_report": qualification_path.name,
        "qualification_report_sha256":
            sha(qualification_path.read_bytes()),

        "previous_gate": previous_path.name,
        "previous_gate_sha256": sha(previous_path.read_bytes()),

        "previous_successful_checks": 929,
        "candidate_qualification_checks_passed": 26,
        "final_integration_checks_passed": len(checks),
        "cumulative_successful_checks": 929 + len(checks),

        "atomic_json_persistence_qualified": True,
        "required_session_storage_qualified": True,
        "interrupted_write_protection_qualified": True,
        "temporary_file_cleanup_qualified": True,

        "backend_candidates_installed": True,
        "installed_source_matches_qualified_candidates": True,
        "native_regression_rerun_during_installation": False,

        "protected_files": updated_protected,
        "installation_journal": str(journal_path),
        "checks": checks,

        "application_files_modified": 2,
        "customer_data_modified": False,

        "full_multi_file_atomic_transaction_qualified": False,
        "distributed_storage_qualified": False,
        "production_deployment_certified": False,

        "phase12_6_integration_gate_passed": True,
        "phase12_6_scoped_local_certification_complete": True,
        "production_activation": False
    }

    write_json(report_path, record)
    journal_state("COMMITTED_LOCAL")

except BaseException:

    print("[ROLLBACK] Restoring both backend files", flush=True)

    try:
        for path, original in originals.items():

            assert backups[path].read_bytes() == original

            if path.read_bytes() != original:
                atomic_write(path, original)

            assert path.read_bytes() == original

        verify_protected()

        report_path.unlink(missing_ok=True)
        journal_state("ROLLED_BACK")

        print("[PASS] Original backend restored")

    except BaseException as error:

        journal["rollback_error"] = str(error)
        journal_state("MANUAL_RECOVERY_REQUIRED")

        print("BACKUPS:", backup_dir)
        raise

    raise

print()
print("=" * 72)
print("12.6 FINAL INTEGRATION GATE: PASS")
print("=" * 72)
print("Atomic JSON persistence: INSTALLED")
print("Required storage validation: INSTALLED")
print("Previous successful checks: 929")
print("Final integration checks:", len(checks))
print("Cumulative successful checks:", 929 + len(checks))
print("Application files modified: 2")
print("Other protected files: UNCHANGED")
print("Installation journal: COMMITTED_LOCAL")
print("PHASE 12.6: SCOPED LOCAL CERTIFICATION COMPLETE")
print("PHASE 12.7: READY")
print("PRODUCTION ACTIVATION: NO-GO")
print("REPORT:", report_path)
print("=" * 72)
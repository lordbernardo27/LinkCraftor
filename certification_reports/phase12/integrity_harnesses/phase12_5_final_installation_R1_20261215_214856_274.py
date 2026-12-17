from pathlib import Path
from datetime import datetime, timezone
from tempfile import TemporaryDirectory

import hashlib
import json
import os
import subprocess
import sys
import uuid

assert sys.flags.optimize == 0

root = Path.cwd().resolve()
reports = root / "certification_reports/phase12"

front = root / "frontend/public/assets/js/app.js"
back = root / "backend/server/routes/workspace_autosave.py"
docinfo = root / "frontend/public/assets/js/sidebar/docinfo.js"
preview = root / "backend/server/routes/files.py"

checks = []

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def check(name, condition):
    if not condition:
        raise AssertionError(name)

    checks.append(name)
    print("[PASS]", name, flush=True)

def linked(name, expected):
    path = (reports / name).resolve()
    assert path.parent == reports.resolve()
    assert sha(path.read_bytes()) == expected
    return path, load(path)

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
        if temp.exists():
            temp.unlink()

def write_json(path, data):
    atomic_write(
        path,
        json.dumps(data, indent=2).encode("utf-8")
    )
    assert load(path) == data

def syntax(data):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "app.mjs"
        path.write_bytes(data)

        subprocess.run(
            ["node", "--check", str(path)],
            check=True,
            timeout=60
        )

print("=" * 72)
print("12.5 - FINAL PROTECTED INSTALLATION")
print("=" * 72)

# 1. Qualification evidence.

gate_path = reports / (
    "PHASE12_5_IDENTITY_RENDERING_QUALIFICATION_"
    "20261215_212614_385574.json"
)

gate = load(gate_path)

check(
    "Final candidate qualification: 31/31",
    gate["status"] == "PASS_IDENTITY_RENDERING_CANDIDATE"
    and gate["assessment_complete"] is True
    and gate["expected_checks"] == 31
    and gate["checks_executed"] == 31
    and gate["checks_passed"] == 31
    and gate["checks_failed"] == 0
    and gate["failed_checks"] == []
)

browser = gate["browser_result"]

check(
    "Actual browser qualification: 22/22",
    browser["status"] == "PASS"
    and len(browser["checks"]) == 22
    and all(x["status"] == "PASS" for x in browser["checks"])
    and {
        x["name"].split(" ", 1)[0]
        for x in browser["checks"]
    } == {
        "N" + str(i).zfill(2)
        for i in range(1, 23)
    }
)

for key, count in [
    ("native_preview_checks", 4),
    ("native_disk_checks", 5)
]:
    check(
        key + " qualified",
        len(gate[key]) == count
        and all(x["status"] == "PASS" for x in gate[key])
    )

for key in [
    "duplicate_navigation_rejected",
    "missing_active_navigation_rejected",
    "restored_ui_synchronized",
    "shared_capture_duplicate_protection",
    "shared_capture_active_identity_protection",
    "document_info_actual_ui_qualified"
]:
    check(key, gate[key] is True)

check(
    "Preview independence and runtime stability",
    browser["previewRequests"] == []
    and browser["errors"] == []
    and gate["native_preview_trace"] == []
)

correction_path, correction = linked(
    gate["correction_report"],
    gate["correction_report_sha256"]
)

previous_path, previous = linked(
    gate["installation_report"],
    gate["installation_report_sha256"]
)

assessment_path, assessment = linked(
    gate["previous_failed_assessment"],
    gate["previous_failed_assessment_sha256"]
)

check(
    "Correction lineage verified",
    correction["status"] ==
        "IDENTITY_RENDERING_CANDIDATE_PREPARED"
    and assessment["checks_failed"] == 3
    and correction["assessment_report"] == assessment_path.name
    and correction["assessment_report_sha256"] ==
        sha(assessment_path.read_bytes())
    and correction["installation_report"] == previous_path.name
    and correction["installation_report_sha256"] ==
        sha(previous_path.read_bytes())
)

check(
    "Previous 870 successful checks reconciled",
    previous["status"] == "PASS_CANONICAL_NAVIGATION_INSTALLATION"
    and previous["cumulative_successful_checks"] == 839
    and gate["cumulative_successful_checks"] == 870
)

check(
    "Previous installation journal committed",
    load(Path(previous["installation_journal"]))["state"]
        == "COMMITTED_LOCAL"
)

check(
    "Production activation prohibited",
    all(
        x["production_activation"] is False
        for x in [gate, correction, previous, assessment]
    )
)

harness = reports / "integrity_harnesses" / (
    "phase12_5_identity_rendering_qualification_"
    "20261215_212611_714555.py"
)

check(
    "Qualification harness hash verified",
    sha(harness.read_bytes()) ==
        "c38b4c229f0cd786098f9f4bb1e7c5abdc"
        "9c0e2b0947216af8e91776dac07eb9"
)

# 2. Source and candidate protection.

old_front = front.read_bytes()
old_back = back.read_bytes()
old_docinfo = docinfo.read_bytes()
old_preview = preview.read_bytes()

protected = gate["protected_files"]

check(
    "Protected baseline reconciled",
    protected == previous["protected_files"]
        == assessment["protected_files"]
)

def verify_protected(include_front=True):
    for relative, expected in protected.items():
        path = (root / relative).resolve()
        assert path.is_relative_to(root), relative

        if not include_front and path == front.resolve():
            continue

        assert sha(path.read_bytes()) == expected, relative

verify_protected()

check("All protected files verified", True)

check(
    "Installed source hashes verified",
    sha(old_front) == gate["installed_frontend_sha256"]
        == correction["installed_frontend_sha256"]
        == previous["frontend_sha256"]
    and sha(old_back) == gate["installed_backend_sha256"]
        == correction["installed_backend_sha256"]
        == previous["backend_sha256"]
    and sha(old_docinfo) == gate["document_info_sha256"]
)

candidate = Path(gate["frontend_candidate_path"]).resolve()

check(
    "Candidate location verified",
    candidate.is_relative_to(
        (reports / "integrity_candidates").resolve()
    )
    and candidate == Path(
        correction["frontend_candidate_path"]
    ).resolve()
)

new_front = candidate.read_bytes()

check(
    "Exact browser-qualified candidate verified",
    sha(new_front) == gate["frontend_candidate_sha256"]
        == correction["frontend_candidate_sha256"]
)

syntax(new_front)
check("Candidate JavaScript syntax", True)

# 3. Verified backup and recovery journal.

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup_dir = reports / "integrity_backups" / (
    "phase12_5_final_identity_" + stamp
)

backup_dir.mkdir(parents=True, exist_ok=False)

backup = backup_dir / "app.js.before.bak"
atomic_write(backup, old_front)

check("Rollback backup verified", backup.read_bytes() == old_front)

journal_path = backup_dir / "installation_journal.json"

journal = {
    "phase": "12.5",
    "state": "PREPARED",
    "frontend": str(front),
    "frontend_backup": str(backup),
    "frontend_original_sha256": sha(old_front),
    "frontend_candidate_sha256": sha(new_front),
    "qualification_report": gate_path.name,
    "qualification_report_sha256": sha(gate_path.read_bytes()),
    "production_activation": False
}

def journal_state(state):
    journal["state"] = state
    write_json(journal_path, journal)

journal_state("PREPARED")
check("Recovery journal prepared", True)

report_path = reports / (
    "PHASE12_5_FINAL_INTEGRATION_GATE_" + stamp + ".json"
)

# 4. Protected installation and combined gate.

verify_protected()

started = False

try:
    journal_state("INSTALLING")
    started = True

    atomic_write(front, new_front)

    check(
        "Exact qualified frontend installed",
        front.read_bytes() == new_front
    )

    journal_state("INSTALLED_TESTING")

    syntax(front.read_bytes())
    check("Installed JavaScript syntax", True)

    check(
        "Installed frontend matches browser evidence",
        sha(front.read_bytes()) ==
            gate["frontend_candidate_sha256"]
    )

    check("Backend autosave unchanged", back.read_bytes() == old_back)

    check(
        "Document-info module unchanged",
        docinfo.read_bytes() == old_docinfo
    )

    check(
        "Native preview endpoint unchanged",
        preview.read_bytes() == old_preview
    )

    verify_protected(include_front=False)

    check("Non-target protected files unchanged", True)

    check(
        "Candidate and rollback backup preserved",
        candidate.read_bytes() == new_front
        and backup.read_bytes() == old_front
    )

    updated = dict(protected)

    updated[front.relative_to(root).as_posix()] = sha(new_front)
    updated[docinfo.relative_to(root).as_posix()] = sha(old_docinfo)
    updated[preview.relative_to(root).as_posix()] = sha(old_preview)

    for relative, expected in updated.items():
        assert sha((root / relative).read_bytes()) == expected

    check("Final installed baseline verified", True)

    record = {
        "phase": "12.5",

        "status":
            "PASS_PHASE12_5_SCOPED_LOCAL_INTEGRITY_GATE",

        "qualification_report": gate_path.name,
        "qualification_report_sha256":
            sha(gate_path.read_bytes()),

        "correction_report": correction_path.name,
        "correction_report_sha256":
            sha(correction_path.read_bytes()),

        "previous_installation_report": previous_path.name,
        "previous_installation_report_sha256":
            sha(previous_path.read_bytes()),

        "previous_successful_checks": 870,

        "final_integration_checks_passed": len(checks),

        "cumulative_successful_checks":
            870 + len(checks),

        "frontend_sha256": sha(new_front),
        "backend_sha256": sha(old_back),

        "frontend_backup": str(backup),
        "frontend_backup_sha256": sha(old_front),
        "installation_journal": str(journal_path),

        "frontend_candidate_installed": True,

        "candidate_browser_checks_passed": 22,
        "native_preview_checks_passed": 4,
        "native_disk_checks_passed": 5,

        "duplicate_navigation_rejected": True,
        "missing_active_navigation_rejected": True,
        "restored_ui_synchronized": True,
        "document_info_actual_ui_qualified": True,
        "shared_capture_identity_protection": True,

        "actual_browser_candidate_evidence_preserved": True,
        "installed_source_matches_qualified_candidate": True,
        "actual_browser_rerun_during_installation": False,

        "complete_native_upload_workflow_qualified": False,
        "historical_customer_data_repair_performed": False,
        "customer_authorization_qualified": False,
        "distributed_storage_qualified": False,
        "production_deployment_certified": False,

        "protected_files": updated,
        "checks": checks,
        "application_files_modified": 1,

        "phase12_5_integration_gate_passed": True,
        "phase12_5_scoped_local_certification_complete": True,
        "production_activation": False
    }

    write_json(report_path, record)
    journal_state("COMMITTED_LOCAL")

except BaseException:
    print("[ROLLBACK] Installation failed.", flush=True)

    if started:
        try:
            assert sha(backup.read_bytes()) == sha(old_front)
            atomic_write(front, backup.read_bytes())
            verify_protected()

            print("[PASS] Original frontend restored.")

        except BaseException as error:
            journal["rollback_error"] = str(error)
            journal_state("MANUAL_RECOVERY_REQUIRED")

            print("BACKUP:", backup)
            raise

    if report_path.exists():
        report_path.unlink()

    journal_state("ROLLED_BACK")
    raise

print()
print("=" * 72)
print("12.5 FINAL INTEGRATION GATE: PASS")
print("=" * 72)
print("Previous successful checks: 870")
print("Final integration checks:", len(checks))
print("Cumulative successful checks:", 870 + len(checks))
print("Application files modified: 1")
print("Other protected files: UNCHANGED")
print("Installation journal: COMMITTED_LOCAL")
print("PHASE 12.5: SCOPED LOCAL CERTIFICATION COMPLETE")
print("PHASE 12.6: READY")
print("PRODUCTION ACTIVATION: NO-GO")
print("BACKUP:", backup_dir)
print("REPORT:", report_path)
print("=" * 72)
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
print("12.9 - FINAL INSTALLATION AND INTEGRATION GATE")
print("=" * 72)

qpath = reports / (
    "PHASE12_9_UX_QUALIFICATION_"
    "20261216_154109_924065.json"
)

q = load(qpath)

check(
    "Complete UX qualification: 21/21",
    q["status"] == "PASS_USER_EXPERIENCE_CANDIDATE"
    and q["expected_checks"] == 21
    and q["checks_executed"] == 21
    and q["checks_passed"] == 21
    and q["checks_failed"] == 0
    and len(q["checks"]) == 21
    and all(x["status"] == "PASS" for x in q["checks"])
)

check(
    "All qualification groups verified",
    all(
        sum(x["group"] == group for x in q["checks"]) == count
        for group, count in {
            "NATIVE_PREVIEW": 4,
            "BROWSER_USER_EXPERIENCE": 12,
            "DISK_PROTECTION": 5
        }.items()
    )
)

check(
    "All twelve browser scenarios verified",
    {
        x["name"].split(" ", 1)[0]
        for x in q["checks"]
        if x["group"] == "BROWSER_USER_EXPERIENCE"
    } == {"U" + str(i).zfill(2) for i in range(1, 13)}
    and q["browser_result"]["status"] == "PASS"
)

assessment_path = reports / q["assessment_report"]

check(
    "Original assessment lineage verified",
    sha(assessment_path.read_bytes()) ==
    q["assessment_report_sha256"]
)

assessment = load(assessment_path)

check(
    "Original U11 deficiency reconciled",
    assessment["checks_executed"] == 21
    and assessment["checks_passed"] == 20
    and assessment["checks_failed"] == 1
    and {
        x["name"].split(" ", 1)[0]
        for x in assessment["checks"]
        if x["status"] == "FAIL"
    } == {"U11"}
)

check(
    "Strengthened accessibility qualification passed",
    q["live_region_semantics_tested"] is True
    and any(
        x["name"].startswith("U11 ")
        and x["status"] == "PASS"
        for x in q["checks"]
    )
)

gate_path = reports / q["previous_gate"]

check(
    "Previous integration lineage verified",
    sha(gate_path.read_bytes()) ==
    q["previous_gate_sha256"]
)

gate = load(gate_path)

check(
    "Previous successful checks reconciled: 1075",
    gate["phase12_8_integration_gate_passed"] is True
    and gate["cumulative_successful_checks"] == 1054
    and q["previous_successful_checks"] == 1054
    and 1054 + q["checks_passed"] == 1075
)

harness = reports / "ux_harnesses" / (
    "phase12_9_ux_qualification_"
    "20261216_154105_164515.py"
)

harness_raw = harness.read_bytes()

check(
    "Executed qualification harness verified",
    sha(harness_raw) ==
    "bee8c7620526570b9eb15ee7c4885280"
    "e0eb93a74cea027cc7a200b40a239af5"
)

check(
    "Qualification boundaries preserved",
    q["frontend_candidate_installed"] is False
    and q["application_files_modified"] == 0
    and q["customer_data_modified"] is False
    and q["production_activation"] is False
)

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

check("All installed protected files verified", True)

original = front.read_bytes()

check(
    "Installed frontend and backend verified",
    sha(original) == q["installed_frontend_sha256"]
    and sha(back.read_bytes()) ==
        q["installed_backend_sha256"]
)

candidate = Path(q["frontend_candidate_path"]).resolve()

expected_candidate = reports / "ux_candidates" / (
    "app.phase12_9_accessibility_"
    "20261216_154105_164515.candidate"
)

check(
    "Exact qualified candidate located",
    candidate == expected_candidate.resolve()
)

replacement = candidate.read_bytes()

check(
    "Exact qualified candidate hash verified",
    sha(replacement) == q["frontend_candidate_sha256"]
    == "8b6d2d437265c5030c5f2025419fac813"
       "b468d105918d56c5a81f6195eabc54d"
    and sha(replacement) in harness_raw.decode("utf-8-sig")
)

check(
    "Accessibility implementation present",
    replacement.count(
        b"// LC_PHASE12_ACCESSIBLE_SAVE_STATUS_V1_BEGIN"
    ) == 1
    and replacement.count(
        b"// LC_PHASE12_ACCESSIBLE_SAVE_STATUS_V1_END"
    ) == 1
    and b'el.setAttribute("role", "status")' in replacement
    and b'el.setAttribute("aria-live", "polite")' in replacement
    and b'el.setAttribute("aria-atomic", "true")' in replacement
)

def extract_block(raw, name):
    begin = ("// LC_PHASE12_" + name + "_BEGIN").encode()
    end = ("// LC_PHASE12_" + name + "_END").encode()

    assert raw.count(begin) == 1, name
    assert raw.count(end) == 1, name

    start = raw.index(begin)
    stop = raw.index(end, start) + len(end)

    return raw[start:stop]

for name in [
    "CHANGE_DRIVEN_CORE_V2",
    "TRANSPORT_BINDING_V2",
    "EVENT_BRIDGE_V2",
    "STATUS_LOGOUT_V2",
    "LIVE_RUNTIME_V2",
    "MANUAL_SAVE_V1"
]:
    check(
        "Existing component preserved: " + name,
        extract_block(original, name) ==
        extract_block(replacement, name)
    )

# Prepare protected installation.

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup_dir = reports / "ux_backups" / (
    "phase12_9_" + stamp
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
    "phase": "12.9",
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
    "PHASE12_9_FINAL_INTEGRATION_GATE_" + stamp + ".json"
)

verify_protected()

assert front.read_bytes() == original

try:
    journal_state("INSTALLING")

    atomic_write(front, replacement)

    check(
        "Exact qualified accessibility candidate installed",
        front.read_bytes() == replacement
    )

    journal_state("INSTALLED_TESTING")

    verify_protected(skip_front=True)

    check("All non-target protected files unchanged", True)

    check(
        "Backend persistence and recovery unchanged",
        sha(back.read_bytes()) ==
        q["installed_backend_sha256"]
    )

    check(
        "Original backup and candidate preserved",
        backup.read_bytes() == original
        and candidate.read_bytes() == replacement
    )

    updated = dict(protected)

    updated[front.relative_to(root).as_posix()] = sha(replacement)

    for relative, expected in updated.items():
        assert sha((root / relative).read_bytes()) == expected

    check("Final installed application baseline verified", True)

    record = {
        "phase": "12.9",
        "status": "PASS_PHASE12_9_SCOPED_LOCAL_UX_GATE",

        "qualification_report": qpath.name,
        "qualification_report_sha256": sha(qpath.read_bytes()),

        "assessment_report": assessment_path.name,
        "assessment_report_sha256":
            sha(assessment_path.read_bytes()),

        "previous_gate": gate_path.name,
        "previous_gate_sha256": sha(gate_path.read_bytes()),

        "previous_successful_checks": 1075,
        "candidate_qualification_checks_passed": 21,
        "final_integration_checks_passed": len(checks),
        "cumulative_successful_checks": 1075 + len(checks),

        "save_status_feedback_qualified": True,
        "acknowledgement_driven_notification_qualified": True,
        "failure_feedback_qualified": True,
        "revision_conflict_feedback_qualified": True,
        "notification_timeout_protection_qualified": True,
        "notification_identity_protection_qualified": True,
        "live_region_semantics_qualified": True,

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

        "actual_screen_reader_tested": False,
        "actual_network_interruption_qualified": False,
        "production_deployment_certified": False,

        "phase12_9_integration_gate_passed": True,
        "phase12_9_scoped_local_certification_complete": True,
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
print("12.9 FINAL INTEGRATION GATE: PASS")
print("=" * 72)
print("Save-status feedback: QUALIFIED")
print("Accessible live region: INSTALLED")
print("Existing autosave components: PRESERVED")
print("Previous successful checks: 1075")
print("Final integration checks:", len(checks))
print("Cumulative successful checks:", 1075 + len(checks))
print("Application files modified: 1")
print("Other protected files: UNCHANGED")
print("Installation journal: COMMITTED_LOCAL")
print("PHASE 12.9: SCOPED LOCAL CERTIFICATION COMPLETE")
print("PHASE 12.10: READY")
print("PRODUCTION ACTIVATION: NO-GO")
print("REPORT:", report_path)
print("=" * 72)
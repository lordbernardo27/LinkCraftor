from pathlib import Path
from tempfile import TemporaryDirectory

import datetime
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
preview = root / "backend/server/routes/files.py"

checks = []

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def check(name, condition):

    if not condition:
        print("[FAIL]", name, flush=True)
        raise AssertionError(name)

    checks.append(name)
    print("[PASS]", name, flush=True)

def atomic_write(path, data):

    temporary = path.with_name(
        path.name + "." + uuid.uuid4().hex + ".tmp"
    )

    try:

        with temporary.open("xb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())

        assert temporary.read_bytes() == data

        os.replace(temporary, path)

        assert path.read_bytes() == data

    finally:

        if temporary.exists():
            temporary.unlink()

def write_json(path, data):

    atomic_write(
        path,
        json.dumps(
            data, indent=2, ensure_ascii=True
        ).encode("utf-8")
    )

def linked_report(name, expected):

    path = (reports / name).resolve()

    assert path.parent == reports.resolve()
    assert path.is_file()
    assert sha(path.read_bytes()) == expected

    return path, load(path)

def group_passed(items, count):

    return (
        len(items) == count
        and all(x["status"] == "PASS" for x in items)
    )

def syntax_check(data):

    with TemporaryDirectory() as tmp:

        path = Path(tmp) / "app.mjs"
        path.write_bytes(data)

        subprocess.run(
            ["node", "--check", str(path)],
            check=True,
            timeout=60
        )

print()
print("=" * 72)
print("12.5 - CANONICAL NAVIGATION INSTALLATION")
print("=" * 72)

# ============================================================
# 1. RECONCILE THE EXACT QUALIFIED CANDIDATE
# ============================================================

gate_path = reports / (
    "PHASE12_5_CANONICAL_NAVIGATION_QUALIFICATION_"
    "20261215_172842_583877.json"
)

gate = load(gate_path)

check(
    "Canonical navigation qualification: 23/23",
    gate["status"] == "PASS_CANONICAL_NAVIGATION_CANDIDATE"
    and gate["assessment_complete"] is True
    and gate["checks_executed"] == 23
    and gate["checks_passed"] == 23
    and gate["checks_failed"] == 0
    and gate["failed_checks"] == []
)

browser = gate["browser_result"]

check(
    "Actual browser qualification: 14/14",
    browser["status"] == "PASS"
    and group_passed(browser["checks"], 14)
    and {
        x["name"].split(" ", 1)[0]
        for x in browser["checks"]
    } == {
        "N" + str(i).zfill(2)
        for i in range(1, 15)
    }
)

check(
    "Native preview qualification: 4/4",
    group_passed(gate["native_preview_checks"], 4)
    and gate["native_preview_fixture_qualified"] is True
)

check(
    "Native disk qualification: 5/5",
    group_passed(gate["native_disk_checks"], 5)
)

check(
    "Original-preview navigation requests eliminated",
    browser["previewRequests"] == []
    and gate["native_preview_trace"] == []
    and gate["original_preview_navigation_removed"] is True
)

check(
    "No unhandled browser errors",
    browser["errors"] == []
)

correction_path, correction = linked_report(
    gate["correction_report"],
    gate["correction_report_sha256"]
)

assessment_path, assessment = linked_report(
    correction["assessment_report"],
    correction["assessment_report_sha256"]
)

previous_path, previous = linked_report(
    gate["installation_report"],
    gate["installation_report_sha256"]
)

check(
    "Complete qualification lineage reconciled",
    correction["status"] ==
        "CANONICAL_NAVIGATION_CANDIDATE_PREPARED"
    and assessment["status"] ==
        "NAVIGATION_ASSESSMENT_CORRECTION_REQUIRED"
    and assessment["checks_failed"] == 6
    and gate["previous_failed_assessment"] ==
        assessment_path.name
    and assessment["installation_report"] ==
        previous_path.name
    and assessment["installation_report_sha256"] ==
        sha(previous_path.read_bytes())
)

check(
    "Previous installed baseline: 772 checks",
    previous["status"] ==
        "PASS_DOCUMENT_INTEGRITY_COORDINATED_INSTALLATION"
    and previous["installation_checks_passed"] == 70
    and previous["cumulative_successful_checks"] == 772
    and gate["previous_successful_checks"] == 772
)

check(
    "Previous installation journal committed",
    load(Path(previous["installation_journal"]))["state"]
        == "COMMITTED_LOCAL"
)

check(
    "Candidate remains uninstalled",
    gate["frontend_candidate_installed"] is False
    and correction["frontend_candidate_installed"] is False
    and gate["application_files_modified"] == 0
)

check(
    "Production activation prohibited",
    all(
        item["production_activation"] is False
        for item in [gate, correction, assessment, previous]
    )
)

# ============================================================
# 2. VERIFY INSTALLED SOURCE AND CANDIDATE
# ============================================================

old_front = front.read_bytes()
old_back = back.read_bytes()
old_preview = preview.read_bytes()

protected = dict(gate["protected_files"])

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

        assert path.is_file(), relative
        assert sha(path.read_bytes()) == expected, relative

verify_protected()

check("All protected application files verified", True)

check(
    "Installed frontend baseline verified",
    sha(old_front) == gate["frontend_sha256"]
        == correction["installed_frontend_sha256"]
        == previous["frontend_sha256"]
)

check(
    "Installed backend baseline verified",
    sha(old_back) == gate["backend_sha256"]
        == correction["installed_backend_sha256"]
        == previous["backend_sha256"]
)

candidate = Path(gate["frontend_candidate_path"]).resolve()

check(
    "Candidate path and identity verified",
    candidate.is_relative_to(
        (reports / "integrity_candidates").resolve()
    )
    and candidate.is_file()
    and candidate ==
        Path(correction["frontend_candidate_path"]).resolve()
)

new_front = candidate.read_bytes()

check(
    "Exact browser-qualified candidate verified",
    sha(new_front) == gate["frontend_candidate_sha256"]
        == correction["frontend_candidate_sha256"]
)

harness = reports / "integrity_harnesses" / (
    "phase12_5_canonical_navigation_qualification_"
    "20261215_172841_728984.py"
)

check(
    "Executed browser harness verified",
    sha(harness.read_bytes()) == (
        "e9c0d1707c1220757c17f0039a3fe566"
        "fc069274b72d683bedc3a721d3c7f06a"
    )
)

before = old_front.decode("utf-8-sig")
after = new_front.decode("utf-8-sig")

check(
    "Single canonical navigation implementation",
    after.count(
        "function lcPhase12NavigateDocumentV1("
    ) == 1
    and after.count(
        "async function loadAndRenderDocByIndex("
    ) == 1
)

check(
    "Three obsolete preview pathways removed",
    after.count("/api/files/preview") ==
        before.count("/api/files/preview") - 3
    and "W.loadAndRenderDocByIndex = async function"
        not in after
)

check(
    "Global compatibility entry preserved",
    after.count(
        "window.loadAndRenderDocByIndex = "
        "loadAndRenderDocByIndex;"
    ) == 1
)

check(
    "Previous and Next navigation controls preserved",
    all(
        after.count(anchor) == 1
        for anchor in [
            "loadAndRenderDocByIndex(currentIndex - 1)",
            "loadAndRenderDocByIndex(currentIndex + 1)"
        ]
    )
)

check(
    "Dropdown and document-info callbacks connected",
    "// LC_PHASE12_NAVIGATION_DROPDOWN_V1_BEGIN" in after
    and "(i) => lcPhase12NavigateDocumentV1(i)," in after
)

def component(source, name):

    begin = "// LC_PHASE12_" + name + "_V2_BEGIN"
    end = "// LC_PHASE12_" + name + "_V2_END"

    assert source.count(begin) == 1, begin
    assert source.count(end) == 1, end

    a = source.index(begin)
    b = source.index(end, a) + len(end)

    return source[a:b]

components = [
    "CHANGE_DRIVEN_CORE",
    "EVENT_BRIDGE",
    "TRANSPORT_BINDING",
    "RESTORE_BASELINE",
    "ACTIVATION_COMPOSITION",
    "LEGACY_TIMER_RETIREMENT",
    "LIVE_RUNTIME"
]

for name in components:

    check(
        name + " preserved",
        component(before, name) == component(after, name)
    )

syntax_check(new_front)

check("Qualified frontend JavaScript syntax", True)

# ============================================================
# 3. VERIFIED BACKUP AND RECOVERY JOURNAL
# ============================================================

timestamp = datetime.datetime.now(
    datetime.timezone.utc
).strftime("%Y%m%d_%H%M%S_%f")

backup_dir = reports / "integrity_backups" / (
    "phase12_5_canonical_navigation_" + timestamp
)

backup_dir.mkdir(parents=True, exist_ok=False)

backup = backup_dir / "app.js.before.bak"

atomic_write(backup, old_front)

check(
    "Frontend rollback backup verified",
    backup.read_bytes() == old_front
)

journal_path = backup_dir / "installation_journal.json"

journal = {
    "phase": "12.5",
    "operation": "canonical_navigation_installation",
    "state": "PREPARED",
    "frontend": str(front),
    "frontend_backup": str(backup),
    "frontend_original_sha256": sha(old_front),
    "frontend_candidate_sha256": sha(new_front),
    "backend_sha256": sha(old_back),
    "native_preview_sha256": sha(old_preview),
    "qualification_report": gate_path.name,
    "qualification_report_sha256": sha(gate_path.read_bytes()),
    "production_activation": False
}

def journal_state(state):

    journal["state"] = state
    write_json(journal_path, journal)

    assert load(journal_path) == journal

journal_state("PREPARED")

check("Recovery journal prepared", True)

report_path = reports / (
    "PHASE12_5_CANONICAL_NAVIGATION_INSTALLATION_"
    + timestamp + ".json"
)

# ============================================================
# 4. INSTALL AND VERIFY
# ============================================================

verify_protected()

assert front.read_bytes() == old_front
assert back.read_bytes() == old_back
assert preview.read_bytes() == old_preview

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

    syntax_check(front.read_bytes())

    check("Installed frontend JavaScript syntax", True)

    check(
        "Installed frontend matches browser-qualified hash",
        sha(front.read_bytes()) ==
            gate["frontend_candidate_sha256"]
    )

    check(
        "Backend autosave implementation unchanged",
        back.read_bytes() == old_back
    )

    check(
        "Native original-preview endpoint unchanged",
        preview.read_bytes() == old_preview
    )

    verify_protected(include_front=False)

    check("All non-target protected files unchanged", True)

    check(
        "Candidate and rollback backup preserved",
        candidate.read_bytes() == new_front
        and backup.read_bytes() == old_front
    )

    installed = front.read_bytes().decode("utf-8-sig")

    check(
        "Canonical navigation markers verified",
        installed.count(
            "// LC_PHASE12_CANONICAL_NAVIGATION_V1_BEGIN"
        ) == 1
        and installed.count(
            "// LC_PHASE12_CANONICAL_NAVIGATION_V1_END"
        ) == 1
    )

    for name in [
        "CHANGE_DRIVEN_CORE",
        "TRANSPORT_BINDING",
        "LEGACY_TIMER_RETIREMENT"
    ]:

        check(
            "Installed " + name + " preserved",
            component(installed, name) ==
                component(before, name)
        )

    updated_protected = {
        relative: expected
        for relative, expected in protected.items()
        if (root / relative).resolve() != front.resolve()
    }

    updated_protected[
        front.relative_to(root).as_posix()
    ] = sha(new_front)

    record = {
        "phase": "12.5",

        "status":
            "PASS_CANONICAL_NAVIGATION_INSTALLATION",

        "qualification_report": gate_path.name,

        "qualification_report_sha256":
            sha(gate_path.read_bytes()),

        "correction_report": correction_path.name,

        "correction_report_sha256":
            sha(correction_path.read_bytes()),

        "previous_installation_report": previous_path.name,

        "previous_installation_report_sha256":
            sha(previous_path.read_bytes()),

        "previous_successful_checks": 795,

        "installation_checks_passed": len(checks),

        "cumulative_successful_checks":
            795 + len(checks),

        "frontend_sha256": sha(new_front),
        "backend_sha256": sha(old_back),
        "native_preview_sha256": sha(old_preview),

        "frontend_backup": str(backup),
        "frontend_backup_sha256": sha(old_front),
        "installation_journal": str(journal_path),

        "frontend_candidate_installed": True,
        "backend_unchanged": True,

        "actual_browser_candidate_evidence_preserved": True,
        "canonical_navigation_installed": True,
        "original_preview_navigation_removed": True,

        "native_preview_endpoint_preserved": True,
        "scheduler_preserved": True,
        "revision_transport_preserved": True,

        "document_info_callback_consolidated": True,
        "document_info_actual_ui_qualified": False,
        "actual_browser_rerun_during_installation": False,

        "complete_native_upload_workflow_qualified": False,
        "customer_authorization_qualified": False,

        "protected_files": updated_protected,
        "checks": checks,

        "application_files_modified": 1,
        "phase12_5_integration_gate_passed": False,
        "production_activation": False
    }

    write_json(report_path, record)

    assert load(report_path) == record

    journal_state("COMMITTED_LOCAL")

except BaseException:

    print("[ROLLBACK] Installation failed.", flush=True)

    if started:

        try:

            recovery = backup.read_bytes()

            assert sha(recovery) == sha(old_front)

            atomic_write(front, recovery)

            assert front.read_bytes() == old_front

            print("[ROLLBACK PASS] Original frontend restored.")

        except BaseException as error:

            journal["rollback_error"] = str(error)

            journal_state("MANUAL_RECOVERY_REQUIRED")

            print("[CRITICAL] Keep Uvicorn stopped.")
            print("BACKUP:", backup)

            raise

    if report_path.exists():
        report_path.unlink()

    journal_state("ROLLED_BACK")

    verify_protected()

    raise

print()
print("=" * 72)
print("12.5 CANONICAL NAVIGATION INSTALLATION: PASS")
print("=" * 72)

print("Previous successful checks: 795")
print("Installation checks:", len(checks))
print("Cumulative successful checks:", 795 + len(checks))

print()
print("Canonical navigation: INSTALLED")
print("Original-preview navigation: RETIRED")
print("Native original-preview endpoint: PRESERVED")
print("Backend autosave: UNCHANGED")
print("Centralized scheduler: PRESERVED")
print("Revision transport: PRESERVED")

print()
print("Application files modified: 1")
print("Other protected files: UNCHANGED")
print("Remaining document-info UI gate: READY")
print("Production activation: NO-GO")

print()
print("BACKUP:", backup_dir)
print("JOURNAL:", journal_path)
print("REPORT:", report_path)
print("=" * 72)
from pathlib import Path
from datetime import datetime, timezone
import ast
import hashlib
import json
import os
import sys
import uuid

assert sys.flags.optimize == 0

root = Path.cwd().resolve()
reports = root / "certification_reports/phase12"

back = root / "backend/server/routes/workspace_autosave.py"
front = root / "frontend/public/assets/js/app.js"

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

def write_json(path, record):
    atomic_write(
        path,
        json.dumps(record, indent=2).encode("utf-8")
    )

    assert load(path) == record

print("=" * 72)
print("12.11A1 - PROTECTED INSTALLATION AND INTEGRATION GATE")
print("=" * 72)

# ============================================================
# 1. RECONCILE COMPLETE QUALIFICATION
# ============================================================

qpath = reports / (
    "PHASE12_11A1_SCHEMA_QUALIFICATION_"
    "20261216_184613_585080.json"
)

qraw = qpath.read_bytes()
q = load(qpath)

check(
    "Complete native qualification: 24/24",
    q["status"] ==
        "PASS_DOCUMENT_SCHEMA_CORRECTION_CANDIDATE"
    and q["checks_executed"] == 24
    and q["checks_passed"] == 24
    and q["checks_failed"] == 0
    and len(q["checks"]) == 24
    and all(x["status"] == "PASS" for x in q["checks"])
)

check(
    "All twenty-four qualification scenarios verified",
    {
        x["name"].split(" ", 1)[0]
        for x in q["checks"]
    } == {
        "P" + str(i).zfill(2)
        for i in range(1, 25)
    }
)

check(
    "Schema correction and legacy compatibility verified",
    set(q["corrected_fields"]) == {"ext", "code"}
    and q["native_candidate_backend_tested"] is True
    and q["legacy_document_compatibility_tested"] is True
)

assessment_path = reports / (
    "PHASE12_11A_NATIVE_PERSISTENCE_"
    "20261216_182649_654519.json"
)

assessment_raw = assessment_path.read_bytes()
assessment = load(assessment_path)

check(
    "Original P05 failure and assessment lineage reconciled",
    q["assessment_report"] == assessment_path.name
    and sha(assessment_raw) == q["assessment_report_sha256"]
    and assessment["checks_executed"] == 22
    and assessment["checks_passed"] == 21
    and assessment["checks_failed"] == 1
    and {
        x["name"].split(" ", 1)[0]
        for x in assessment["checks"]
        if x["status"] == "FAIL"
    } == {"P05"}
)

gate_path = reports / (
    "PHASE12_10_FINAL_INTEGRATION_GATE_"
    "20261216_180845_473720.json"
)

gate_raw = gate_path.read_bytes()
gate = load(gate_path)

check(
    "Previous integration lineage and 1163 checks reconciled",
    q["previous_gate"] == gate_path.name
    and assessment["previous_gate"] == gate_path.name
    and sha(gate_raw) ==
        q["previous_gate_sha256"] ==
        assessment["previous_gate_sha256"]
    and gate["phase12_10_integration_gate_passed"] is True
    and gate["cumulative_successful_checks"] == 1139
    and q["previous_successful_checks"] == 1139
    and 1139 + q["checks_passed"] == 1163
)

check(
    "Qualification boundaries preserved",
    q["backend_candidate_installed"] is False
    and q["application_files_modified"] == 0
    and q["customer_data_modified"] is False
    and q["production_activation"] is False
)

# ============================================================
# 2. VERIFY APPLICATION BASELINE
# ============================================================

protected = gate["protected_files"]

check(
    "Protected application baseline reconciled",
    protected == q["protected_files"]
        == assessment["protected_files"]
)

def verify_protected(skip_back=False):
    for relative, expected in protected.items():

        path = (root / relative).resolve()

        assert path.is_relative_to(root), relative
        assert path.is_file(), relative

        if skip_back and path == back.resolve():
            continue

        assert sha(path.read_bytes()) == expected, (
            "Protected source changed: " + relative
        )

verify_protected()

original = back.read_bytes()
front_raw = front.read_bytes()

check(
    "All installed application files verified",
    sha(original) == gate["backend_sha256"]
    and sha(front_raw) == gate["frontend_sha256"]
)

# ============================================================
# 3. VERIFY THE EXACT QUALIFIED CANDIDATE
# ============================================================

harness = reports / "testing_harnesses" / (
    "phase12_11A1_schema_qualification_"
    "20261216_184559_824945.py"
)

harness_raw = harness.read_bytes()

check(
    "Executed qualification harness verified",
    sha(harness_raw) ==
        "0da573083dff41d47cbe928e3c2e531f9"
        "cb0d2690f1e3e5a0839f9160ccff078"
)

candidate = Path(
    q["backend_candidate_path"]
).resolve()

expected_candidate = reports / "testing_candidates" / (
    "workspace_autosave.phase12_11A1_"
    "20261216_184559_824945.candidate"
)

check(
    "Exact qualified backend candidate located",
    candidate == expected_candidate.resolve()
)

replacement = candidate.read_bytes()

check(
    "Exact qualified backend candidate hash verified",
    sha(replacement) ==
        q["backend_candidate_sha256"] ==
        "1812678a4c9449ea118a0a9018161d4c6"
        "e541bd36ea562a4c418c7904bb78630"
    and sha(replacement) in
        harness_raw.decode("utf-8-sig")
)

# Independently reconstruct the two-field correction.
# Reject installation if any other source change is detected.

source = original.decode("utf-8-sig")
tree = ast.parse(source)

models = [
    node for node in tree.body
    if isinstance(node, ast.ClassDef)
    and node.name == "AutosaveDocument"
]

assert len(models) == 1

model = models[0]

fields = {
    node.target.id
    for node in model.body
    if isinstance(node, ast.AnnAssign)
    and isinstance(node.target, ast.Name)
}

assert fields == {
    "document_id",
    "title",
    "filename",
    "html",
    "text",
    "metadata"
}

metadata_nodes = [
    node for node in model.body
    if isinstance(node, ast.AnnAssign)
    and isinstance(node.target, ast.Name)
    and node.target.id == "metadata"
]

assert len(metadata_nodes) == 1

anchor = metadata_nodes[0]

lines = source.splitlines(keepends=True)

offset = sum(
    len(line)
    for line in lines[:anchor.lineno - 1]
)

indent = " " * anchor.col_offset

nl = "\r\n" if "\r\n" in source else "\n"

addition = "".join(
    indent + field + ': str = ""' + nl
    for field in ("ext", "code")
)

expected_source = (
    source[:offset] +
    addition +
    source[offset:]
)

expected_raw = expected_source.encode(
    "utf-8-sig"
    if original.startswith(b"\xef\xbb\xbf")
    else "utf-8"
)

check(
    "Only ext and code declarations added",
    replacement == expected_raw
)

corrected_tree = ast.parse(
    replacement.decode("utf-8-sig")
)

corrected_model = next(
    node for node in corrected_tree.body
    if isinstance(node, ast.ClassDef)
    and node.name == "AutosaveDocument"
)

corrected_fields = {
    node.target.id
    for node in corrected_model.body
    if isinstance(node, ast.AnnAssign)
    and isinstance(node.target, ast.Name)
}

compile(replacement, str(back), "exec")

check(
    "Complete corrected document model and backend syntax verified",
    corrected_fields == fields | {"ext", "code"}
)

# ============================================================
# 4. PREPARE ROLLBACK PROTECTION
# ============================================================

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup_dir = reports / "testing_backups" / (
    "phase12_11A1_" + stamp
)

backup_dir.mkdir(parents=True, exist_ok=False)

backup = backup_dir / "workspace_autosave.py.before.bak"

atomic_write(backup, original)

check(
    "Backend rollback backup verified",
    backup.read_bytes() == original
)

journal_path = backup_dir / "installation_journal.json"

journal = {
    "phase": "12.11A1",
    "state": "PREPARED",
    "target": str(back),
    "backup": str(backup),
    "original_sha256": sha(original),
    "candidate_sha256": sha(replacement),
    "qualification_report": qpath.name,
    "qualification_report_sha256": sha(qraw),
    "production_activation": False
}

def journal_state(state):
    journal["state"] = state
    write_json(journal_path, journal)

journal_state("PREPARED")

check("Installation recovery journal prepared", True)

report_path = reports / (
    "PHASE12_11A_FINAL_INTEGRATION_GATE_" +
    stamp + ".json"
)

assert not report_path.exists()

# ============================================================
# 5. INSTALL AND VERIFY
# ============================================================

verify_protected()

assert back.read_bytes() == original
assert candidate.read_bytes() == replacement

try:

    journal_state("INSTALLING")

    atomic_write(back, replacement)

    check(
        "Exact qualified document schema installed",
        back.read_bytes() == replacement
    )

    journal_state("INSTALLED_TESTING")

    verify_protected(skip_back=True)

    check(
        "All non-target protected application files unchanged",
        True
    )

    check(
        "Frontend autosave and restoration architecture preserved",
        front.read_bytes() == front_raw
    )

    check(
        "Backup, candidate and original evidence preserved",
        backup.read_bytes() == original
        and candidate.read_bytes() == replacement
        and qpath.read_bytes() == qraw
        and assessment_path.read_bytes() == assessment_raw
        and gate_path.read_bytes() == gate_raw
        and harness.read_bytes() == harness_raw
    )

    updated = dict(protected)

    updated[
        back.relative_to(root).as_posix()
    ] = sha(replacement)

    for relative, expected in updated.items():
        assert sha(
            (root / relative).read_bytes()
        ) == expected, relative

    check("Final installed application baseline verified", True)

    record = {
        "phase": "12.11A",
        "status": "PASS_PHASE12_11A_NATIVE_PERSISTENCE_GATE",

        "qualification_report": qpath.name,
        "qualification_report_sha256": sha(qraw),

        "assessment_report": assessment_path.name,
        "assessment_report_sha256": sha(assessment_raw),

        "previous_gate": gate_path.name,
        "previous_gate_sha256": sha(gate_raw),

        "harness_path": str(harness),
        "harness_sha256": sha(harness_raw),

        "previous_successful_checks": 1163,
        "candidate_qualification_checks_passed": 24,
        "final_integration_checks_passed": len(checks),
        "cumulative_successful_checks": 1163 + len(checks),

        "p05_document_field_correction_qualified": True,
        "document_extension_persistence_qualified": True,
        "document_code_persistence_qualified": True,
        "nested_metadata_persistence_qualified": True,
        "retained_engine_state_persistence_qualified": True,
        "decision_persistence_qualified": True,
        "legacy_document_compatibility_qualified": True,
        "historical_session_upgrade_qualified": True,

        "backend_candidate_installed": True,
        "installed_source_matches_qualified_candidate": True,
        "native_regression_rerun_during_installation": False,

        "frontend_sha256": sha(front_raw),
        "backend_sha256": sha(replacement),

        "backend_backup": str(backup),
        "backend_backup_sha256": sha(original),

        "protected_files": updated,
        "installation_journal": str(journal_path),
        "checks": checks,

        "application_files_modified": 1,
        "customer_data_modified": False,

        "actual_browser_roundtrip_qualified": False,
        "browser_crash_recovery_qualified": False,

        "phase12_11A_integration_gate_passed": True,
        "phase12_11A_scoped_native_certification_complete": True,

        "phase12_11_integration_gate_passed": False,
        "production_deployment_certified": False,
        "production_activation": False
    }

    write_json(report_path, record)

    journal_state("COMMITTED_LOCAL")

except BaseException:

    print("[ROLLBACK] Restoring original backend", flush=True)

    try:

        assert backup.read_bytes() == original

        current = back.read_bytes()

        assert current in (original, replacement), (
            "Unexpected external backend modification"
        )

        if current != original:
            atomic_write(back, original)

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
print("12.11A FINAL INTEGRATION GATE: PASS")
print("=" * 72)
print("P05 document-field deficiency: RESOLVED")
print("Document extension persistence: INSTALLED")
print("Document code persistence: INSTALLED")
print("Historical session compatibility: QUALIFIED")
print("Previous successful checks: 1163")
print("Final integration checks:", len(checks))
print("Cumulative successful checks:", 1163 + len(checks))
print("Application files modified: 1")
print("Other protected files: UNCHANGED")
print("Installation journal: COMMITTED_LOCAL")
print("12.11A: SCOPED NATIVE CERTIFICATION COMPLETE")
print("12.11B BROWSER ROUNDTRIP: READY")
print("PRODUCTION ACTIVATION: NO-GO")
print("REPORT:", report_path)
print("=" * 72)
& {
    $ErrorActionPreference = "Stop"
    Set-Location -LiteralPath "C:\Users\HP\Documents\LinkCraftor"

    $Listeners = @(Get-NetTCPConnection -State Listen -ErrorAction Stop |
        Where-Object { $_.LocalPort -eq 8001 })
    if ($Listeners.Count -ne 0) {
        throw "Port 8001 is occupied. Stop the local LinkCraftor server first."
    }
    Write-Host "[PASS] Port 8001 is clear." -ForegroundColor Green

    $Code = @'
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import shutil
import subprocess
import tempfile

root = Path.cwd().resolve()
reports = root / "certification_reports/phase12"
front = root / "frontend/public/assets/js/app.js"
back = root / "backend/server/routes/workspace_autosave.py"

r6_path = reports / "PHASE12_11C2B_R6_COMBINED_REGRESSION_20261218_012247_894215.json"
r5_path = reports / "PHASE12_11C2B_R5B_R4_CORRECTION_20261217_201526_087609.json"
candidate = reports / "testing_candidates/app.phase12_11C2B_R5B_R4_20261217_201437_995631.js"
harness = reports / "testing_harnesses/phase12_11C2B_R6_combined_regression_20261218_012227_296727.py"

old_hash = "8b6d2d437265c5030c5f2025419fac813b468d105918d56c5a81f6195eabc54d"
new_hash = "5646bfe5a33138754d1a8ad9130804bc3927249e5d59067fa905c5d2c47b81c1"
backend_hash = "1812678a4c9449ea118a0a9018161d4c6e541bd36ea562a4c418c7904bb78630"
harness_hash = "37836ada3d9c062b4818b736ed3555915a79d3df919f15d3f33b4b695ec19414"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def atomic_write(path, raw, preserve_mode=False):
    fd, name = tempfile.mkstemp(prefix=".lc_r7_", dir=str(path.parent))
    temp = Path(name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        if preserve_mode:
            shutil.copymode(path, temp)
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()

def encode(record):
    return (json.dumps(record, indent=2, ensure_ascii=True) + "\n").encode("utf-8")

def load(raw):
    return json.loads(raw.decode("utf-8-sig"))

print("=" * 72)
print("12.11C2B-R7 - PROTECTED LOCAL INSTALLATION")
print("=" * 72)

# 1. Exact candidate qualification and evidence lineage.
evidence = {p: p.read_bytes() for p in (r6_path, r5_path, candidate, harness)}
r6 = load(evidence[r6_path])
r5 = load(evidence[r5_path])
for record, count, expected_status in (
    (r6, 31, "PASS_C2B_COMBINED_RECOVERY_REGRESSION"),
    (r5, 26, "PASS_RECOVERED_EDITOR_RECONSTRUCTION_CANDIDATE"),
):
    require(record["status"] == expected_status, "Qualification status mismatch")
    require(record["checks_executed"] == record["checks_passed"] == count,
            "Qualification count mismatch")
    require(record["checks_failed"] == 0 and record["qualification_complete"] is True,
            "Incomplete qualification")
    require(len(record["checks"]) == count and
            all(c["status"] == "PASS" for c in record["checks"]),
            "Individual check evidence mismatch")
    require(record["accepted_checks"] == 1251 and record["application_files_modified"] == 0
            and record["candidate_installed"] is False and record["production_activation"] is False,
            "Unexpected qualification boundary")
    require(Path(record["candidate_path"]).resolve() == candidate.resolve()
            and record["candidate_sha256"] == new_hash, "Candidate identity mismatch")
require(r6["previous_r5b_qualification"] == r5_path.name, "R5B lineage mismatch")
require(r6["additional_regression_qualified"] is True
        and r6["application_candidate_changed"] is False, "R6 regression boundary mismatch")
require(sha(evidence[candidate]) == new_hash and sha(evidence[harness]) == harness_hash,
        "Candidate or harness fingerprint mismatch")
print("[PASS] Exact R5B 26/26 and R6 31/31 qualification reconciled")

# 2. Verify the installed application before making any change.
require(r6["protected_files"] == r5["protected_files"], "Protected baseline mismatch")
protected = {}
for relative, expected in r6["protected_files"].items():
    path = (root / relative).resolve()
    require(path.is_relative_to(root) and path.is_file(), f"Invalid protected file: {relative}")
    require(path not in protected, f"Duplicate protected path: {relative}")
    protected[path] = expected
require(protected.get(front.resolve()) == old_hash, "Frontend baseline fingerprint mismatch")
require(protected.get(back.resolve()) == backend_hash, "Backend baseline fingerprint mismatch")

def verify_sources(installed_hash):
    for path, expected in protected.items():
        required = installed_hash if path == front.resolve() else expected
        require(sha(path.read_bytes()) == required, f"Protected source changed: {path}")

def verify_evidence():
    for path, original in evidence.items():
        require(path.read_bytes() == original, f"Evidence changed: {path}")

verify_sources(old_hash)
verify_evidence()
subprocess.run(["node", "--check", str(candidate)], check=True, timeout=60)
print("[PASS] Installed source, backend, evidence and candidate syntax verified")

# 3. Prepare a durable backup and installation journal.
stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
folder = reports / ("PHASE12_11C2B_R7_INSTALLATION_" + stamp)
folder.mkdir()
backup = folder / "app.js.before_R7"
journal = folder / "installation_journal.json"
report = reports / ("PHASE12_11C2B_R7_PROTECTED_INSTALLATION_" + stamp + ".json")
original = front.read_bytes()
replacement = evidence[candidate]
require(sha(original) == old_hash, "Installed frontend changed before backup")
atomic_write(backup, original)
require(backup.read_bytes() == original, "Backup verification failed")

record = {
    "phase": "12.11C2B-R7",
    "state": "PREPARED",
    "status": "INSTALLATION_PENDING",
    "target": str(front),
    "backup": str(backup),
    "installation_journal": str(journal),
    "previous_r6_qualification": r6_path.name,
    "previous_r6_qualification_sha256": sha(evidence[r6_path]),
    "candidate_path": str(candidate),
    "candidate_sha256": new_hash,
    "harness_sha256": harness_hash,
    "previous_frontend_sha256": old_hash,
    "backend_sha256": backend_hash,
    "accepted_checks": 1251,
    "accepted_certification_checks_added": 0,
    "candidate_installed": False,
    "application_files_modified": 0,
    "customer_data_modified": False,
    "c2b_final_recertification_passed": False,
    "production_activation": False,
    "protected_files": r6["protected_files"],
}
atomic_write(journal, encode(record))
require(load(journal.read_bytes()) == record, "Prepared journal mismatch")
print("[PASS] Exact rollback backup and PREPARED journal verified")

# 4. Install only the qualified frontend; roll it back on failure.
attempted = False
try:
    verify_sources(old_hash)
    verify_evidence()
    attempted = True
    atomic_write(front, replacement, preserve_mode=True)
    require(front.read_bytes() == replacement, "Installed bytes mismatch")
    subprocess.run(["node", "--check", str(front)], check=True, timeout=60)
    verify_sources(new_hash)
    verify_evidence()
    require(backup.read_bytes() == original, "Rollback backup changed")

    updated = dict(r6["protected_files"])
    for relative in updated:
        if (root / relative).resolve() == front.resolve():
            updated[relative] = new_hash

    record.update(
        state="COMMITTED_LOCAL",
        status="PASS_C2B_R7_PROTECTED_INSTALLATION",
        candidate_installed=True,
        application_files_modified=1,
        installed_frontend_sha256=new_hash,
        protected_files=updated,
    )
    atomic_write(journal, encode(record))
    atomic_write(report, encode(record))
    require(load(report.read_bytes()) == record and load(journal.read_bytes()) == record,
            "Commit evidence mismatch")

except BaseException as exc:
    if attempted:
        try:
            require(front.is_file() and sha(front.read_bytes()) in (old_hash, new_hash),
                    "Unexpected concurrent frontend modification; manual recovery required")
            require(sha(backup.read_bytes()) == old_hash, "Rollback backup fingerprint mismatch")
            if sha(front.read_bytes()) != old_hash:
                atomic_write(front, backup.read_bytes(), preserve_mode=True)
            require(front.read_bytes() == original, "Rollback verification failed")
            record.update(state="ROLLED_BACK", status="INSTALLATION_ROLLED_BACK",
                          candidate_installed=False, application_files_modified=0,
                          protected_files=r6["protected_files"],
                          installed_frontend_sha256=old_hash, error=str(exc))
            atomic_write(journal, encode(record))
            if report.exists():
                atomic_write(report, encode(record))
            print("[PASS] Original frontend restored after installation failure")
        except BaseException as recovery_error:
            print("[FAIL] Automatic rollback could not be verified:", recovery_error)
            print("BACKUP:", backup)
            raise
    raise

print("[PASS] Qualified frontend atomically installed and syntax verified")
print("[PASS] All other protected files and prior evidence unchanged")
print("[PASS] Rollback backup retained")
print("R7: PASS - PROTECTED LOCAL INSTALLATION")
print("C2B FINAL RECERTIFICATION: PENDING")
print("C3: BLOCKED")
print("Application files modified: 1")
print("Accepted successful checks: 1251")
print("BACKUP:", backup)
print("JOURNAL:", journal)
print("REPORT:", report)
print("PRODUCTION ACTIVATION: NO-GO")
print("=" * 72)
'@

    $Code | & ".\.venv\Scripts\python.exe" -B -
    if ($LASTEXITCODE -ne 0) {
        throw "R7 stopped. Do not proceed to C2B recertification."
    }
}

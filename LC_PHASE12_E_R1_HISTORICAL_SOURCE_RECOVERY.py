"""Read-only acquisition of fingerprinted historical Phase 12 source.
No server operations, source edits, check acceptance, or Git checkout.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import subprocess
import shutil
import sys
import zipfile

E_PATH = "certification_reports/phase12/PHASE12_11E_FINAL_TESTING_GATE_20261221_015946_176159.json"
I_PATH = "certification_reports/phase12/PHASE12_11E_EVIDENCE_20261221_015946_176159/historical_performance_inventory.json"
SCAN_PATH = "certification_reports/phase12/PHASE12_AUTOSAVE_INVESTIGATION_20261211_192115.txt"
D2_PATH = "certification_reports/phase12/PHASE12_LIFECYCLE_D2_RESTORE_BASELINE_20261213_185007_044691.json"
EVIDENCE = {
    E_PATH: "2af2ba9c825012e148760d85100a823ddfecbe996addbd010c129f62a370fecc",
    I_PATH: "804a205caf6915f1367d70e08a2beaa489a31e50357fabbf21550991d94d1d68",
    SCAN_PATH: "bfd857b7cce4b86aef9960846394dda5de9bafa19cac38284f09f20e0b7e9260",
    D2_PATH: "6e7ac82322d360fe0516bf665b8cb6cbf609c48dc39a3d9ff415423a9d73c967",
}
# These four pins were recorded on Dec 11 BEFORE autosave changes.
CORE = {
    "frontend/public/assets/js/app.js": "ce5a3a8741e8254fdd34c322dc5ee0cacb5260c02c006bbe76a117578e17cb58",
    "backend/server/routes/workspace_autosave.py": "af101463734c72c9b865f989e5c7fbbe4619ac6422252f54071dcfd9a4948ccc",
    "backend/server/stores/workspace_session_store.py": "0b7de2db01d36f21d64c2ddf9ba3d712ee7c1881ee5109cbe25a43dfec85d77c",
    "frontend/public/index.html": "e4fcd4e62cd514d4f4a39def38882835d6038fd141f459e15eb4023735359270",
}
# Additional original scan pins and corroborated Dec 13 protected dependency pins.
SUPPLEMENTAL = {
    "backend/server/main.py": "ba662cfac52e12e7f5d51553baa328a60eaf8ce9a32b046d110983cc61410b8f",
    "backend/server/routes/files.py": "ded543bfe049714de5b801250331135db583a4aadc00802c4b14ec6327dabd20",
    "backend/server/stores/rebuild_governance.py": "9682d4f0f204ced136d4b53c05f689c4dcc0ca7d27c6acb58f3a9e42e3b46d85",
    "frontend/public/assets/js/features/buckets.js": "d03f2cb3c39927cda81694fa8eb49cddee1cbb1f2486ac114f8cbba5dedb922d",
    "frontend/public/assets/js/features/il-modal.js": "eece24760a8d82ca5dd2fdc09abcbd2f5998d13807dfe21a1a3c752aec08ec69",
    "frontend/public/assets/js/ui/rejections.js": "5579b79edcb1dc2fa98c6a1a8ad8bda904eb3e618181475ef23fbfab2cee6cef",
    "frontend/public/assets/js/app/api.js": "2762b5783c3aae1c41a2d74da0646216db0b1bf5135b835fdba6bf23af563eb2",
    "backend/server/pipelines/connect_domain/four_pipeline_activation_coordinator.py": "7f1fc58d1e7f64408b1fefb0d2b0bbfe9a001f7cef6bcffb30c0e5bae161d418",
}
PINS = {**CORE, **SUPPLEMENTAL}
MAX_BYTES = 32 * 1024 * 1024
SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__", ".cache",
        ".pytest_cache", ".mypy_cache", "data", "storage", "uploads",
        "workspaces", "customer_data", "logs", "secrets", "credentials"}

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def source_name(name, rel):
    n = name.lower()
    base = Path(rel).name.lower()
    stem = Path(base).stem
    return base in n or n.startswith(stem + ".") or n.startswith(stem + "_") or n.startswith(stem + "-")

def backup_name(name):
    n = name.lower()
    return any(x in n for x in ("backup", "rollback", "snapshot", "archive", "phase12", "phase_12", "evidence"))

def safe_file(p, root):
    try:
        return p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root)
    except OSError:
        return False

def find_sources(root):
    found, notes, near = {}, [], {}
    by_digest = {v:k for k,v in PINS.items()}
    def accept(raw, origin, candidates):
        digest = sha(raw)
        rel = by_digest.get(digest)
        if rel and rel not in found:
            found[rel] = (raw, origin)
            print("[PASS] Exact historical source:", rel, flush=True)
        elif not rel:
            for key in candidates:
                if key not in found:
                    near.setdefault(key, [])
                    if len(near[key]) < 25:
                        near[key].append({"location": origin, "sha256": digest})
    def inspect(p):
        if not safe_file(p, root):
            return
        candidates = [k for k in PINS if k not in found and source_name(p.name, k)]
        if not candidates:
            return
        try:
            if p.stat().st_size <= MAX_BYTES:
                accept(p.read_bytes(), p.relative_to(root).as_posix(), candidates)
        except OSError as exc:
            notes.append(str(exc))
    # Current path can itself be a matching unmodified dependency.
    for rel in PINS:
        inspect(root / rel)
    # Inspect actual repository source and certification/backup trees, not content stores.
    dirs = [root / "certification_reports", root / "frontend", root / "backend"]
    try:
        dirs += [p for p in root.iterdir() if p.is_dir() and backup_name(p.name) and p not in dirs]
    except OSError as exc:
        notes.append(str(exc))
    archives = []
    for p in root.iterdir():
        if safe_file(p, root):
            inspect(p)
            if p.suffix.lower() == ".zip" and backup_name(p.name):
                archives.append(p)
    def onerror(exc):
        notes.append(str(exc))
    for start in dirs:
        if not start.is_dir() or not start.resolve().is_relative_to(root):
            continue
        for dp, dn, fn in os.walk(start, followlinks=False, onerror=onerror):
            dn[:] = [n for n in dn if n.lower() not in SKIP and not (Path(dp)/n).is_symlink()]
            for name in fn:
                p = Path(dp)/name
                if p.suffix.lower() == ".zip" and backup_name(p.name) and safe_file(p, root):
                    archives.append(p)
                else:
                    inspect(p)
            if len(found) == len(PINS):
                break
        if len(found) == len(PINS):
            break
    # Inspect only relevant source-named entries; never extract archives to disk.
    for p in dict.fromkeys(archives):
        if len(found) == len(PINS):
            break
        try:
            with zipfile.ZipFile(p) as z:
                for info in z.infolist():
                    if info.is_dir() or info.file_size > MAX_BYTES:
                        continue
                    name = info.filename.replace("\\", "/").rsplit("/", 1)[-1]
                    matches = [k for k in PINS if k not in found and source_name(name, k)]
                    if matches:
                        accept(z.read(info), p.relative_to(root).as_posix()+"::"+info.filename, matches)
        except (OSError, RuntimeError, ValueError, zipfile.BadZipFile) as exc:
            notes.append(f"Archive {p.name}: {exc}")
    # Read local Git blobs by canonical paths, without checkout, fetch or modification.
    git = shutil.which("git")
    def git_read(*args, timeout=25):
        return subprocess.run([git, "-C", str(root), *args], capture_output=True, timeout=timeout, check=False)
    if git and (root / ".git").exists() and len(found) < len(PINS):
        for rel in PINS:
            if rel in found:
                continue
            try:
                output = git_read("log", "--all", "--format=%H", "--", rel)
                if output.returncode:
                    notes.append("Git history unavailable for "+rel)
                    continue
                # Only commits changing this specific path; no arbitrary tree traversal.
                for commit in output.stdout.decode("ascii", errors="replace").splitlines():
                    if len(commit) not in (40,64) or any(c not in "0123456789abcdef" for c in commit):
                        continue
                    blob = git_read("show", f"{commit}:{rel}")
                    if blob.returncode == 0 and len(blob.stdout) <= MAX_BYTES:
                        if sha(blob.stdout) == PINS[rel]:
                            accept(blob.stdout, f"git:{commit}:{rel}", [rel])
                            break
            except (OSError, subprocess.TimeoutExpired) as exc:
                notes.append(f"Git {rel}: {exc}")
    return found, notes, near

def main(root):
    print("="*72)
    print("12.11E-R1 - EXACT HISTORICAL SOURCE RECOVERY (READ ONLY)")
    print("PRODUCTION ACTIVATION: NO-GO")
    print("="*72)
    evidence = {}
    for rel, digest in EVIDENCE.items():
        p = root/rel
        if not safe_file(p, root):
            raise ValueError("Evidence missing: "+rel)
        raw = p.read_bytes()
        if sha(raw) != digest:
            raise ValueError("Evidence fingerprint mismatch: "+rel)
        evidence[rel] = raw
    e = json.loads(evidence[E_PATH])
    inventory = json.loads(evidence[I_PATH])
    if not (e["current_performance_pass"] is True and e["functional_evidence_verified"] is True
            and e["cumulative_accepted_checks"] == 1348 and e["retained_regression_checks"] == 166
            and e["historical_inventory_sha256"] == EVIDENCE[I_PATH]
            and len(e["current_checks"]) == 5 and all(x["status"] == "PASS" for x in e["current_checks"])
            and len(e["current_disk_checks"]) == 4 and all(x["pass"] is True for x in e["current_disk_checks"])
            and inventory["comparability_established"] is False):
        raise ValueError("E retained qualification does not match the reviewed evidence.")
    print("[PASS] Exact E evidence: 9/9 current checks; 166 retained regressions; 1348 accepted")
    # Ensure source pins really occur in the historical reports.
    scan = evidence[SCAN_PATH].decode("utf-8-sig",errors="replace")
    d2 = json.loads(evidence[D2_PATH])["protected_files"]
    for rel, digest in PINS.items():
        if f"FILE: {rel}\nSHA256: {digest}" not in scan.replace("\r\n","\n") and d2.get(rel)!=digest:
            raise ValueError("Uncorroborated historical source pin: "+rel)
    print("[PASS] All historical source fingerprints corroborated")
    found, notes, near = find_sources(root)
    missing = [rel for rel in PINS if rel not in found]
    critical_missing = [rel for rel in CORE if rel not in found]
    manifest = {
        "phase": "12.11E-R1", "status": "CORE_SOURCE_RECOVERED" if not critical_missing else "HISTORICAL_CORE_INCOMPLETE",
        "original_measurements_available": False, "historical_comparison_verified": False,
        "source_files": {rel: {"sha256":PINS[rel],"origin":origin,"archive_path":"historical/"+rel}
                         for rel, (raw, origin) in found.items()},
        "expected_source_pins":PINS, "missing_core":critical_missing,
        "missing_supplemental":[r for r in missing if r not in CORE],
        "nonmatching_candidate_inventory": {r:near.get(r,[]) for r in missing},
        "scan_notes":notes, "application_files_modified":0, "customer_data_modified":False,
        "accepted_new_checks":0, "cumulative_accepted_checks":1348,
        "production_activation":False,
        "scope_limit":"Dec 11 core source and pinned supplemental sources only; full historical runtime dependency equivalence and measurement are not yet established."
    }
    stamp=datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    out=root/f"LC_PHASE12_E_HISTORICAL_SOURCE_EVIDENCE_{stamp}.zip"
    with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for rel, raw in evidence.items():
            z.writestr("evidence/"+rel, raw)
        for rel,(raw,origin) in found.items():
            z.writestr("historical/"+rel,raw)
        z.writestr("historical_source_manifest.json", json.dumps(manifest,indent=2))
    with zipfile.ZipFile(out) as z:
        if z.testzip() is not None:
            raise ValueError("Evidence package CRC failure")
        for rel in found:
            if sha(z.read("historical/"+rel)) != PINS[rel]:
                raise ValueError("Evidence package source mismatch: "+rel)
    print(f"Core sources recovered: {len(CORE)-len(critical_missing)}/{len(CORE)}")
    print(f"Supplemental sources recovered: {len(SUPPLEMENTAL)-len(manifest['missing_supplemental'])}/{len(SUPPLEMENTAL)}")
    for rel in missing:
        print("[REVIEW] Exact historical copy not located:",rel)
    if notes:
        print("[REVIEW] Scan limitations recorded:",len(notes))
    print("[PASS] Verified evidence package created")
    print("Application source files modified: 0")
    print("Accepted checks: 1348 | 12.11E comparison: PENDING | 12.12: BLOCKED")
    print("UPLOAD FILE:",out)
    if os.name == "nt":
        subprocess.Popen(["explorer.exe",f"/select,{out}"])
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main(Path.cwd().resolve()))
    except Exception as exc:
        print("[REVIEW]",exc)
        sys.exit(2)

from pathlib import Path
from datetime import datetime, timezone
from importlib.machinery import PathFinder
import hashlib, json, zipfile

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

root = Path.cwd().resolve()
reports = root / "certification_reports/phase12"
folder = reports / "PHASE12_11C3_R4_INSTALLATION_20261218_170313_975117"
gate_path = reports / "PHASE12_11C3_R4_FINAL_QUALIFICATION_20261218_170313_975117.json"
journal = folder / "installation_journal.json"
script = root / "LC_PHASE12_C3_R4_WINDOWS_BROWSER_RECERTIFICATION.py"
front_rel = "frontend/public/assets/js/app.js"
front_hash = "d898ef2be36ba45a8dd7788af983db30a55c781977c8f6e722241685e7072215"
script_hash = "dc0e1ac920866df3bcecdfa767b7af9fb3ec74b0b656f889be04b4f8dfecae64"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def read(path):
    path = path.resolve()
    require(path.is_relative_to(root) and path.is_file(), f"Missing or unsafe path: {path}")
    return path.read_bytes()

def load(path):
    return json.loads(read(path).decode("utf-8-sig"))

gate = load(gate_path)
require(
    gate == load(journal) and gate["state"] == "COMMITTED_LOCAL"
    and gate["status"] == "PASS_C3_R4_FINAL_QUALIFICATION"
    and gate["c3_qualified"] is True and gate["c4_ready"] is True
    and gate["c5_ready"] is False and gate["production_activation"] is False
    and gate["accepted_certification_checks_added"] == 10
    and gate["cumulative_successful_checks"] == 1293
    and gate["installed_frontend_sha256"] == front_hash
    and gate["certification_script_sha256"] == script_hash
    and sha(read(script)) == script_hash,
    "C3 final certification or script lineage mismatch"
)
print("[PASS] C3 final installation and 1293 accepted checks verified")

protected = gate["protected_files"]
require(protected[front_rel] == front_hash, "Certified frontend identity mismatch")
for relative, expected in protected.items():
    require(sha(read(root / relative)) == expected, f"Protected file changed: {relative}")
print("[PASS] All certified source fingerprints verified")

files = [gate_path, journal]
expected_runs = {
    "legacy": (41, "PASS_C3_R3_INSTALLED_ISOLATED",
        reports / "PHASE12_11C3_R3_INSTALLATION_20261218_161022_703733/legacy.json"),
    "no_legacy": (27, "PASS_C3_R4_NO_LEGACY_REGRESSION", folder / "no_legacy.json")
}
for mode, (count, status, path) in expected_runs.items():
    run = gate["runs"][mode]
    raw = read(path)
    data = json.loads(raw.decode("utf-8-sig"))
    require(
        Path(run["path"]).resolve() == path.resolve()
        and sha(raw) == run["sha256"] and run["status"] == status
        and run["passed"] == run["expected"] == count
        and data["status"] == status and data["mode"] == mode
        and data["qualification_complete"] is True
        and data["checks_passed"] == data["checks_executed"] == len(data["checks"]) == count
        and data["checks_failed"] == 0
        and all(item["status"] == "PASS" for item in data["checks"])
        and data["installed_frontend_sha256"] == front_hash
        and data["protected_files"] == protected,
        f"C3 {mode} evidence mismatch"
    )
    files.append(path)
    print(f"[PASS] {mode}: {count}/{count} evidence verified")

files.extend(root / name for name in (
    front_rel, "backend/server/routes/workspace_autosave.py",
    "frontend/public/index.html", "frontend/public/assets/js/sidebar/docinfo.js"
))
spec = PathFinder.find_spec(
    "backend.server.stores.workspace_session_store",
    [str(root / "backend/server/stores")]
)
require(spec is not None and spec.origin is not None, "Native session-store source not resolved")
files.append(Path(spec.origin))

payload = {}
for path in files:
    path = path.resolve()
    rel = path.relative_to(root).as_posix()
    raw = read(path)
    if rel in protected:
        require(sha(raw) == protected[rel], f"Source changed during collection: {rel}")
    payload[rel] = raw
    print("[PASS] Collected", rel)

manifest = {
    "phase": "12.11C4",
    "accepted_checks": 1293,
    "files": {rel: sha(raw) for rel, raw in payload.items()},
    "application_files_modified": 0,
    "production_activation": False
}
stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
archive = root / f"LC_PHASE12_C4_EXACT_SOURCE_EVIDENCE_{stamp}.zip"
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for relative, raw in payload.items():
        z.writestr(relative, raw)
    z.writestr("evidence_manifest.json", json.dumps(manifest, indent=2))
    require(z.testzip() is None, "Evidence archive integrity failure")
with zipfile.ZipFile(archive) as z:
    for relative, raw in payload.items():
        require(z.read(relative) == raw and read(root / relative) == raw,
                f"Evidence/source verification failed: {relative}")
print("[PASS] Exact C4 source and C3 certification evidence collected")
print("Application files modified: 0")
print("UPLOAD FILE:", archive)

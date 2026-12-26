"""Phase 13.2.6/13.2.7 exact authority source acquisition.

Read-only scan for the existing customer-authentication and
workspace-authorization boundary. No application or customer data is changed.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import re
import zipfile

ROOT = Path(r"C:\Users\HP\Documents\LinkCraftor")
BACKEND = Path("backend/server")
EXCLUDE = {"__pycache__", "node_modules", ".git", "data", "logs", "tmp"}
PATTERNS = (
    re.compile(r"authorize_workspace|workspace_authori[sz]|customer_authori[sz]", re.I),
    re.compile(r"tenant.*workspace|workspace.*tenant|workspace.*access|access.*workspace", re.I),
    re.compile(r"authenticate|authentication|session|oidc|cognito|passkey|webauthn", re.I),
    re.compile(r"include_router|connection_status|LC_AUTHORIZED_CONNECTION_STATUS_ROUTE_READY", re.I),
)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def main() -> None:
    root = Path.cwd().resolve()
    require(os.name == "nt" and root == ROOT.resolve(),
            "Run this scanner from C:\\Users\\HP\\Documents\\LinkCraftor")
    backend = root / BACKEND
    require(backend.is_dir(), "backend\\server directory is missing")

    selected: dict[str, dict[str, object]] = {}
    for path in sorted(backend.rglob("*.py")):
        if EXCLUDE.intersection(path.parts):
            continue
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig", errors="replace")
        hits = []
        for number, line in enumerate(text.splitlines(), 1):
            if any(pattern.search(line) for pattern in PATTERNS):
                hits.append({"line": number, "text": line.strip()[:240]})
        if hits:
            rel = path.relative_to(root).as_posix()
            selected[rel] = {"sha256": sha(raw), "matches": hits}

    require("backend/server/main.py" in selected, "main.py was not located")
    require("backend/server/routes/connection_status_v1.py" in selected,
            "connection_status_v1.py was not located")

    exact_auth = []
    mounted_status = False
    trusted_authorizer = False
    for rel, entry in selected.items():
        for hit in entry["matches"]:
            line = str(hit["text"])
            if re.search(r"def\s+authorize_workspace|authorize_workspace\s*=", line):
                trusted_authorizer = True
                exact_auth.append({"file": rel, "line": hit["line"], "text": line})
            if "connection_status" in line and "include_router" in line:
                mounted_status = True

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    report_dir = root / "certification_reports" / "phase13" / f"PHASE13_2_6_7_AUTHORITY_SCAN_{stamp}"
    report_dir.mkdir(parents=True, exist_ok=False)
    archive = root / f"LC_PHASE13_2_6_7_AUTHORITY_SOURCE_{stamp}.zip"
    inventory = {
        "phase": "13.2.6/13.2.7",
        "source_files": selected,
        "exact_authorizer_candidates": exact_auth,
        "status_route_mounted": mounted_status,
        "trusted_authorizer_found": trusted_authorizer,
        "customer_authorization_qualified": False,
        "production_activation": False,
    }
    with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as bundle:
        for rel in sorted(selected):
            bundle.writestr("source/" + rel, (root / rel).read_bytes())
        bundle.writestr("source_inventory.json", json.dumps(inventory, indent=2))
    require(zipfile.is_zipfile(archive), "Authority source archive failed integrity")
    report = report_dir / "authority_scan.json"
    report.write_text(json.dumps({
        "phase": "13.2.6/13.2.7",
        "status": "READY_FOR_AUTHORITY_REVIEW",
        "files_collected": len(selected),
        "trusted_authorizer_found": trusted_authorizer,
        "status_route_mounted": mounted_status,
        "customer_authorization_qualified": False,
        "source_archive": str(archive),
        "source_archive_sha256": sha(archive.read_bytes()),
        "next_decision": "Compose only after a trusted customer authorizer is identified and qualified",
        "application_files_modified": 0,
        "customer_data_modified": 0,
        "production_activation": False,
    }, indent=2), encoding="utf-8")
    print(f"[PASS] Exact authority source scan completed: {len(selected)} source files")
    print(f"Trusted authorizer candidate found: {trusted_authorizer}")
    print(f"Connection-status route mounted: {mounted_status}")
    print("Customer authorization qualified: False")
    print("Application files modified: 0")
    print("CUSTOMER AUTHORITY INTEGRATION: REVIEW REQUIRED")
    print("UPLOAD FILE:", archive)
    print("REPORT:", report)
    print("PRODUCTION ACTIVATION: NO-GO")


if __name__ == "__main__":
    main()

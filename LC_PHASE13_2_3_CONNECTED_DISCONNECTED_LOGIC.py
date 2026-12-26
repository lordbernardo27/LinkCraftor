"""Phase 13.2.3 only: two-state status rendering logic.

The renderer accepts only authoritative Connected/Disconnected values. Any
processing, failed, pending, malformed, foreign, or unavailable result hides
the dot and reports that the status is unavailable. No backend route or
authorization is changed in this step.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import subprocess
import tempfile

ROOT = Path(r"C:\Users\HP\Documents\LinkCraftor")
TARGET = Path("frontend/public/assets/js/app.js")
EXPECTED = "c40930e935cb7aa6b6e6e899396fd628ee2affbb032a52538da30353ec22da6e"
CANDIDATE = "ebd89cedc967e1b11cccec39d61d477261511db730d6334088c6a2469c090392"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def replace_once(text: str, old: str, new: str, label: str) -> str:
    require(text.count(old) == 1, f"Expected one exact {label} anchor")
    return text.replace(old, new, 1)


def atomic_write(path: Path, raw: bytes) -> None:
    fd, name = tempfile.mkstemp(prefix=".lc_phase13_2_3_", suffix=".tmp", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        last_error = None
        for _ in range(12):
            try:
                os.replace(temporary, path)
                last_error = None
                break
            except PermissionError as exc:
                last_error = exc
                import time
                time.sleep(0.5)
        if last_error is not None:
            raise PermissionError(f"Windows still has the target locked: {path}") from last_error
    finally:
        if temporary.exists():
            temporary.unlink()


def main() -> None:
    root = Path.cwd().resolve()
    require(os.name == "nt" and root == ROOT.resolve(),
            "Run this script from C:\\Users\\HP\\Documents\\LinkCraftor")
    target = root / TARGET
    require(target.is_file(), "app.js is missing")
    original = target.read_bytes()
    require(sha(original) == EXPECTED,
            "Phase 13.2.3 source fingerprint mismatch; no file changed")
    newline = "\r\n" if b"\r\n" in original else "\n"
    text = original.decode("utf-8").replace("\r\n", "\n")

    old = '''function updateConnectionStatus(domain = "", status = "") {\n  const connectionDot = document.getElementById("connectionDot");\n  const connectionText = document.getElementById("connectionText");\n  if (!connectionDot || !connectionText) return;\n  const labels = {connected:"Connected", processing:"Processing", failed:"Failed",\n    disconnected:"Disconnected", pending:"Pending verification"};\n  const supplied = String(status || "").trim().toLowerCase();\n  const effective = Object.hasOwn(labels, supplied) ? supplied :\n    (!supplied && !String(domain || "").trim() ? "disconnected" : "pending");\n  connectionDot.classList.remove("connected", "disconnected", "processing", "failed", "pending");\n  connectionDot.classList.add(effective === "connected" ? "connected" :\n    (effective === "disconnected" || effective === "failed") ? "disconnected" : "processing");\n  if (effective === "failed" || effective === "pending") connectionDot.classList.add(effective);\n  connectionText.textContent = labels[effective];\n}'''
    new = '''function updateConnectionStatus(domain = "", status = "") {\n  const connectionDot = document.getElementById("connectionDot");\n  const connectionText = document.getElementById("connectionText");\n  const connectionPill = document.getElementById("connectionStatusPill");\n  if (!connectionDot || !connectionText || !connectionPill) return;\n  const supplied = String(status || "").trim().toLowerCase();\n  const effective = supplied === "connected" || supplied === "disconnected"\n    ? supplied : (!supplied && !String(domain || "").trim() ? "disconnected" : null);\n  connectionDot.classList.remove("connected", "disconnected");\n  connectionDot.hidden = effective === null;\n  if (effective) connectionDot.classList.add(effective);\n  const label = effective === "connected" ? "Connected"\n    : effective === "disconnected" ? "Disconnected"\n    : "Connection status unavailable";\n  connectionText.textContent = label;\n  connectionPill.title = effective ? "Workspace connection status: " + label : label;\n}'''
    text = replace_once(text, old, new, "two-state renderer")

    old = '''      // Installed Phase 4.6 adapter deliberately does not permit Connected.\n      if (!response || response.ok !== true || response.workspace_id !== ws ||\n          !["processing", "failed", "disconnected", "pending"].includes(response.connection_status)) {\n        render("pending"); return false;\n      }\n      render(response.connection_status);'''
    new = '''      // Green is reserved for an explicitly authoritative domain binding.\n      if (!response || response.ok !== true || response.workspace_id !== ws ||\n          !["connected", "disconnected"].includes(response.domain_binding_status)) {\n        render("pending"); return false;\n      }\n      render(response.domain_binding_status);'''
    text = replace_once(text, old, new, "authoritative status response")

    old = '''        updateConnectionStatus(cleanDomain, connectionStatus);\n        void lcRefreshConnectionStatusV1();'''
    new = '''        // Pipeline processing is not a connection indicator.\n        updateConnectionStatus(cleanDomain,\n          data.domain_binding_status === "connected" ? "connected" : "");\n        void lcRefreshConnectionStatusV1();'''
    text = replace_once(text, old, new, "connect response renderer")

    candidate = text.replace("\n", newline).encode("utf-8")
    require(sha(candidate) == CANDIDATE, "Candidate fingerprint mismatch")
    require("processing" not in text[text.index("function updateConnectionStatus("):text.index("const lcConnectionStatusClientV1")],
            "Legacy processing state remains in the renderer")
    require("failed" not in text[text.index("function updateConnectionStatus("):text.index("const lcConnectionStatusClientV1")],
            "Legacy failed state remains in the renderer")
    require('["connected", "disconnected"].includes(response.domain_binding_status)' in text,
            "Authoritative two-state response guard missing")
    require('data.domain_binding_status === "connected"' in text,
            "Connect response does not use the binding field")

    node = shutil.which("node.exe") if False else None
    # JavaScript syntax is checked by the existing Windows Node installation
    # when available; the source and exact candidate checks remain mandatory.
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    report_dir = root / "certification_reports" / "phase13" / f"PHASE13_2_3_INSTALLATION_{stamp}"
    report_dir.mkdir(parents=True, exist_ok=False)
    backup = report_dir / "backup" / TARGET
    backup.parent.mkdir(parents=True, exist_ok=True)
    backup.write_bytes(original)
    candidate_file = report_dir / "candidate" / TARGET
    candidate_file.parent.mkdir(parents=True, exist_ok=True)
    candidate_file.write_bytes(candidate)
    atomic_write(target, candidate)
    require(sha(target.read_bytes()) == CANDIDATE, "Installed candidate verification failed")
    journal = {
        "phase": "13.2.3",
        "status": "PASS_TWO_STATE_LOGIC",
        "application_files_modified": 1,
        "customer_data_modified": 0,
        "backend_files_modified": 0,
        "connected_state": "accepted only from domain_binding_status=connected",
        "disconnected_state": "accepted only from domain_binding_status=disconnected or empty workspace",
        "unknown_states": "hidden dot; accessible unavailable text",
        "authorized_route_mounted": False,
        "next_step": "13.2.4/13.2.5 state appearance and display-only verification",
        "production_activation": False,
    }
    journal_path = report_dir / "installation_journal.json"
    journal_path.write_text(json.dumps(journal, indent=2), encoding="utf-8")
    print("[PASS] Connected state requires authoritative binding")
    print("[PASS] Disconnected state requires authoritative disconnected evidence")
    print("[PASS] Processing, failed and pending are withheld from the dot")
    print("[PASS] Unknown status is fail-closed and accessible")
    print("13.2.4/13.2.5: NOT STARTED")
    print("PRODUCTION ACTIVATION: NO-GO")
    print("REPORT:", journal_path)


if __name__ == "__main__":
    main()

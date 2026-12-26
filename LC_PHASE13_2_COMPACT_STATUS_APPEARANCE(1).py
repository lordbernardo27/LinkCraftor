"""Phase 13.2.1/13.2.2 only: compact status-dot appearance and placement.

This script does not change status interpretation, backend authorization, or
the canonical Connect Domain workflow. It is the visual step only.
"""
from __future__ import annotations

from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
import hashlib
import json
import os
import tempfile
import time

ROOT = Path(r"C:\Users\HP\Documents\LinkCraftor")
TARGET = Path("frontend/public/index.html")
EXPECTED = "74aab9f145a0be09dc7448cb99b7ef22c9c96bffabaa54a479e64db84990431d"
CANDIDATE = "627df0fe09802072330a20eb2fe63a37d2edb797adb1f80893c3be69f5d71760"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def replace_once(text: str, old: str, new: str, label: str) -> str:
    require(text.count(old) == 1, f"Expected one exact {label} anchor")
    return text.replace(old, new, 1)


def atomic_write(path: Path, raw: bytes) -> None:
    fd, name = tempfile.mkstemp(prefix=".lc_phase13_2_", suffix=".tmp", dir=path.parent)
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
                time.sleep(0.5)
        if last_error is not None:
            raise PermissionError(
                f"Windows still has the target locked after retries: {path}"
            ) from last_error
    finally:
        if temporary.exists():
            temporary.unlink()


class IDs(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: dict[str, list[tuple[str, dict[str, str]]]] = {}

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.setdefault(values["id"], []).append((tag, values))


def main() -> None:
    root = Path.cwd().resolve()
    require(os.name == "nt" and root == ROOT.resolve(),
            "Run this script from C:\\Users\\HP\\Documents\\LinkCraftor")
    target = root / TARGET
    require(target.is_file(), "index.html is missing")
    original = target.read_bytes()
    require(sha(original) == EXPECTED,
            "Phase 13.1 source fingerprint mismatch; no file changed")

    newline = "\r\n" if b"\r\n" in original else "\n"
    text = original.decode("utf-8").replace("\r\n", "\n")

    old_css = """    .connection-status{\n      display:flex;\n      align-items:center;\n      gap:8px;\n      padding:9px 14px;\n      border:1px solid rgba(255,255,255,.08);\n      border-radius:999px;\n      background:#10243f;\n      font-size:13px;\n      font-weight:700;\n      color:#fff;\n    }\n\n    .connection-dot{\n      width:10px;\n      height:10px;\n      border-radius:999px;\n      display:inline-block;\n      background:var(--danger);\n    }\n\n    .connection-dot.connected{background:var(--green)}\n    .connection-dot.disconnected{background:var(--danger)}"""
    new_css = """    /* LC_PHASE13_COMPACT_CONNECTION_STATUS_V1 */\n    .connection-status{\n      position:relative;\n      display:inline-flex;\n      align-items:center;\n      justify-content:center;\n      width:24px;\n      height:24px;\n      flex:0 0 24px;\n      cursor:default;\n    }\n\n    .connection-dot{\n      width:10px;\n      height:10px;\n      flex:0 0 10px;\n      border-radius:50%;\n      display:inline-block;\n      background:transparent;\n    }\n\n    .connection-dot.connected{background:#22c55e}\n    .connection-dot.disconnected{background:#ef4444}\n    .connection-dot[hidden]{display:none}\n\n    #connectionText{\n      position:absolute; width:1px; height:1px; padding:0; margin:-1px;\n      overflow:hidden; clip:rect(0,0,0,0); clip-path:inset(50%);\n      white-space:nowrap; border:0;\n    }"""
    text = replace_once(text, old_css, new_css, "compact indicator CSS")

    old_actionbar = """  min-height:34px;\n  display:flex;\n  align-items:center;\n  gap:7px;\n  padding:0 11px;\n  border:1px solid rgba(148,163,184,.22);\n  border-radius:999px;\n  background:#0b1a31;\n  color:#f8fafc;\n  font-size:12px;\n  font-weight:750;\n  white-space:nowrap;"""
    new_actionbar = """  width:24px;\n  height:24px;\n  min-height:24px;\n  padding:0;\n  border:0;\n  background:transparent;\n  color:#f8fafc;"""
    text = replace_once(text, old_actionbar, new_actionbar, "header indicator layout")

    old_markup = """    <div class="lc-connection-wrap actionbar-connection" id="lcConnectionWrap">\n      <div\n        class="connection-status"\n        id="connectionStatusPill"\n        title="Workspace connection status"\n      >\n        <span id="connectionDot" class="connection-dot disconnected"></span>\n        <span id="connectionText">Disconnected</span>\n      </div>\n\n\n    </div>"""
    new_markup = """    <div class="lc-connection-wrap actionbar-connection" id="lcConnectionWrap">\n      <div\n        class="connection-status"\n        id="connectionStatusPill"\n        role="status"\n        aria-live="polite"\n        aria-atomic="true"\n        title="Workspace connection status"\n      >\n        <span id="connectionDot" class="connection-dot disconnected" aria-hidden="true"></span>\n        <span id="connectionText">Disconnected</span>\n      </div>\n    </div>"""
    text = replace_once(text, old_markup, new_markup, "status indicator markup")

    candidate = text.replace("\n", newline).encode("utf-8")
    require(sha(candidate) == CANDIDATE, "Compact indicator candidate fingerprint mismatch")

    parser = IDs()
    parser.feed(text)
    for ident in ("btnConnectDomain", "lcConnectionWrap", "connectionStatusPill",
                  "connectionDot", "connectionText"):
        require(len(parser.ids.get(ident, [])) == 1, f"Missing or duplicated UI identity: {ident}")
    require(parser.ids["btnConnectDomain"][0][0] == "button",
            "Connect Domain submission action was removed")
    pill = parser.ids["connectionStatusPill"][0][1]
    require(pill.get("role") == "status" and pill.get("aria-live") == "polite"
            and pill.get("aria-atomic") == "true", "Accessible status attributes missing")
    require(".connection-dot.connected{background:#22c55e}" in text
            and ".connection-dot.disconnected{background:#ef4444}" in text,
            "Two approved visual colors are missing")
    require("lc-switch-btn" not in text and "connectLaterModal" not in text,
            "Phase 13.1 obsolete control returned")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    report_dir = root / "certification_reports" / "phase13" / f"PHASE13_2_1_2_INSTALLATION_{stamp}"
    backup = report_dir / "backup" / TARGET
    report_dir.mkdir(parents=True, exist_ok=False)
    backup.parent.mkdir(parents=True, exist_ok=True)
    backup.write_bytes(original)
    candidate_file = report_dir / "candidate" / TARGET
    candidate_file.parent.mkdir(parents=True, exist_ok=True)
    candidate_file.write_bytes(candidate)
    atomic_write(target, candidate)
    require(sha(target.read_bytes()) == CANDIDATE, "Installed visual candidate verification failed")

    journal = {
        "phase": "13.2.1/13.2.2",
        "status": "PASS_VISUAL_CANDIDATE",
        "application_files_modified": 1,
        "customer_data_modified": 0,
        "backend_files_modified": 0,
        "connect_domain_action_preserved": True,
        "status_logic_changed": False,
        "authorized_status_route_changed": False,
        "next_step": "13.2.3 Connected and Disconnected state logic",
        "production_activation": False,
    }
    journal_path = report_dir / "installation_journal.json"
    journal_path.write_text(json.dumps(journal, indent=2), encoding="utf-8")
    print("[PASS] Compact status-dot design installed")
    print("[PASS] Status dot positioned in existing header")
    print("[PASS] Connect Domain action preserved")
    print("[PASS] Accessible status container preserved")
    print("13.2.3 state logic: NOT STARTED")
    print("PRODUCTION ACTIVATION: NO-GO")
    print("REPORT:", journal_path)


if __name__ == "__main__":
    main()

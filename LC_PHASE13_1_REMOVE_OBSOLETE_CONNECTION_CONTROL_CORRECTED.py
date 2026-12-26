"""Phase 13.1 only: remove obsolete connection-control UI.

This candidate deliberately does not implement the Phase 13.2 status-dot
redesign. It preserves the real Connect Domain submission button, its
frontend handler, the backend route, and the existing status renderer.
"""
from __future__ import annotations

from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
import hashlib
import json
import os
import shutil
import sys
import tempfile

ROOT = Path(r"C:\Users\HP\Documents\LinkCraftor")
TARGET = Path("frontend/public/index.html")
EXPECTED = "e4fcd4e62cd514d4f4a39def38882835d6038fd141f459e15eb4023735359270"
APP = Path("frontend/public/assets/js/app.js")
APP_EXPECTED = "c40930e935cb7aa6b6e6e899396fd628ee2affbb032a52538da30353ec22da6e"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def atomic_write(path: Path, raw: bytes) -> None:
    fd, name = tempfile.mkstemp(prefix=".lc_phase13_1_", suffix=".tmp", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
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


def remove_once(text: str, old: str, label: str) -> str:
    require(text.count(old) == 1, f"Expected one exact {label} anchor")
    return text.replace(old, "", 1)


def main() -> None:
    root = Path.cwd().resolve()
    require(os.name == "nt" and root == ROOT.resolve(),
            "Run this script from C:\\Users\\HP\\Documents\\LinkCraftor")

    target = root / TARGET
    app = root / APP
    require(target.is_file(), f"Missing target: {TARGET}")
    require(app.is_file(), f"Missing JavaScript source: {APP}")
    original = target.read_bytes()
    app_original = app.read_bytes()
    require(sha(original) == EXPECTED, "index.html fingerprint mismatch; no file changed")
    require(sha(app_original) == APP_EXPECTED, "app.js fingerprint mismatch; no file changed")

    newline = b"\r\n" if b"\r\n" in original else b"\n"
    text = original.decode("utf-8").replace("\r\n", "\n")
    toggle_css = text[text.index("<style>\n/* LC_CONNECTION_TOGGLE_UI_6_1 */"):]
    toggle_css = toggle_css[:toggle_css.index("</style>") + len("</style>")]
    text = remove_once(text, toggle_css, "obsolete toggle CSS")

    modal_css = text[text.index("<style>\n/* LC_CONNECT_LATER_SMALL_MODAL_6_2_FIX */"):]
    modal_css = modal_css[:modal_css.index("</style>") + len("</style>")]
    text = remove_once(text, modal_css, "obsolete connect-later CSS")

    modal = text[text.index("<!-- LC_CONNECT_LATER_SMALL_MODAL_6_2_FIX -->"):]
    modal = modal[:modal.index("<!-- LC_WORK_FOLDER_CONNECTION_BADGES_6_8 -->")]
    text = remove_once(text, modal, "obsolete connect-later modal")

    switch_rule = """\n.actionbar-connection .lc-switch-btn{\n  flex:0 0 auto;\n}\n"""
    text = remove_once(text, switch_rule, "obsolete actionbar switch rule")
    text = remove_once(
        text,
        "<!-- LC_CONNECTION_TOGGLE_UI_6_1 -->",
        "obsolete toggle marker",
    )
    text = text.replace(
        "<!-- Preserved for existing JavaScript compatibility. -->",
        "<!-- LC_PHASE13_STATUS_DISPLAY_PRESERVED -->",
        1,
    )

    candidate = text.replace("\n", newline.decode("ascii")).encode("utf-8")
    require(sha(candidate) == "74aab9f145a0be09dc7448cb99b7ef22c9c96bffabaa54a479e64db84990431d", "Candidate fingerprint mismatch")

    parsed = IDs()
    parsed.feed(text)
    for ident in ("btnConnectDomain", "lcConnectionWrap", "connectionStatusPill",
                  "connectionDot", "connectionText"):
        require(len(parsed.ids.get(ident, [])) == 1,
                f"Required UI identity missing or duplicated: {ident}")
    require(parsed.ids["btnConnectDomain"][0][0] == "button",
            "The real Connect Domain action was removed")
    require(not any(token in text for token in
                    ("lc-switch-btn", "connectLaterModal", "btnConnectLaterSubmit",
                     "btnConnectLaterCancel", "LC_CONNECTION_TOGGLE_UI_6_1",
                     "LC_CONNECT_LATER_SMALL_MODAL_6_2_FIX")),
            "Obsolete connection control remains")
    require("connectionStatusPill" in text and "connectionDot" in text,
            "Existing status display was removed; Phase 13.2 was changed early")
    require("connectLater" not in app_original.decode("utf-8"),
            "Unexpected obsolete popup handler exists in the exact app.js baseline")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    report_dir = root / "certification_reports" / "phase13" / f"PHASE13_1_INSTALLATION_{stamp}"
    backup = report_dir / "backup" / TARGET
    report_dir.mkdir(parents=True, exist_ok=False)
    backup.parent.mkdir(parents=True, exist_ok=True)
    backup.write_bytes(original)
    require(backup.read_bytes() == original, "Backup verification failed")

    journal = {
        "phase": "13.1",
        "status": "READY_TO_INSTALL",
        "target": TARGET.as_posix(),
        "original_sha256": EXPECTED,
        "candidate_sha256": sha(candidate),
        "application_files_modified": 0,
        "customer_data_modified": 0,
        "app_js_modified": False,
        "connect_domain_action_preserved": True,
        "phase_13_2_changed": False,
        "backend_changed": False,
        "checks": [
            "Exact source fingerprint verified",
            "Obsolete toggle CSS removed",
            "Obsolete connect-later popup removed",
            "Obsolete actionbar switch rule removed",
            "Connect Domain submission button preserved",
            "Existing status renderer and status IDs preserved",
            "No obsolete JavaScript listener exists in exact app.js baseline",
        ],
    }
    (report_dir / "installation_journal.json").write_text(
        json.dumps(journal, indent=2), encoding="utf-8"
    )
    candidate_path = report_dir / "candidate" / TARGET
    candidate_path.parent.mkdir(parents=True, exist_ok=True)
    candidate_path.write_bytes(candidate)

    require(sha(target.read_bytes()) == EXPECTED, "Target changed before installation")
    atomic_write(target, candidate)
    require(sha(target.read_bytes()) == sha(candidate), "Installed candidate verification failed")

    journal.update({
        "status": "PASS_PHASE13_1",
        "application_files_modified": 1,
        "installed_sha256": sha(candidate),
        "phase_13_2_started": False,
        "production_activation": False,
    })
    (report_dir / "installation_journal.json").write_text(
        json.dumps(journal, indent=2), encoding="utf-8"
    )
    print("[PASS] Exact Phase 13.1 source verified")
    print("[PASS] Obsolete Connect/Disconnect control removed")
    print("[PASS] Connect Domain submission action preserved")
    print("[PASS] Existing status indicator preserved for Phase 13.2")
    print("[PASS] Phase 13.1 complete: one frontend file modified")
    print("Phase 13.2: NOT STARTED")
    print("PRODUCTION ACTIVATION: NO-GO")
    print("REPORT:", report_dir / "installation_journal.json")


if __name__ == "__main__":
    main()

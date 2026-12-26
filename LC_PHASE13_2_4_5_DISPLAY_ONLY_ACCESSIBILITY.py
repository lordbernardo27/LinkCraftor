"""Phase 13.2.4/13.2.5: verify display-only status and accessibility.

Read-only qualification. No application source or customer data is modified.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import tempfile

ROOT = Path(r"C:\Users\HP\Documents\LinkCraftor")
INDEX = Path("frontend/public/index.html")
APP = Path("frontend/public/assets/js/app.js")
INDEX_EXPECTED = "627df0fe09802072330a20eb2fe63a37d2edb797adb1f80893c3be69f5d71760"
APP_EXPECTED = "ebd89cedc967e1b11cccec39d61d477261511db730d6334088c6a2469c090392"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def main() -> None:
    root = Path.cwd().resolve()
    require(os.name == "nt" and root == ROOT.resolve(),
            "Run this script from C:\\Users\\HP\\Documents\\LinkCraftor")
    index = root / INDEX
    app = root / APP
    require(sha(index.read_bytes()) == INDEX_EXPECTED,
            "13.2 visual source changed; no qualification performed")
    require(sha(app.read_bytes()) == APP_EXPECTED,
            "13.2.3 source changed; no qualification performed")

    html = index.read_text(encoding="utf-8-sig")
    js = app.read_text(encoding="utf-8-sig")
    require("id=\"connectionStatusPill\"" in html, "Status container missing")
    require("role=\"status\"" in html and "aria-live=\"polite\"" in html
            and "aria-atomic=\"true\"" in html, "Accessible status contract missing")
    require("id=\"connectionDot\"" in html and "aria-hidden=\"true\"" in html,
            "Decorative dot contract missing")
    require("id=\"btnConnectDomain\"" in html, "Connect Domain action missing")
    require("<button" not in html[html.index('id="connectionStatusPill"'):html.index('id="importCount"')],
            "Status region is interactive")
    require(".connection-dot.connected{background:#22c55e}" in html
            and ".connection-dot.disconnected{background:#ef4444}" in html,
            "Two visual states missing")
    require("connectionDot.hidden = effective === null" in js,
            "Unknown state is not withheld")

    node = shutil.which("node.exe") or shutil.which("node")
    require(node is not None, "Node.js is required for display-only qualification")
    harness = r'''const assert=require("node:assert/strict"),fs=require("node:fs");
const js=fs.readFileSync(process.argv[2],"utf8");
const a=js.indexOf("function updateConnectionStatus("),b=js.indexOf("const lcConnectionStatusClientV1 =",a);
assert(a>=0&&b>a);
const cls=new Set(["connection-dot"]),dot={hidden:true,classList:{remove:(...x)=>x.forEach(v=>cls.delete(v)),add:v=>cls.add(v)}};
const txt={textContent:""},pill={title:""};
const document={getElementById:id=>({connectionDot:dot,connectionText:txt,connectionStatusPill:pill})[id]};
const {updateConnectionStatus:render}=Function("document",js.slice(a,b)+"\nreturn {updateConnectionStatus};")(document);
render("x.example","connected");assert.equal(dot.hidden,false);assert.deepEqual([...cls],["connection-dot","connected"]);assert.equal(txt.textContent,"Connected");
render("x.example","disconnected");assert.equal(dot.hidden,false);assert.deepEqual([...cls],["connection-dot","disconnected"]);assert.equal(txt.textContent,"Disconnected");
for(const state of ["processing","failed","pending","unknown",""]){render("x.example",state);assert.equal(dot.hidden,true);assert.equal(txt.textContent,"Connection status unavailable");}
console.log("P13.2.4/13.2.5 PASS: display-only and accessible two-state renderer");
'''
    with tempfile.TemporaryDirectory(prefix="lc_phase13_2_4_5_") as temp:
        temp_path = Path(temp)
        harness_path = temp_path / "display_only_checks.cjs"
        app_path = temp_path / "app.mjs"
        harness_path.write_text(harness, encoding="utf-8")
        app_path.write_text(js, encoding="utf-8")
        syntax = subprocess.run([node, "--check", str(app_path)], capture_output=True,
                                text=True, timeout=30)
        require(syntax.returncode == 0, syntax.stderr or "JavaScript syntax failed")
        result = subprocess.run([node, str(harness_path), str(app_path)], capture_output=True,
                                text=True, timeout=30)
        require(result.returncode == 0, result.stdout + result.stderr)
        print(result.stdout.strip())

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    report_dir = root / "certification_reports" / "phase13" / f"PHASE13_2_4_5_QUALIFICATION_{stamp}"
    report_dir.mkdir(parents=True, exist_ok=False)
    report = report_dir / "qualification.json"
    report.write_text(json.dumps({
        "phase": "13.2.4/13.2.5",
        "status": "PASS_DISPLAY_ONLY_ACCESSIBILITY",
        "application_files_modified": 0,
        "customer_data_modified": 0,
        "checks": [
            "Status region has no interactive control",
            "Connected and Disconnected are the only visible dot states",
            "Unknown/background states hide the dot",
            "Accessible role, live region and atomic announcement verified",
            "Connect Domain action remains present",
        ],
        "next_step": "13.2.6/13.2.7 authoritative source integration",
        "production_activation": False,
    }, indent=2), encoding="utf-8")
    print("[PASS] Display-only behavior verified")
    print("[PASS] Accessible status description verified")
    print("Application files modified: 0")
    print("13.2.6/13.2.7: NOT STARTED")
    print("PRODUCTION ACTIVATION: NO-GO")
    print("REPORT:", report)


if __name__ == "__main__":
    main()

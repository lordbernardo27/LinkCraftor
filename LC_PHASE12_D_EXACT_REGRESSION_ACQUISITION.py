"""LinkCraftor 12.11D consolidated regression — exact-source and evidence preparation.
Read-only project inspection. Only a new ZIP is created in the project root.
No server launch, no customer data reads, no installation/production changes.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import runpy
import sys
import zipfile
import ast

C5_SCRIPT="LC_PHASE12_C5_LOST_ACKNOWLEDGEMENT_RECONCILIATION.py"
C5_SCRIPT_HASH="4c235570415cea39820c25831efbfda4a150f343270e654733918159c7d440ba"
C5_REPORT="certification_reports/phase12/PHASE12_11C5_LOST_ACKNOWLEDGEMENT_RECONCILIATION_20261218_211301_194055.json"
C5_DIR="certification_reports/phase12/PHASE12_11C5_INSTALLATION_20261218_211301_194055"
C3_SCRIPT="LC_PHASE12_C3_R4_WINDOWS_BROWSER_RECERTIFICATION.py"
C3_SCRIPT_HASH="dc0e1ac920866df3bcecdfa767b7af9fb3ec74b0b656f889be04b4f8dfecae64"
A_REPORT="PHASE12_11A_FINAL_INTEGRATION_GATE_20261216_190415_149921.json"
A_QUAL="PHASE12_11A1_SCHEMA_QUALIFICATION_20261216_184613_585080.json"
A_ASSESS="PHASE12_11A_NATIVE_PERSISTENCE_20261216_182649_654519.json"
A_HARNESS="phase12_11A1_schema_qualification_20261216_184559_824945.py"
A_HARNESS_HASH="0da573083dff41d47cbe928e3c2e531f9cb0d2690f1e3e5a0839f9160ccff078"
B_REPORT="PHASE12_11B_FINAL_INTEGRATION_GATE_20261216_191132_446980.json"
B_QUAL="PHASE12_11B_BROWSER_ROUNDTRIP_20261216_190808_766044.json"
B_HARNESS="phase12_11B_browser_roundtrip_20261216_190759_541842.py"
B_HARNESS_HASH="d3bb920951d03d0869d5805f5feb3412381878726f5f63c28b9b1444f53bee70"
R6_REPORT="PHASE12_11C2B_R6_COMBINED_REGRESSION_20261218_012247_894215.json"
R6_HASH="d3296b0dd23c43315ecf1c54da1f786184163d99efe65f9667bde1fa749d28e6"

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def loaded(raw):
    return json.loads(raw.decode("utf-8-sig"))

def inventory(root):
    root=root.resolve()
    reports=root/"certification_reports/phase12"
    content={}
    manifest={}
    def add(path,category,expected=None):
        path=(root/path).resolve() if not isinstance(path,Path) or not path.is_absolute() else path.resolve()
        require(path.is_relative_to(root) and path.is_file(),"Exact source/evidence unavailable: "+str(path))
        rel=path.relative_to(root).as_posix()
        raw=path.read_bytes()
        h=sha(raw)
        require(expected is None or h==expected,"Source/evidence fingerprint mismatch: "+rel)
        if rel in content:
            require(content[rel]==raw,"Source changed during collection: "+rel)
        else:
            content[rel]=raw
            manifest[rel]={"sha256":h,"bytes":len(raw),"category":category}
        return raw
    def report(path,category,expected=None):
        return loaded(add(path,category,expected))
    def verify_harness(gate,filename,expected):
        path=(reports/"testing_harnesses"/filename).resolve()
        require(Path(gate["harness_path"]).resolve()==path and gate["harness_sha256"]==expected,"Harness lineage mismatch: "+filename)
        add(path,"original_executed_harness",expected)
    script=root/C5_SCRIPT
    add(script,"prior_exact_installer",C5_SCRIPT_HASH)
    c5=runpy.run_path(str(script),run_name="lc_d_verified_c5")
    front=c5["FRONT_REL"];back=c5["BACK_REL"]
    protected={**c5["PROTECTED"],front:c5["NEW_FRONT"],back:c5["NEW_BACK"]}
    c5_report=root/C5_REPORT;folder=root/C5_DIR
    gate=report(c5_report,"c5_final_certificate")
    require(gate==report(folder/"installation_journal.json","c5_installation_journal") and
            gate["state"]=="COMMITTED_LOCAL" and gate["status"]=="PASS_C5_FINAL_QUALIFICATION" and
            gate["c4_qualified"] is True and gate["c5_qualified"] is True and
            gate["previous_accepted_checks"]==1310 and gate["accepted_certification_checks_added"]==19 and
            gate["cumulative_successful_checks"]==1329 and gate["application_files_modified"]==2 and
            gate["customer_data_modified"] is False and gate["production_activation"] is False and
            gate["certification_script_sha256"]==C5_SCRIPT_HASH and gate["protected_files"]==protected and
            gate["installed_frontend_sha256"]==gate["candidate_frontend_sha256"]==c5["NEW_FRONT"] and
            gate["installed_backend_sha256"]==gate["candidate_backend_sha256"]==c5["NEW_BACK"],
            "C5 committed final certificate or installation journal mismatch")
    for name,h in {**c5["PINS"],**protected}.items():
        add(name,"certified_source" if name in protected else "prior_certification_evidence",h)
    front_bytes=content[front];back_bytes=content[back]
    c5_files={folder/"app.js.before_C5":c5["OLD_FRONT"],
              folder/"workspace_autosave.py.before_C5":c5["OLD_BACK"],
              folder/"app.candidate.js":c5["NEW_FRONT"],
              folder/"backend.candidate.py":c5["NEW_BACK"]}
    require({str(p):h for p,h in c5_files.items()}==gate["prepared_files"],"C5 prepared file lineage mismatch")
    for p,h in c5_files.items():
        # Verify exact backups and candidates; no need to duplicate in ZIP.
        require(p.is_file() and sha(p.read_bytes())==h,"C5 backup or candidate fingerprint mismatch: "+p.name)
    tx=report(folder/"transaction_qualification.json","c5_native_transaction",gate["transaction_report_sha256"])
    require(tx==[{"name":n,"status":"PASS"} for n in c5["TX_NAMES"]],"C5 transaction inventory mismatch")
    job=report(folder/"windows_job_selftest.json","c5_windows_test_job",gate["job_selftest_sha256"])
    require(job["actual_process_exit_verified"] is True and job["job_active_processes_after"]==0,"C5 Windows job evidence incomplete")
    for mode,bc,dc in (("c4",12,5),("c5",9,6)):
        p=folder/mode/"browser_qualification.json"
        info=gate["runs"][mode]
        require(Path(info["path"]).resolve()==p.resolve() and info["browser_checks"]==bc and info["disk_checks"]==dc,
                "C5 run path or check count mismatch: "+mode)
        evidence=report(p,"c5_actual_browser_evidence",info["sha256"])
        require(c5["validate_run"](p.parent,evidence,mode,front_bytes,back_bytes)==info["sha256"],"C5 complete evidence failed: "+mode)
        # Served file includes actual app; verify it above, do not duplicate it.
    print("[PASS] C5 final certificate, 19 new checks, 17 C4 regression checks, 1329 accepted baseline and exact installed source",flush=True)

    c4_script=root/"LC_PHASE12_C4_SAFE_RECOVERY_RESOLUTION.py"
    add(c4_script,"prior_exact_installer",c5["C4_SCRIPT_HASH"])
    c4=runpy.run_path(str(c4_script),run_name="lc_d_verified_c4")
    cg=report(root/c5["C4_REPORT"],"c4_final_certificate",gate["c4_final_report_sha256"])
    cf=root/c5["C4_FOLDER"]
    require(cg==report(cf/"installation_journal.json","c4_installation_journal") and
            cg["state"]=="COMMITTED_LOCAL" and cg["status"]=="PASS_C4_FINAL_QUALIFICATION" and
            cg["cumulative_successful_checks"]==1310 and cg["accepted_certification_checks_added"]==17 and
            cg["production_activation"] is False and cg["certification_script_sha256"]==c5["C4_SCRIPT_HASH"],
            "C4 accepted lineage mismatch")
    cq=report(cf/"browser_qualification.json","c4_actual_browser_evidence",cg["isolated_report_sha256"])
    require(c4["validate_candidate_report"](cf,cq)==cg["isolated_report_sha256"],"C4 qualified browser evidence mismatch")
    print("[PASS] C4 and C3 preserved qualified evidence verified",flush=True)

    add(root/C3_SCRIPT,"original_executed_harness",C3_SCRIPT_HASH)
    r6=report(reports/R6_REPORT,"prior_combined_recovery_report",R6_HASH)
    require(r6["status"]=="PASS_C2B_COMBINED_RECOVERY_REGRESSION" and r6["checks_passed"]==31 and
            all(x["status"]=="PASS" for x in r6["checks"]),"Earlier combined recovery qualification incomplete")
    b=report(reports/B_REPORT,"b_final_certificate")
    require(b["status"]=="PASS_PHASE12_11B_BROWSER_ROUNDTRIP_GATE" and
            b["phase12_11B_integration_gate_passed"] is True and b["cumulative_successful_checks"]==1216 and
            b["customer_data_modified"] is False and b["production_activation"] is False and
            b["qualification_report"]==B_QUAL and b["previous_gate"]==A_REPORT,
            "B integration lineage mismatch")
    bq=report(reports/B_QUAL,"b_actual_browser_report",b["qualification_report_sha256"])
    require(bq["status"]=="PASS_EXTENDED_BROWSER_ROUNDTRIP" and bq["qualification_complete"] is True and
            bq["checks_executed"]==bq["checks_passed"]==len(bq["checks"])==19 and
            bq["checks_failed"]==0 and all(x["status"]=="PASS" for x in bq["checks"]) and
            bq["previous_gate_sha256"]==b["previous_gate_sha256"],"Original B browser inventory mismatch")
    verify_harness(b,B_HARNESS,B_HARNESS_HASH)
    a=report(reports/A_REPORT,"a_final_certificate",b["previous_gate_sha256"])
    require(a["status"]=="PASS_PHASE12_11A_NATIVE_PERSISTENCE_GATE" and
            a["phase12_11A_integration_gate_passed"] is True and a["cumulative_successful_checks"]==1183 and
            a["p05_document_field_correction_qualified"] is True and a["qualification_report"]==A_QUAL and
            a["assessment_report"]==A_ASSESS and a["production_activation"] is False,
            "A native acceptance lineage mismatch")
    aq=report(reports/A_QUAL,"a_native_candidate_report",a["qualification_report_sha256"])
    require(aq["status"]=="PASS_DOCUMENT_SCHEMA_CORRECTION_CANDIDATE" and
            aq["checks_executed"]==aq["checks_passed"]==len(aq["checks"])==24 and
            aq["checks_failed"]==0 and all(x["status"]=="PASS" for x in aq["checks"]),
            "Original A native inventory mismatch")
    assessment=report(reports/A_ASSESS,"a_initial_assessment",a["assessment_report_sha256"])
    require(assessment["checks_passed"]==21 and assessment["checks_failed"]==1 and
            {x["name"].split(" ",1)[0] for x in assessment["checks"] if x["status"]=="FAIL"}=={"P05"},
            "A original P05 assessment mismatch")
    verify_harness(a,A_HARNESS,A_HARNESS_HASH)
    print("[PASS] Exact accepted A native 24/24 and B actual Editor 19/19 test harnesses collected",flush=True)

    # Source-only following of explicit relative frontend JavaScript dependencies.
    # Existing protected source modules seed the traversal; no customer data files.
    public=(root/"frontend/public").resolve()
    jsroot=(public/"assets/js").resolve()
    pending=[(root/name).resolve() for name in protected if name.startswith("frontend/") and name.endswith(".js")]
    seen=set()
    unresolved=set()
    import_pattern=re.compile(r"""(?:\bfrom\s*|\bimport\s*(?:\(\s*)?)["'](\.{1,2}/[^"']+\.m?js)(?:\?[^"']*)?["']""")
    while pending:
        path=pending.pop()
        if path in seen:continue
        seen.add(path)
        require(path.is_relative_to(jsroot),"JavaScript source outside approved directory")
        raw=add(path,"explicit_frontend_dependency")
        for m in import_pattern.finditer(raw.decode("utf-8-sig",errors="replace")):
            dep=(path.parent/m[1]).resolve()
            if dep.is_relative_to(jsroot) and dep.is_file():pending.append(dep)
            else:unresolved.add(str(dep.relative_to(root)) if dep.is_relative_to(root) else m[1])
    print("[PASS] Actual frontend linking and imported JavaScript source boundaries collected:",len(seen),flush=True)

    # Discover exact backend decision route source via Python syntax, without
    # importing the app or touching runtime data; retain matching route files.
    routes=(root/"backend/server/routes").resolve()
    require(routes.is_dir(),"Native route directory missing")
    route_matches=[]
    for path in sorted(routes.rglob("*.py")):
        path=path.resolve()
        require(path.is_relative_to(routes),"Route source escaped approved boundary")
        raw=path.read_bytes()
        try:tree=ast.parse(raw,filename=str(path))
        except (SyntaxError,UnicodeError):continue
        matched=[]
        for node in ast.walk(tree):
            if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
            for dec in node.decorator_list:
                if not isinstance(dec,ast.Call) or not isinstance(dec.func,ast.Attribute) or dec.func.attr not in {"get","post","put","patch","delete","api_route"}:continue
                if not dec.args or not isinstance(dec.args[0],ast.Constant) or not isinstance(dec.args[0].value,str):continue
                route=dec.args[0].value
                if re.search(r"(?:^|/)(?:decision[s]?|rejection[s]?|link-decisions)(?:/|$)",route,re.I):
                    matched.append({"function":node.name,"decorator_path":route,"line":node.lineno})
        if not matched:
            for node in ast.walk(tree):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=="add_api_route" and node.args:
                    arg=node.args[0]
                    if isinstance(arg,ast.Constant) and isinstance(arg.value,str) and re.search(r"(?:^|/)(?:decision[s]?|rejection[s]?|link-decisions)(?:/|$)",arg.value,re.I):
                        matched.append({"function":"add_api_route","decorator_path":arg.value,"line":node.lineno})
        if matched:
            add(path,"discovered_native_decision_route")
            route_matches.append({"path":path.relative_to(root).as_posix(),"routes":matched})
    if route_matches:
        print("[PASS] Native decision route source candidates:",len(route_matches),flush=True)
    else:
        print("[REVIEW] No literal decision route matched; exact registration source will be included for inspection",flush=True)
    # Preserve actual route registration, when present at the exact known project boundary.
    add("backend/server/main.py","native_route_registration_source")
    for name,raw in content.items():
        require((root/name).read_bytes()==raw,"Source changed before archive: "+name)
    for p,h in c5_files.items():
        require(sha(p.read_bytes())==h,"C5 retained source changed: "+p.name)
    record={"phase":"12.11D","status":"SOURCE_EVIDENCE_COLLECTED_NOT_D_QUALIFIED",
            "cumulative_accepted_checks":1329,"new_accepted_checks":0,"application_files_modified":0,
            "customer_data_modified":False,"production_activation":False,"d_qualified":False,
            "prior_b_actual_link_decision_ui_creation_tested":b.get("actual_link_decision_ui_creation_tested"),
            "route_matches":route_matches,"unresolved_relative_module_references":sorted(unresolved),
            "files":manifest}
    return content,record

def main():
    root=Path.cwd().resolve()
    require(root==Path(r"C:\Users\HP\Documents\LinkCraftor").resolve(),"Run in the LinkCraftor main folder")
    require(Path(sys.executable).resolve()==(root/".venv/Scripts/python.exe").resolve(),"Use the LinkCraftor project virtual environment")
    require(sys.flags.optimize==0,"Run with assertions enabled")
    require(Path(__file__).resolve().parent==root,"Save script in LinkCraftor main folder")
    print("="*72)
    print("12.11D - CONSOLIDATED REGRESSION: EXACT SOURCE AND EVIDENCE")
    print("PRODUCTION ACTIVATION: NO-GO")
    print("="*72,flush=True)
    content,record=inventory(root)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    archive=root/("LC_PHASE12_D_EXACT_REGRESSION_EVIDENCE_"+stamp+".zip")
    created=False
    try:
        with archive.open("xb") as handle:
            created=True
        with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for name,raw in sorted(content.items()):z.writestr(name,raw)
            z.writestr("LC_PHASE12_D_EVIDENCE_MANIFEST.json",json.dumps(record,indent=2,ensure_ascii=True))
        with zipfile.ZipFile(archive,"r") as z:
            require(z.testzip() is None,"Archive CRC verification failed")
            require(set(z.namelist())==set(content)|{"LC_PHASE12_D_EVIDENCE_MANIFEST.json"},"Archive file inventory mismatch")
            for name,raw in content.items():
                require(z.read(name)==raw and (root/name).read_bytes()==raw,"Archive/source fingerprint mismatch: "+name)
            require(loaded(z.read("LC_PHASE12_D_EVIDENCE_MANIFEST.json"))==record,"Manifest roundtrip failed")
    except BaseException:
        if created:archive.unlink(missing_ok=True)
        raise
    print("[PASS] Verified exact source and accepted evidence package:",len(content),"files",flush=True)
    print("Application files modified: 0")
    print("Customer data modified: 0")
    print("Cumulative accepted checks: 1329")
    print("12.11D: SOURCE EVIDENCE READY; QUALIFICATION PENDING")
    print("12.11E: BLOCKED | PRODUCTION ACTIVATION: NO-GO")
    print("UPLOAD FILE:",archive,flush=True)

if __name__=="__main__":
    try:
        main()
    except Exception as e:
        print("[REVIEW]",str(e),flush=True)
        print("12.11D not qualified. No installation authorized.",flush=True)
        raise SystemExit(1)

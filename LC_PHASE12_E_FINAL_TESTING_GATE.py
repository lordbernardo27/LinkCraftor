# LinkCraftor 12.11E — final testing gate, independently verify D and measure installed autosave.
import os,sys,runpy,json,hashlib,re,base64,zlib,subprocess,time,traceback
from pathlib import Path
from datetime import datetime,timezone

RUNNER = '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'
SUITE = 'eNq9WFFv2zgSfs+vYPXgSoiiOk66ONiRF0nO7eaQdoskt4dDURi0RNu8yJRKUnF8Xv/3nSEpWbKdbXB3uDwENDVDDr+Z+WbIgU/VSiR+EA/XR0kulCYP8ZKLNF9G4/Ht9fjm88Po493Nwz/HHy8fRoOjh2iS59r3VMk1GzOhmfSCgVNN5ix5VPHXb2HK6UzkSvNExesF0xIG/fVmU0l+ihsSkROoPrLvcZZ8mVPFTnt/LSWdZGz0vaTZb6f1Rvo5RptrsTtG01s+ZckqydhvPb82SWmqWVv2I9O3/IldSZ7OjOzPEReqYIneqqUso6t4oeKhYEvyReYLrpgv46Fi+oEvWF5qX4YLFdQaIl+abQomp7lcUJGwCOZwyWkpEs1zQST7XnLJ/GfQnAVrPvXfPAd6LvMlGUmZSx+nB5sj4xNSq5VC88yfilDbnePTXrfbDdZHxOEl0thsdewEBss5z5hv5i7gq9mKLinXZCr8IJBMl1IM7Iw5qv++ixuTpjEeHjQlsF6feMd/u//1c6TAT2LGpyt/bYDtm/9+EOLJmNKq/xBVw2hBC/85HlrRUvWfIzsIFYTNeGEm7GgTBCEcRbNn3QfX+sEGcd3DwYSXL+iChVOBx9dytd4ea2DDLypKNffXRszt7H25vL/3NoE7MdpY5FL7a70qWN8zel54UAMwSahO5j4L1hZtiPtF3F7+w+XNrRcyRK1/byDyGR42efz9dxZsWoah+g8MiaIIpWB36w4GVuyBkXL16Fc2ydjBwNBU7914zMYoAKlZxZyM8sfQ+8CNNs2MPmFPPGUQqRBi9InyDFPN6GB8EBn9S+UI7N7mEhycw6KayhnT6Aq7v2MO4I28YOIfuXxUBU3YB4jGGzFKOSg5nWhZfRzzNHRziikFy8MMuL/Oljpx7wHzZpKbUHG6QafjYvHnCDCZcgmx2+m8cZMRmJOCXxozij61J1AtA3zCI+J9phooojonmQI2LD2UBq2wDdtJQTMmTUrYAQa1QxYdT9MKPgx160fIX1gYGbTmQgAt9sExLAsB/TkVM5bGU5opZjib1DQndez4hiCx1MLBE2dLJkcZsJxg8peHT7fx24uUP5Eko0rFXponJxJI3RteFMO3x2av47cX74rhxTsQG76FFes1IGwKzIfRE6Suj+RoRx4XRam9cD0pJxBEqq9lyUwa75LUwB3SpgNMnxjja2zML4CkweCwoOHW/5WHq6XRc79OY6B1GQEK5QJOorajr91vEYoMjjKmCQ0nYRJywTWn2eAIuacKe0vQaGGla/y7ujfFJ469JF8UsAbzwJg3FZY4ruUhDkYZw+HV6ib1vYyLxzum8qzEhLumMvXg3ONxJsPT98j+AGxVi5lJrLHZEouxs8rSpTc66Z6SGzguzSCGic1CwtOMEfacMJYqsqDPfFEuiAKVtIStZwTKGM9TSGg9hwJARJUPltsJrLCUQFLKCxsNBCGEOiaqGOIyGEziLdtB0F8BUbdnroOBg9XNW24b4HrOUTZ0QhE36kvGxEzPjVSzkp31HDyEfIrwmPE6hSYCYcSiYxY60Qcrll3xRGyMdsU/AjzY7XTsYrWwnWTf/abJVXgEjS/ukJfAB0Ho3SDuCS0VuKINKmJqSHlRamOtceXmkD975I4WPCU00dAWEZN6ZFJK7IwArzzjKQSegg86J7lghJY6X8CiCYGcYCSfkgwFjLiGmNv1omtpXkDbfoUEVDrG2PO922sycgacekGrsehVztiT7L1a8uwlSWsJ0NgBQ869YC82zuvQqJy7d0Lwqwi9K7NERXbgqwmbYiHQc0YM+cxKCbOwBjADxy74iWatDbecsLfFUHQ628mv4ptrjGBrOJkpZMB4EE2nW3tpvBNNLsDNWeO1CYExQypW/fM/De7QOG6MeI11PoYWLMW82DHINmYnRjZEgF+pgKLt9HE2NhPntNOx1OvTAOmx5bVdbAq6ynKa7tPynmbttrIAlocAT5u5hZGfYjXJWB32L2bYGbmBxggSBtKrlWUmdRX5N5M5oSlAYrupmhipSEldeqsMN63YwRRLW4x3iN/CbVmvMsMLsbi2U+Kn91vS2/YJ/yXzNZb6Ae+lLzPe32s0HOpQOXLNKmxMbX7ZEefkGrS4KPNSVZ5AFBQ0FJCR0LpWxSvlUq8sGsYLUMEUN+xgmE5L6OGwss0YdEGWYF/LeqEjO+sIbAZ43DVZcYvNUgwewR9YWuOuQbBxAbM5dHF27u5s+NdQNRGcbM/oHfvHx9y60gqaZY3na7W2709rltg06VlwBczViJ4XOW8IjNeAGS4jCJQAOpFNDsRmgIsm/1XY277fC3bLwz12fQeJomVQLeuwik0N73Tq+YsKh9D71Ha3s861MmDSWVeRIoNT9KBLmSgkZnNl0Tk04Xgrxy5+d8fgtcwdi+PelqCbVBUp4BxweRAhbCvfNJVNXgc6/8sP6XwbCDuczsNmKlfOdfz8H9D9DgDhNtxqUfPjANvvb3La5n901C6RbA/WZJJeuxDU8d2qAQf3+7OqUC9jT9UMbUsdjQKBVcG0s/aKB2FSE0fNGD+sFu/JB26rAE1PcpGtYIQXYFRGKsLWgc/gaiNooeY5WCDZgkIqFciECdjxeiraqRhT3Pgypo34rVrvq4olqgnosw+0500/IYW7JQ8Q+lUQTg5MXwdh0k6FbSd1qFKE3t0OTgb/CiOsB8SVDMcozbdCY128vuzT8Kq/a951f8eyTXUPMLkEi0L7LSFOY3cJdZ/rkNx5vpL4fOVCbTxZQSHpy6j1u37MklUKQDaqAtzH7GzjV/VeVPGCvR43ImrvPai6NrafpUL7ntR8ZD1EAfZBCmfsYPc9Iiwkw7vo3VZ1ZwZN29TPX6+10b6G/b9sfPHZbecxZud9EZ/UAqyLfwAQ6/jy'
E_NAMES = ['E-01 Installed Editor idle exceeds maximum scheduling period without native requests or writes', 'E-02 Rapid actual input burst consolidates into one automatic save of latest content', 'E-03 Identical actual input causes zero additional requests and unchanged native disk', 'E-04 Continuous actual edits enforce maximum dirty delay and persist latest trailing generation', 'E-05 Final read-only reopening and foreign snapshots remain protected']
D_SCRIPT="LC_PHASE12_D_R3_REJECTION_RESTORE_BINDING.py"
D_SHA="4725a2485abc4d43d3087ed810705449fcb076422130b61228cc08858e672e29"
D_STAMP="20261221_000235_538714"
GROUPS=[
 ("D native decision correction",5,"native"),
 ("A native regression",24,"a"),
 ("C5 transaction regression",4,"tx"),
 ("B original browser roundtrip",19,"b"),
 ("C3 legacy actual termination and restart",41,"legacy"),
 ("C3 no_legacy actual termination and restart",27,"no_legacy"),
 ("C4 protected actual Editor regression",17,"c4"),
 ("C5 protected actual Editor and native disk regression",15,"c5"),
 ("D actual link-decision Editor and native disk qualification",14,"d"),
]
NATIVE_NAMES=[
 "D-T01 Normalized feedback key and latest result",
 "D-T02 Workspace and document feedback isolation",
 "D-T03 Same-timestamp file growth invalidates aggregate cache",
 "D-T04 Warning aggregate retains newest recorded outcome",
 "D-T05 Aggregate reads leave native feedback file unchanged",
]
DISK_C=[
 "Fictional native writes confined to selected sessions",
 "Exact native revision receipts and race rejection",
 "Independent writer evidence and untouched session preserved",
 "Final browser snapshots equal actual native disk reads",
 "No native original-preview requests or unintended browser errors",
]
DISK_D=[
 "D native writes confined to fictional sessions",
 "D final browser snapshots equal native disk reads",
 "D one exact feedback event per actual action, disk rows verified",
 "D no unexpected browser errors or original-preview requests",
]
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def digest(p):return sha(p.read_bytes())
def read_json(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def write_json_new(p,data):
    with p.open("x",encoding="utf-8") as f:json.dump(data,f,indent=2,ensure_ascii=True);f.flush();os.fsync(f.fileno())
    require(read_json(p)==data,"Evidence write did not roundtrip")
def unpack(value):return zlib.decompress(base64.b64decode(value)).decode("utf-8")
def passed_checks(checks,names):
    return [(x.get("name"),x.get("status")) for x in checks]==[(n,"PASS") for n in names]
def validate_d(root,d,prior):
    reports=root/"certification_reports/phase12"
    folder=reports/("PHASE12_11D_REGRESSION_"+D_STAMP)
    report=reports/("PHASE12_11D_CONSOLIDATED_REGRESSION_"+D_STAMP+".json")
    rec=read_json(report)
    require(rec==read_json(folder/"installation_journal.json"),"D certificate and journal differ")
    require(rec.get("phase")=="12.11D" and rec.get("status")=="PASS_D_CONSOLIDATED_REGRESSION" and
      rec.get("state")=="COMMITTED_LOCAL" and rec.get("d_qualified") is True and rec.get("e_ready") is True and
      rec.get("previous_accepted_checks")==1329 and rec.get("accepted_new_checks")==19 and rec.get("cumulative_accepted_checks")==1348 and
      rec.get("script_sha256")==D_SHA and rec.get("production_activation") is False and rec.get("customer_data_modified") is False and
      rec.get("application_files_modified")==4 and rec.get("candidate_hashes")==d["CANDIDATES"],"D certificate does not authorize E")
    require(rec.get("original_hashes")=={p:d["PINS"][p]["sha256"] for p in d["CANDIDATES"]},"D original fingerprint set differs")
    d["verify_files"](root,d["CANDIDATES"])
    for rel,h in d["CANDIDATES"].items():
        require(digest(folder/"candidate"/rel)==h and digest(folder/"backup"/rel)==rec["original_hashes"][rel],"D candidate/backup mismatch: "+rel)
    print("[PASS] Exact D certificate, 43 installed source/evidence pins, four installed candidates, rollback backups and 1348 accepted checks",flush=True)
    tests=rec["tests"];require(len(tests)==len(GROUPS),"D group count differs")
    verified=[]
    for item,(name,count,kind) in zip(tests,GROUPS):
        require((item.get("name"),item.get("status"),item.get("expected"),item.get("observed"))==(name,"PASS",count,count),"D group inventory differs: "+name)
        path=Path(item["report"]).resolve()
        require(path.is_relative_to(folder.resolve()) and digest(path)==item["report_sha256"],"D report provenance differs: "+name)
        ev=read_json(path)
        if kind=="native":
            require(ev.get("storage_released") is True and ev.get("cluster_learner_stubbed") is True and
              ev.get("checks")==[{"name":n,"pass":True} for n in NATIVE_NAMES],"Native decision evidence differs")
        elif kind=="tx":
            require(passed_checks(ev,prior["TX_NAMES"]),"C5 transaction evidence differs")
        elif kind in ("a","b","legacy","no_legacy"):
            original=read_json(root/d["REPORT_REFS"][kind])
            expected=[(x.get("group"),x["name"]) for x in original["checks"]]
            checks=ev["checks"]
            require(ev.get("status")=="PASS" and ev.get("inventory_match") is True and ev.get("regression")==kind and
              ev.get("candidate_frontend_sha256")==d["CANDIDATES"][d["FRONT"]] and ev.get("backend_sha256")==d["PINS"][d["BACK"]]["sha256"] and
              ev.get("production_activation") is False and len(checks)==count and
              [(x.get("group"),x["name"]) for x in checks]==expected and all(x.get("status")=="PASS" for x in checks),"Original regression evidence differs: "+kind)
        else:
            names=(d["D_NAMES"] if kind=="d" else prior[kind.upper()+"_NAMES"])
            disk_names=(DISK_D if kind=="d" else DISK_C+([] if kind=="c4" else ["Exact receipt lookups read-only; matching and rejected proofs observed"]))
            browser=ev["browser"];controller=ev["controller"]
            require(ev.get("mode")==kind and ev.get("status")=="PASS_C5_ISOLATED" and
              ev.get("candidate_sha256")==d["CANDIDATES"][d["FRONT"]] and ev.get("backend_candidate_sha256")==d["PINS"][d["BACK"]]["sha256"] and
              ev.get("production_activation") is False and ev.get("storage_released") is True and not ev.get("harness_errors") and
              browser.get("status")=="PASS" and passed_checks(browser["checks"],names) and passed_checks(ev["browser_progress"],names) and
              ev["disk_checks"]==[{"name":n,"pass":True} for n in disk_names] and len(names)+len(disk_names)==count and
              controller.get("actual_process_exit_verified") is True and controller.get("job_active_processes_after")==0,
              "Actual browser/native disk evidence differs: "+kind)
        verified.append({"group":name,"checks":count,"report":str(path),"sha256":item["report_sha256"]})
        print("[PASS] Exact retained "+name+": "+str(count)+"/"+str(count),flush=True)
    require(sum(x["checks"] for x in verified)==166,"Final D inventory count differs")
    return report,verified
def history_inventory(reports):
    """Discover retained earlier metric evidence; no inferred or fabricated baseline."""
    import math
    found=[]; skipped=[]
    metrics=re.compile(r"request.?count|requests?[_ ](?:before|after)|payload.?size|payload.?bytes|write.?count|disk.?writes|processing.?duration|processing.?ms|response.?time|responsiveness|unsaved.?duration|save.?latency|before.?after|benchmark|performance",re.I)
    def walk(value,path="",out=None):
        if out is None:out=[]
        if len(out)>=50:return out
        if isinstance(value,dict):
            for k,v in value.items():
                p=path+"."+str(k) if path else str(k)
                if metrics.search(str(k)) and type(v) in (int,float,bool) and (type(v)!=float or math.isfinite(v)):
                    out.append({"key":p,"value":v})
                elif metrics.search(str(k)) and isinstance(v,str) and len(v)<=300 and re.search(r"\d",v):
                    out.append({"key":p,"value":v})
                elif isinstance(v,(dict,list)):walk(v,p,out)
        elif isinstance(value,list):
            for i,v in enumerate(value):
                if len(out)>=50:break
                if isinstance(v,(dict,list)):walk(v,path+"["+str(i)+"]",out)
        return out
    # Top-level certification reports, not live workspace files or arbitrary customer data.
    for p in sorted(reports.iterdir()):
        if not p.is_file() or p.suffix.lower() not in (".json",".txt") or not p.name.upper().startswith("PHASE12"):continue
        # Exclude current consolidated run and later E results.
        if re.search(r"202612(?:21|22|23|24|25|26|27|28|29|30|31)_",p.name):continue
        if p.stat().st_size>15_000_000:skipped.append({"path":str(p),"reason":"larger than 15 MB"});continue
        try:
            raw=p.read_bytes()
            if p.suffix.lower()==".json":
                matches=walk(json.loads(raw.decode("utf-8-sig")))
            else:
                matches=[{"line":i,"excerpt":line[:360]} for i,line in enumerate(raw.decode("utf-8-sig",errors="replace").splitlines(),1) if metrics.search(line) and re.search(r"\d",line)][:50]
            if matches or re.search(r"PERFORM|BENCHMARK|INVESTIGATION|BASELINE",p.name,re.I):
                found.append({"path":str(p),"sha256":sha(raw),"metric_candidates":matches})
        except (OSError,ValueError) as exc:skipped.append({"path":str(p),"reason":str(exc)})
    return {"comparability_established":False,"note":"Historical metrics are candidates only; compare only a verified equivalent workload and units. No historical value is inferred.","candidate_reports":found,"skipped":skipped}
def measured_summary(ev):
    import statistics
    m=ev.get("browser",{}).get("diagnostics",{}).get("metrics",{})
    trace=ev.get("native_trace",[])
    if not m or not trace:return {}
    input_times=m.get("input_handler_ms",[])
    return {"idle":m.get("idle"),"burst":m.get("burst"),"unchanged":m.get("unchanged"),"continuous":m.get("continuous"),
      "actual_autosave_requests":len(trace),"payload_bytes_per_request":[x["wire_bytes"] for x in trace],
      "payload_bytes_total":sum(x["wire_bytes"] for x in trace),
      "atomic_file_replacements_per_request":[len(x["atomic_replacements"]) for x in trace],
      "atomic_file_replacements_total":sum(len(x["atomic_replacements"]) for x in trace),
      "changed_final_files_per_request":[len(x["changed_final_files"]) for x in trace],
      "native_processing_ms_per_request":[round(x["native_processing_ms"],3) for x in trace],
      "browser_response_ms_per_request":[round(r["response_ms"],3) for r in m.get("requests",[]) if isinstance(r.get("response_ms"),(int,float))],
      "synchronous_input_handler_ms_median":round(statistics.median(input_times),3) if input_times else None,
      "synchronous_input_handler_ms_max":round(max(input_times),3) if input_times else None,
      "measurement_limits":"Atomic replacements are filesystem commit operations, not physical disk I/O. Input handler time is a local responsiveness proxy. Native processing includes in-process HTTP handling; not production network latency. Fixtures only."}
def main():
    root=Path.cwd().resolve()
    require(os.name=="nt" and sys.flags.optimize==0 and root==Path(r"C:\Users\HP\Documents\LinkCraftor").resolve(),"Run from Windows LinkCraftor root with assertions enabled")
    require(Path(sys.executable).resolve()==(root/".venv/Scripts/python.exe").resolve() and Path(__file__).resolve().parent==root,"Use project virtual environment and save script in root")
    require(digest(root/D_SCRIPT)==D_SHA,"Exact D-R3 script unavailable or changed")
    d=runpy.run_path(str(root/D_SCRIPT),run_name="verified_d")
    d["verify_files"](root,d["CANDIDATES"])
    prior=runpy.run_path(str(root/d["C5_SCRIPT"]),run_name="verified_c5")
    print("="*72+"\n12.11E - FINAL TESTING GATE: INSTALLED EVIDENCE AND MEASURED PERFORMANCE\nPRODUCTION ACTIVATION: NO-GO\n"+"="*72,flush=True)
    report,verified=validate_d(root,d,prior)
    reports=root/"certification_reports/phase12"
    stamp=datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    folder=reports/("PHASE12_11E_EVIDENCE_"+stamp);folder.mkdir()
    final=reports/("PHASE12_11E_FINAL_TESTING_GATE_"+stamp+".json")
    rec={"phase":"12.11E","status":"E_REVIEW_REQUIRED","production_activation":False,"application_files_modified":0,"customer_data_modified":False,
         "prior_accepted_checks":1348,"accepted_new_checks":0,"cumulative_accepted_checks":1348,"d_report":str(report),"d_report_sha256":digest(report),
         "retained_regression_checks":166,"retained_regression_groups":verified,"installed_hashes":d["CANDIDATES"],"functional_evidence_verified":True,
         "current_performance_pass":False,"historical_comparison_verified":False,"e_qualified":False,"phase12_12_ready":False}
    try:
        history=history_inventory(reports)
        write_json_new(folder/"historical_performance_inventory.json",history)
        rec["historical_inventory"]=str(folder/"historical_performance_inventory.json")
        rec["historical_inventory_sha256"]=digest(folder/"historical_performance_inventory.json")
        rec["historical_candidate_reports"]=len(history["candidate_reports"])
        print("[PASS] Historical performance evidence discovery: "+str(rec["historical_candidate_reports"])+" candidate reports; equivalence review required",flush=True)
        d["listener_clear_r1"]()
        prior["windows_job_selftest"](folder)
        boot=prior["BOOTSTRAP"]
        anchor='''      const record={
        payload:JSON.parse(options.body),
        status:null
      };'''
        require(boot.count(anchor)==1,"Exact browser request telemetry anchor differs")
        boot=boot.replace(anchor,'''      const record={
        payload:JSON.parse(options.body),
        status:null,
        sent_ms:performance.now(),
        payload_bytes:new TextEncoder().encode(options.body).length,
        response_ms:null
      };''',1)
        anchor="      record.status=response.status;"
        require(boot.count(anchor)==1,"Exact browser acknowledgement telemetry anchor differs")
        boot=boot.replace(anchor,anchor+"\n      record.response_ms=performance.now()-record.sent_ms;",1)
        g={"__name__":"lc_e_measured_runner","Path":Path,"sys":sys,"os":os,"hashlib":hashlib,"subprocess":subprocess,
           "json":json,"require":require,"digest":digest,"write_json_new":write_json_new,"WindowsTestJob":prior["WindowsTestJob"],"BOOTSTRAP":boot}
        exec(compile(unpack(RUNNER),"E_measured_runner.py","exec"),g)
        target=folder/"performance";target.mkdir()
        candidate=(root/d["FRONT"]).read_bytes();backend=(root/d["BACK"]).read_bytes()
        app_assets={r:(root/r).read_bytes() for r in d["CANDIDATES"] if r.startswith("frontend/")}
        print("[START] Actual installed Editor timing; idle and continuous edits each exceed 30 seconds",flush=True)
        ok,ev=g["run_browser"](root,target,candidate,backend,unpack(SUITE),E_NAMES,"e",app_assets)
        metric=measured_summary(ev)
        rec.update(current_performance_pass=bool(ok),current_performance_report=str(target/"browser_qualification.json"),
                   current_performance_report_sha256=digest(target/"browser_qualification.json"),current_performance_metrics=metric,
                   current_checks=ev["browser"].get("checks",[]),current_disk_checks=ev["disk_checks"])
        print("MEASURED CURRENT PERFORMANCE: "+json.dumps(metric,ensure_ascii=True),flush=True)
        require(ok,"Current installed Editor performance requires review")
        d["verify_files"](root,d["CANDIDATES"]); d["listener_clear_r1"]()
        require(digest(report)==rec["d_report_sha256"],"D certificate changed during E")
        print("[PASS] Installed source and protected evidence remain unchanged",flush=True)
        print("[PASS] Current performance qualification: 5/5 actual Editor checks + 4/4 native disk checks",flush=True)
        # Original Phase 12 requires before/after comparison; don't mark the gate complete prematurely.
        rec["status"]="E_CURRENT_QUALIFIED_COMPARISON_REVIEW_REQUIRED"
        print("[REVIEW] Historical before/after comparison must be verified against the same workload and units. No final E acceptance inferred.",flush=True)
    except Exception as exc:
        traceback.print_exc();rec["error"]=repr(exc)
        try:d["verify_files"](root,d["CANDIDATES"])
        except Exception as protect:rec["protection_error"]=repr(protect)
    write_json_new(final,rec)
    print("12.11E:",rec["status"],flush=True)
    print("CUMULATIVE ACCEPTED CHECKS: 1348 | 12.12: BLOCKED | PRODUCTION ACTIVATION: NO-GO",flush=True)
    print("REPORT:",final,flush=True)
    print("HISTORICAL EVIDENCE:",rec.get("historical_inventory"),flush=True)
    # Distinguish successful current tests with incomplete gate from a failed current test.
    return 2 if rec["current_performance_pass"] and "error" not in rec else 1
if __name__=="__main__":
    try:sys.exit(main())
    except BaseException as exc:print("[REVIEW]",str(exc),flush=True);sys.exit(1)

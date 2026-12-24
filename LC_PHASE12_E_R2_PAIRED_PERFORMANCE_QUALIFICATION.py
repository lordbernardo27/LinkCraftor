"""LinkCraftor 12.11E-R2: exact recovered autosave and current autosave paired benchmark.
Read-only app, isolated fictional storage and two dedicated test browsers.
"""
import os,sys,runpy,json,hashlib,re,base64,zlib,subprocess,time,traceback,zipfile
from pathlib import Path
from datetime import datetime,timezone

HIST_PINS={'frontend/public/assets/js/app.js': 'ce5a3a8741e8254fdd34c322dc5ee0cacb5260c02c006bbe76a117578e17cb58', 'backend/server/routes/workspace_autosave.py': 'af101463734c72c9b865f989e5c7fbbe4619ac6422252f54071dcfd9a4948ccc', 'backend/server/stores/workspace_session_store.py': '0b7de2db01d36f21d64c2ddf9ba3d712ee7c1881ee5109cbe25a43dfec85d77c', 'frontend/public/index.html': 'e4fcd4e62cd514d4f4a39def38882835d6038fd141f459e15eb4023735359270', 'backend/server/main.py': 'ba662cfac52e12e7f5d51553baa328a60eaf8ce9a32b046d110983cc61410b8f', 'backend/server/routes/files.py': 'ded543bfe049714de5b801250331135db583a4aadc00802c4b14ec6327dabd20', 'backend/server/stores/rebuild_governance.py': '9682d4f0f204ced136d4b53c05f689c4dcc0ca7d27c6acb58f3a9e42e3b46d85', 'frontend/public/assets/js/features/buckets.js': 'd03f2cb3c39927cda81694fa8eb49cddee1cbb1f2486ac114f8cbba5dedb922d', 'frontend/public/assets/js/features/il-modal.js': 'eece24760a8d82ca5dd2fdc09abcbd2f5998d13807dfe21a1a3c752aec08ec69', 'frontend/public/assets/js/ui/rejections.js': '5579b79edcb1dc2fa98c6a1a8ad8bda904eb3e618181475ef23fbfab2cee6cef', 'frontend/public/assets/js/app/api.js': '2762b5783c3aae1c41a2d74da0646216db0b1bf5135b835fdba6bf23af563eb2', 'backend/server/pipelines/connect_domain/four_pipeline_activation_coordinator.py': '7f1fc58d1e7f64408b1fefb0d2b0bbfe9a001f7cef6bcffb30c0e5bae161d418'}
RUNNER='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'
SUITE='eNq9V21v2zYQ/u5fwehDIs2K6jTpgNlWCjd1O29pE8TeiqEoDFo6xUQlyiUpu4br/74jKdnyS9sAA/YpMV/unnvuuTuq41K55JHrhderRpRzqcgoXDAe54tgPL69GQ/ej/pvHwajf8Zve6N+pzEKJnmuXEcWTMEYuALheJ3yajSF6LMMP37ySczoI8+lYpEMV+vqAM8XofY1A5HkIqM8ggDXXA8vQEqXYSbDaw4Lci/yjElwRXgtQY1YBnmhXOFn0kNvScEjxXJOBHwpmAB37mfeiiXuydxTU5EvSF+IXLiZ11k3TIBkc6XgiqVuwtFUePGi1Wp5K4sNeBwaLM1MdhZTloJrfnZxwxhPuOt5AlQheIcuKFMWs/uihW7qbp1+zFQuEB2NGQcpibIBOEfwGM5cTjPwE+6tGkSJ5cqa1w47ltNgVsipuzLHpKKqkG3nvjccOmuvxDIKBMxyodyVWs6g7Zh7jn/0xrpBIqqiqQsY/Hftv+kNbh0fdEjtoRKMP7oQ4Gb0+ds38H7mOAiC0jRV7vmFPm85AnS/LvWg4Ku6S0LMsgjiPCoyFJTc/vex9elloM9U+gEktj/XW0ZksymVYPW14VMfcVM6gdTHpSnljxCHCU0laHKtGQxCKJvsToNo3WyOenMGCxD9NGCcg/h99O42POvGbE6ilEoZOgjuXGAJONfd2fVZ03hqnnWfza67z/DY9Rla3NiImZxpog1mVwvb/ucwPkM5+KtJMZmkINtKFLDW0iZ7Ytys0EgVNK1qEyvzEdTrPJJDTmdymquXgeu9DGqMbYqjvBmGlhWnZ34bolCkWY4qJglFvcdE5XgrSSFSxCBsE6f5x/DuPaZd558lS3dlzfnGmIW8zUopoz36farahnIff8cpiHEm2xjhuVlcewarLiubmE7joEhMoutFcpjHeskcUGiF8lEb+BSuzDWNwYLCgyUgPy4E1Q53AWpAuiobxDqxLUT3sUqpgS715RALB5BnJ8qzWQoKnNNTXRN5slHECe4WPIYE+0KM2ycn1c7m6DbD+Qz4h1x8Rg1F8AYTNOC2s2gfFTe6+5KqK9ucjg0as2EB2x7j3J+3LkodEY5xzgF5l3gBCOaFsBgjYRFuJsyYxv+MCqxGHL82Kkhp+Qlg3V6wqNbHLPZ7AaZCapJZrCFW+g637YTGbs9sVRK2fcKlno68R3oCcaZALpDBpxbE4c1NlertmxxHGSYSdZ65B258Z8CZYlveoOrwlj5bPs4O5i2wD3cPfw7vezf98eA1Wt7lox5B72Y0+Ls/HvaHw8Hd++r0lq4tjJQlEC01uJglCQi561uT+KVAcDJIgT+qKRpq+c5fHL7OsLix0st9MoFEB6AHVEw0rjSnZSC1EY7N0PgNV7029V+1d1L1yvNvdlduPKwZsj4mwOckAyoLAVpvKfhkUgidfdTfpl+Qsjse0ZttBI6+6vimAs0IvnyuB7lBvXPOGN8zRDBgF6uTsPCiw7rhVYc1m97KzA3n9ob0S0hOk3kdnA2se+XVxz26MhO0cmVXf32hl3F1fYhiE1gdyYG/K8fXU8DrHJo1No/SeVmrWqwjxXiRF9LIk0g8FhepLW4lUKLYwkk+kSDmpsv9iOGtsX36jo3QA1IvS1b1FqmFWsNo+DX79YDfUTUNMvrVbfnGRZP9coG5PTeebIbJ+jjN+FBU35PFUfKusNHxei+kseFKQJSLuF4PuxQcqTKYg1i65h1jn0/Y6HmRpp7vPJSVhoWUpihyfD9hMNgutNKpmVME2349LwflVz507J/ObmFiqYzBvom2g3jfgAnUVO9uk31qLW9irs36TWe5/O30tLZu33uBeQToRrqf+EtUujPEjlOk+CvKcZwe72Jl1z+II+h537X7pp7RajzjdweqBO0zqfbb9CgwL9x6ozw9HQUUnylqf3EmQA+Nh5/01gk+czGZxBo+9oYqdyrfvvXWrtz6paP2gcv1vpoPXt/V02P30e/bt7hf49KvxNve6th/IrCH7dUDgPha2nxc/DcNPzVC+6Hyf0X4oy8i/LLxdEP8FzOjSQY='
CHECK_NAMES=['P-01 actual native restore and identical fictional input model', 'P-02 measured idle, burst and unchanged input', 'P-03 identical continuous edit schedule and trailing observation', 'P-04 final native read and recorded workload']
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def digest(p):return sha(p.read_bytes())
def read_json(p):return json.loads(p.read_bytes())
def write_json_new(p,data):
    with p.open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2,ensure_ascii=True);f.flush();os.fsync(f.fileno())
    require(read_json(p)==data,"Evidence write did not roundtrip")
def load_store(raw,folder):
    # Only audited source modules imported; don't run live package initializers.
    import types
    for name in ("backend","backend.server","backend.server.stores"):
        m=types.ModuleType(name);m.__path__=[];sys.modules[name]=m
        if "." in name:
            parent,child=name.rsplit(".",1);setattr(sys.modules[parent],child,m)
    name="backend.server.stores.workspace_session_store"
    m=types.ModuleType(name);m.__file__=str(folder/"exact_store.py")
    sys.modules[name]=m
    setattr(sys.modules["backend.server.stores"],"workspace_session_store",m)
    exec(compile(raw,m.__file__,"exec"),m.__dict__)
    # No store function is called until runner redirects DATA_DIR to its TemporaryDirectory.
    return m

def summarize(ev):
    import statistics,math
    r=ev["browser"]; d=r["diagnostics"]; req=r["requests"]; trace=ev["native_trace"]; phases=d["phases"]; events=d["input_events"]
    require(list(phases)==["idle","burst","unchanged","continuous","settle"],"Workload phase inventory differs")
    require([x["label"] for x in events]==[f"LC E burst {i}" for i in range(1,5)]+["LC E burst 4"]+[f"LC E continuous {i}" for i in range(1,35)],"Workload input identities differ")
    require([x["unchanged"] for x in events]==[False]*4+[True]+[False]*34,"Unchanged input stimulus differs")
    durations={"idle":32000,"burst":7100,"unchanged":6500,"continuous":34000,"settle":32000}
    for name,minimum in durations.items():
        require(minimum-30<=phases[name]["duration_ms"]<=minimum+2200,"Non-equivalent workload timing in "+name)
    def matching(label):
        matches=[q for q in req if q["status"]==200 and q["payload"]["documents"][0]["text"]==label]
        return matches[0] if matches else None
    def latency(index):
        event=events[index];q=matching(event["label"])
        return None if q is None else round(q["sent_ms"]-event["at"],3)
    for q in req:
        require(q["sent_ms"]>=phases["idle"]["start_ms"] and q["sent_ms"]<=phases["settle"]["end_ms"],"Request outside measurement window")
    count_by_phase={n:sum(p["start_ms"]<=q["sent_ms"]<phases[list(phases)[i+1]]["start_ms"] if i<4 else p["start_ms"]<=q["sent_ms"]<=p["end_ms"] for q in req) for i,(n,p) in enumerate(phases.items())}
    require(sum(count_by_phase.values())==len(req),"Unclassified request")
    handler=[x["handler_ms"] for x in events];process=[x["native_processing_ms"] for x in trace]
    # Count publication operations separately by mechanism; final changed destination files comparable.
    direct=sum(len(x["direct_destination_writes"]) for x in trace)
    atomic=sum(len(x["atomic_replacements"]) for x in trace)
    summary={
        "phase_durations_ms":{n:round(p["duration_ms"],3) for n,p in phases.items()},
        "requests_by_phase":count_by_phase,"requests_total":len(req),"input_events":len(events),
        "payload_bytes_per_request":[x["wire_bytes"] for x in trace],"payload_bytes_total":sum(x["wire_bytes"] for x in trace),
        "direct_destination_writes":direct,"atomic_destination_replacements":atomic,"destination_publication_operations_total":direct+atomic,
        "changed_final_files_per_request":[len(x["changed_final_files"]) for x in trace],
        "changed_final_files_total":sum(len(x["changed_final_files"]) for x in trace),
        "native_processing_ms_per_request":[round(x,3) for x in process],"native_processing_ms_total":round(sum(process),3),
        "native_processing_ms_median":round(statistics.median(process),3),
        "browser_response_ms_per_request":[round(x["response_ms"],3) for x in req],
        "synchronous_input_handler_ms_median":round(statistics.median(handler),3),"synchronous_input_handler_ms_max":round(max(handler),3),
        "burst_last_edit_to_exact_payload_ms":latency(3),"continuous_last_edit_to_exact_payload_ms":latency(-1),
        "final_text":d["final"]["A"]["documents"]["documents"][0]["text"]
    }
    return summary

E_REL="certification_reports/phase12/PHASE12_11E_FINAL_TESTING_GATE_20261221_015946_176159.json"
E_SHA="2af2ba9c825012e148760d85100a823ddfecbe996addbd010c129f62a370fecc"
D_SHA="4725a2485abc4d43d3087ed810705449fcb076422130b61228cc08858e672e29"
D_SCRIPT="LC_PHASE12_D_R3_REJECTION_RESTORE_BINDING.py"
C5_SHA="4c235570415cea39820c25831efbfda4a150f343270e654733918159c7d440ba"
ZIP_NAME="LC_PHASE12_E_HISTORICAL_SOURCE_EVIDENCE_20261222_095530_499481.zip"
ZIP_SHA="d67e8b830522a4f5340a8caa8a6d86c23bc0ebf9d986e3d94dd519c60b44c8b9"
FRONT="frontend/public/assets/js/app.js"
BACK="backend/server/routes/workspace_autosave.py"
STORE="backend/server/stores/workspace_session_store.py"
INDEX="frontend/public/index.html"
def unpack(p):return zlib.decompress(base64.b64decode(p)).decode("utf-8")

def check_retained(root,d):
    require(digest(root/E_REL)==E_SHA,"Exact E report fingerprint differs")
    e=read_json(root/E_REL)
    require(e["current_performance_pass"] is True and e["functional_evidence_verified"] is True
            and e["cumulative_accepted_checks"]==1348 and e["retained_regression_checks"]==166
            and e["e_qualified"] is False and e["production_activation"] is False
            and len(e["current_checks"])==5 and all(x["status"]=="PASS" for x in e["current_checks"])
            and len(e["current_disk_checks"])==4 and all(x["pass"] is True for x in e["current_disk_checks"]),
            "Prior E report not in expected qualified-pending state")
    require(e["installed_hashes"]==d["CANDIDATES"],"D candidate hash inventory changed")
    # Check exact current source/evidence, without rerunning any retained tests.
    d["verify_files"](root,d["CANDIDATES"])
    def check_record(path,h):
        p=Path(path).resolve()
        require(p.is_relative_to((root/"certification_reports/phase12").resolve()) and digest(p)==h,"Retained evidence differs: "+str(p))
    check_record(e["d_report"],e["d_report_sha256"])
    check_record(e["current_performance_report"],e["current_performance_report_sha256"])
    check_record(e["historical_inventory"],e["historical_inventory_sha256"])
    require(len(e["retained_regression_groups"])==9 and sum(x["checks"] for x in e["retained_regression_groups"])==166,"Retained groups differ")
    for x in e["retained_regression_groups"]:check_record(x["report"],x["sha256"])
    print("[PASS] Retained 166 regression checks, 9 current checks, all certified sources and 1348 accepted checks",flush=True)
    return e

def read_historical(root):
    p=root/ZIP_NAME
    require(p.is_file() and digest(p)==ZIP_SHA,"Exact recovered historical ZIP missing or changed: "+ZIP_NAME)
    with zipfile.ZipFile(p) as z:
        require(z.testzip() is None,"Historical archive integrity failure")
        m=json.loads(z.read("historical_source_manifest.json"))
        require(m["expected_source_pins"]==HIST_PINS and not m["missing_core"] and not m["missing_supplemental"] and m["cumulative_accepted_checks"]==1348,"Historical manifest differs")
        require(set(m["source_files"])==set(HIST_PINS),"Historical source inventory differs")
        old={}
        for rel,h in HIST_PINS.items():
            raw=z.read("historical/"+rel)
            require(sha(raw)==h and m["source_files"][rel]["sha256"]==h,"Recovered source fingerprint differs: "+rel)
            old[rel]=raw
        require(sha(z.read("evidence/"+E_REL))==E_SHA,"Historical archive retained E differs")
    print("[PASS] All 12 exact recovered historical source fingerprints (4 core, 8 supplemental)",flush=True)
    return old

def compare(before,after):
    b=before;a=after
    # Only improvements that genuinely appeared in the paired data are accepted.
    # More durable persistence can cost more per commit; do not assert all metrics improved.
    names=["requests_total","payload_bytes_total","destination_publication_operations_total","changed_final_files_total",
           "native_processing_ms_total","native_processing_ms_median","synchronous_input_handler_ms_median",
           "synchronous_input_handler_ms_max","burst_last_edit_to_exact_payload_ms","continuous_last_edit_to_exact_payload_ms"]
    rows={}
    for n in names:
        x,y=b[n],a[n]
        rows[n]={"before":x,"after":y,"change_percent":round((y-x)*100/x,3) if x and y is not None else None}
    fixed=(a["requests_by_phase"]=={"idle":0,"burst":1,"unchanged":0,"continuous":1,"settle":1}
           and a["requests_total"]==3 and a["burst_last_edit_to_exact_payload_ms"] is not None
           and 0<=a["burst_last_edit_to_exact_payload_ms"]<=6500
           and a["continuous_last_edit_to_exact_payload_ms"] is not None
           and 0<=a["continuous_last_edit_to_exact_payload_ms"]<=6500)
    idle_improved=b["requests_by_phase"]["idle"]>0 and a["requests_by_phase"]["idle"]==0
    # For legacy, a burst might never be saved as an exact generation when the timer is later.
    burst_improved=(b["burst_last_edit_to_exact_payload_ms"] is None or
                    b["burst_last_edit_to_exact_payload_ms"]>a["burst_last_edit_to_exact_payload_ms"]) if fixed else False
    tail_improved=(b["continuous_last_edit_to_exact_payload_ms"] is not None and
                   a["continuous_last_edit_to_exact_payload_ms"] is not None and
                   b["continuous_last_edit_to_exact_payload_ms"]>a["continuous_last_edit_to_exact_payload_ms"])
    return {"metrics":rows,"current_workload_pass":fixed,"idle_request_suppression_measured":idle_improved,
            "burst_persistence_improvement_measured":burst_improved,"trailing_latency_improvement_measured":tail_improved,
            "measurable_improvement":idle_improved and (burst_improved or tail_improved),
            "qualification":fixed and idle_improved and (burst_improved or tail_improved)}

def main():
    root=Path.cwd().resolve()
    require(os.name=="nt" and sys.flags.optimize==0 and root==Path(r"C:\Users\HP\Documents\LinkCraftor").resolve(),"Run from Windows LinkCraftor root, assertions enabled")
    require(Path(sys.executable).resolve()==(root/".venv/Scripts/python.exe").resolve(),"Use project virtual environment")
    require(digest(root/D_SCRIPT)==D_SHA,"Exact D-R3 script changed")
    d=runpy.run_path(str(root/D_SCRIPT),run_name="verified_d")
    c5=root/d["C5_SCRIPT"];require(digest(c5)==C5_SHA,"Exact C5 controller source changed")
    prior=runpy.run_path(str(c5),run_name="verified_c5")
    print("="*72+"\n12.11E-R2 - EXACT HISTORICAL/CURRENT PAIRED PERFORMANCE\nPRODUCTION ACTIVATION: NO-GO\n"+"="*72,flush=True)
    e=check_retained(root,d)
    historical=read_historical(root)
    # Shared pinned dependencies are held constant; historical replaced files are exact.
    pinned_current={rel:(root/rel).read_bytes() for rel in d["PINS"] if rel.startswith("frontend/") or rel in (BACK,STORE)}
    for rel in list(pinned_current):
        require(sha(pinned_current[rel])==d["CANDIDATES"].get(rel,d["PINS"][rel]["sha256"]),"Current source differs: "+rel)
    # No snapshots of live data; no server shutdown or production port binding.
    shared={rel:sha(raw) for rel,raw in pinned_current.items() if rel.startswith("frontend/") and rel not in historical}
    old={**pinned_current,**{rel:raw for rel,raw in historical.items() if rel.startswith("frontend/") or rel in (BACK,STORE)}}
    stamp=datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    reports=root/"certification_reports/phase12"
    folder=reports/("PHASE12_11E_R2_PAIRED_"+stamp);folder.mkdir()
    final=reports/("PHASE12_11E_R2_FINAL_QUALIFICATION_"+stamp+".json")
    rec={"phase":"12.11E","revision":"R2","status":"E_COMPARISON_REVIEW_REQUIRED","production_activation":False,
         "application_files_modified":0,"customer_data_modified":False,"prior_accepted_checks":1348,
         "accepted_new_checks":0,"cumulative_accepted_checks":1348,"retained_regression_checks":166,
         "prior_e_report":str(root/E_REL),"prior_e_report_sha256":E_SHA,"historical_source_archive_sha256":ZIP_SHA,
         "historical_source_hashes":HIST_PINS,"current_source_hashes":{r:sha(raw) for r,raw in pinned_current.items()},
         "shared_pinned_dependencies":shared,"current_performance_pass":True,"historical_comparison_verified":False,
         "e_qualified":False,"phase12_12_ready":False,
         "measurement_limits":"Controlled reconstruction of the autosave path: historical core and recovered supplemental bytes verified, other D-pinned dependencies held constant. Unpinned ancillary static assets use same installed bytes; unrelated APIs use the same fictional stubs. No claim of full historical deployment equivalence, production throughput, or physical disk I/O. Direct writes and atomic replacements are destination publication operations, reported separately. Timing includes in-process HTTP handling; input handler timing is a local responsiveness proxy. Paired fixed workload extends trailing observation to 32 seconds to allow legacy timer to complete; prior E workload remains separately retained."}
    try:
        prior["windows_job_selftest"](folder)
        boot=prior["BOOTSTRAP"]
        anchor='''      const record={
        payload:JSON.parse(options.body),
        status:null
      };'''
        require(boot.count(anchor)==1 and boot.count("      record.status=response.status;")==1,"Telemetry insertion anchor differs")
        boot=boot.replace(anchor,'''      const record={
        payload:JSON.parse(options.body),
        status:null,
        sent_ms:performance.now(),
        payload_bytes:new TextEncoder().encode(options.body).length,
        response_ms:null
      };''',1).replace("      record.status=response.status;","      record.status=response.status;\n      record.response_ms=performance.now()-record.sent_ms;",1)
        g=dict(globals(),__name__="lc_paired_runner",WindowsTestJob=prior["WindowsTestJob"],BOOTSTRAP=boot)
        exec(compile(unpack(RUNNER),"paired_runner.py","exec"),g)
        for mode,assets in (("before",old),("after",pinned_current)):
            target=folder/mode;target.mkdir()
            print("[START] "+mode.upper()+": 32s idle, 4 burst inputs, 1 unchanged input, 34 continuous inputs, 32s trailing observation",flush=True)
            ok,ev=g["run_browser"](root,target,assets[FRONT],assets[BACK],unpack(SUITE),CHECK_NAMES,mode,assets)
            p=target/"browser_qualification.json"
            rec[mode+"_report"]=str(p);rec[mode+"_report_sha256"]=digest(p)
            require(ok,"Paired "+mode+" actual browser or native evidence needs review")
            summary=summarize(ev)
            rec[mode]=summary
            print("MEASURED "+mode.upper()+": "+json.dumps(summary,ensure_ascii=True),flush=True)
        require(rec["before"]["input_events"]==rec["after"]["input_events"]==39,"Input workloads differ")
        for name in rec["before"]["phase_durations_ms"]:
            require(abs(rec["before"]["phase_durations_ms"][name]-rec["after"]["phase_durations_ms"][name])<=2200,
                    "Measured phase durations not equivalent: "+name)
        comp=compare(rec["before"],rec["after"]);rec["comparison"]=comp
        print("COMPARISON: "+json.dumps(comp,ensure_ascii=True),flush=True)
        check_retained(root,d)
        require(digest(root/ZIP_NAME)==ZIP_SHA,"Original historical archive changed")
        rec["historical_comparison_verified"]=True
        require(comp["qualification"],"Paired results do not demonstrate required current behavior and measured improvement")
        rec.update(status="PASS_E_FINAL_TESTING_GATE",accepted_new_checks=9,cumulative_accepted_checks=1357,e_qualified=True,phase12_12_ready=True)
        print("[PASS] 12.11E complete: historical and current measured evidence plus 9 retained current checks",flush=True)
    except Exception as exc:
        traceback.print_exc();rec["error"]=repr(exc)
        try:check_retained(root,d)
        except Exception as protect:rec["protection_error"]=repr(protect)
    write_json_new(final,rec)
    print("12.11E:",rec["status"],flush=True)
    print("CUMULATIVE ACCEPTED CHECKS:",rec["cumulative_accepted_checks"],"| 12.12:",("READY" if rec["phase12_12_ready"] else "BLOCKED"),"| PRODUCTION ACTIVATION: NO-GO",flush=True)
    print("REPORT:",final,flush=True)
    return 0 if rec["e_qualified"] else 2

if __name__=="__main__":
    try:sys.exit(main())
    except BaseException as exc:print("[REVIEW]",repr(exc),flush=True);sys.exit(1)

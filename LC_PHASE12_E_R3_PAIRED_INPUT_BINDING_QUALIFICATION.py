"""LinkCraftor 12.11E-R3: exact recovered autosave and current autosave paired benchmark.
Read-only app, isolated fictional storage and two dedicated test browsers.
"""
import os,sys,runpy,json,hashlib,re,base64,zlib,subprocess,time,traceback,zipfile
from pathlib import Path
from datetime import datetime,timezone

HIST_PINS={'frontend/public/assets/js/app.js': 'ce5a3a8741e8254fdd34c322dc5ee0cacb5260c02c006bbe76a117578e17cb58', 'backend/server/routes/workspace_autosave.py': 'af101463734c72c9b865f989e5c7fbbe4619ac6422252f54071dcfd9a4948ccc', 'backend/server/stores/workspace_session_store.py': '0b7de2db01d36f21d64c2ddf9ba3d712ee7c1881ee5109cbe25a43dfec85d77c', 'frontend/public/index.html': 'e4fcd4e62cd514d4f4a39def38882835d6038fd141f459e15eb4023735359270', 'backend/server/main.py': 'ba662cfac52e12e7f5d51553baa328a60eaf8ce9a32b046d110983cc61410b8f', 'backend/server/routes/files.py': 'ded543bfe049714de5b801250331135db583a4aadc00802c4b14ec6327dabd20', 'backend/server/stores/rebuild_governance.py': '9682d4f0f204ced136d4b53c05f689c4dcc0ca7d27c6acb58f3a9e42e3b46d85', 'frontend/public/assets/js/features/buckets.js': 'd03f2cb3c39927cda81694fa8eb49cddee1cbb1f2486ac114f8cbba5dedb922d', 'frontend/public/assets/js/features/il-modal.js': 'eece24760a8d82ca5dd2fdc09abcbd2f5998d13807dfe21a1a3c752aec08ec69', 'frontend/public/assets/js/ui/rejections.js': '5579b79edcb1dc2fa98c6a1a8ad8bda904eb3e618181475ef23fbfab2cee6cef', 'frontend/public/assets/js/app/api.js': '2762b5783c3aae1c41a2d74da0646216db0b1bf5135b835fdba6bf23af563eb2', 'backend/server/pipelines/connect_domain/four_pipeline_activation_coordinator.py': '7f1fc58d1e7f64408b1fefb0d2b0bbfe9a001f7cef6bcffb30c0e5bae161d418'}
RUNNER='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'
SUITE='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'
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
    require(all(x["visible_text"]==x["label"] and x["model_matches_input"]==(x["model_text"]==x["label"]) for x in events),"Stimulus/model evidence inconsistent")
    require(d["final_visible_text"]=="LC E continuous 34" and d["final_native_text"]==d["final"]["A"]["documents"]["documents"][0]["text"],"Final model/native evidence inconsistent")
    require(d["binding"]=={"target":"doc-content","editable":True,"legacy_editor_element_exists":False,"legacy_editor_binding_exists":False},"Unexpected binding evidence")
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
        "input_events_captured_in_model":sum(x["model_matches_input"] for x in events),
        "input_events_not_captured_in_model":sum(not x["model_matches_input"] for x in events),
        "final_visible_text":d["final_visible_text"],"final_model_text":d["final_model_text"],
        "final_edit_persisted":d["final_visible_text"]==d["final_native_text"],
        "request_document_texts":[q["payload"]["documents"][0]["text"] for q in req],
        "binding":d["binding"],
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

def verify_input_binding(historical,current):
    from html.parser import HTMLParser
    class Elements(HTMLParser):
        def __init__(self):super().__init__();self.ids={}
        def handle_starttag(self,tag,attrs):
            attrs=dict(attrs)
            if "id" in attrs:self.ids.setdefault(attrs["id"],[]).append({"tag":tag,"attrs":attrs})
    for mode,assets in (("before",historical),("after",current)):
        parser=Elements();parser.feed(assets[INDEX].decode("utf-8-sig"))
        require("editor" not in parser.ids and len(parser.ids.get("doc-content",[]))==1 and
                parser.ids["doc-content"][0]["attrs"].get("contenteditable")=="true","Exact editor DOM layout differs: "+mode)
        code=assets[FRONT].decode("utf-8-sig").replace("\r\n","\n")
        require(code.count('const editor = $("editor");')==1 and code.count('const viewerEl = $("doc-content");')==1,"Binding declarations differ: "+mode)
        if mode=="before":
            require(code.count('editor?.addEventListener("input", () => {')==1 and 'viewerEl?.addEventListener("input", () => {' not in code,"Historical binding source differs")
        else:
            require(code.count('viewerEl?.addEventListener("input", () => {')==1 and 'editor?.addEventListener("input", () => {' not in code and 'lcPhase12NoteEditorMutationV2("after_article_edit");' in code,"Current binding source differs")
        require(b'export const $ = (id) => document.getElementById(id);' in assets["frontend/public/assets/js/core/dom.js"],"DOM helper differs")
    print("[PASS] Source-confirmed historical listener targeted missing #editor; current listener targets #doc-content",flush=True)
    return {"historical_listener":"#editor (absent)","current_listener":"#doc-content (present, editable)",
            "source_unmodified":True,"r2_diagnosis":"historical document model failed to capture visible input"}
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
        rows[n]={"before":x,"after":y,"change_percent":None,
                 "interpretation":"observed same user stimulus; historical edits not captured, not equal successful work"}
    rows["idle_requests"]={"before":b["requests_by_phase"]["idle"],"after":a["requests_by_phase"]["idle"],
                           "change_percent":round((a["requests_by_phase"]["idle"]-b["requests_by_phase"]["idle"])*100/b["requests_by_phase"]["idle"],3) if b["requests_by_phase"]["idle"] else None}
    rows["input_events_captured_in_model"]={"before":b["input_events_captured_in_model"],"after":a["input_events_captured_in_model"]}
    rows["final_edit_persisted"]={"before":b["final_edit_persisted"],"after":a["final_edit_persisted"]}
    fixed=(a["requests_by_phase"]=={"idle":0,"burst":1,"unchanged":0,"continuous":1,"settle":1}
           and a["requests_total"]==3 and a["input_events_captured_in_model"]==39 and a["input_events_not_captured_in_model"]==0
           and a["final_edit_persisted"] is True and a["final_text"]=="LC E continuous 34" and a["burst_last_edit_to_exact_payload_ms"] is not None
           and 0<=a["burst_last_edit_to_exact_payload_ms"]<=6500
           and a["continuous_last_edit_to_exact_payload_ms"] is not None
           and 0<=a["continuous_last_edit_to_exact_payload_ms"]<=6500)
    idle_improved=b["requests_by_phase"]["idle"]>0 and a["requests_by_phase"]["idle"]==0
    baseline_confirmed=(b["input_events_captured_in_model"]==0 and b["input_events_not_captured_in_model"]==39
                        and b["final_edit_persisted"] is False and b["final_text"]=="A Article 1"
                        and b["requests_total"]>0 and all(x=="A Article 1" for x in b["request_document_texts"])
                        and b["burst_last_edit_to_exact_payload_ms"] is None and b["continuous_last_edit_to_exact_payload_ms"] is None)
    persistence_improved=baseline_confirmed and fixed
    return {"metrics":rows,"document_binding_defect_reproduced":baseline_confirmed,"current_workload_pass":fixed,
            "idle_request_suppression_measured":idle_improved,"edit_capture_and_final_persistence_improvement_measured":persistence_improved,
            "successful_edit_throughput_ratio_available":False,"historical_exact_payload_latency":"not achieved in observation window",
            "measurable_improvement":idle_improved and persistence_improved,
            "qualification":fixed and idle_improved and persistence_improved,
            "qualification_basis":"same user input events, original stale saves versus corrected durable saves; no percentage claim for unlike successful work"}

def main():
    root=Path.cwd().resolve()
    require(os.name=="nt" and sys.flags.optimize==0 and root==Path(r"C:\Users\HP\Documents\LinkCraftor").resolve(),"Run from Windows LinkCraftor root, assertions enabled")
    require(Path(sys.executable).resolve()==(root/".venv/Scripts/python.exe").resolve(),"Use project virtual environment")
    require(digest(root/D_SCRIPT)==D_SHA,"Exact D-R3 script changed")
    d=runpy.run_path(str(root/D_SCRIPT),run_name="verified_d")
    c5=root/d["C5_SCRIPT"];require(digest(c5)==C5_SHA,"Exact C5 controller source changed")
    prior=runpy.run_path(str(c5),run_name="verified_c5")
    print("="*72+"\n12.11E-R3 - PAIRED PERFORMANCE WITH HISTORICAL INPUT-BINDING EVIDENCE\nPRODUCTION ACTIVATION: NO-GO\n"+"="*72,flush=True)
    e=check_retained(root,d)
    historical=read_historical(root)
    # Shared pinned dependencies are held constant; historical replaced files are exact.
    pinned_current={rel:(root/rel).read_bytes() for rel in d["PINS"] if rel.startswith("frontend/") or rel in (BACK,STORE)}
    for rel in list(pinned_current):
        require(sha(pinned_current[rel])==d["CANDIDATES"].get(rel,d["PINS"][rel]["sha256"]),"Current source differs: "+rel)
    # No snapshots of live data; no server shutdown or production port binding.
    shared={rel:sha(raw) for rel,raw in pinned_current.items() if rel.startswith("frontend/") and rel not in historical}
    old={**pinned_current,**{rel:raw for rel,raw in historical.items() if rel.startswith("frontend/") or rel in (BACK,STORE)}}
    binding_evidence=verify_input_binding(old,pinned_current)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    reports=root/"certification_reports/phase12"
    folder=reports/("PHASE12_11E_R3_PAIRED_"+stamp);folder.mkdir()
    final=reports/("PHASE12_11E_R3_FINAL_QUALIFICATION_"+stamp+".json")
    rec={"phase":"12.11E","revision":"R3","status":"E_COMPARISON_REVIEW_REQUIRED","production_activation":False,
         "application_files_modified":0,"customer_data_modified":False,"prior_accepted_checks":1348,
         "accepted_new_checks":0,"cumulative_accepted_checks":1348,"retained_regression_checks":166,
         "prior_e_report":str(root/E_REL),"prior_e_report_sha256":E_SHA,"historical_source_archive_sha256":ZIP_SHA,
         "historical_source_hashes":HIST_PINS,"current_source_hashes":{r:sha(raw) for r,raw in pinned_current.items()},
         "shared_pinned_dependencies":shared,"source_binding_evidence":binding_evidence,"current_performance_pass":True,"historical_comparison_verified":False,
         "e_qualified":False,"phase12_12_ready":False,
         "measurement_limits":"Controlled reconstruction of the autosave path: historical core and recovered supplemental bytes verified, other D-pinned dependencies held constant. Unpinned ancillary static assets use same installed bytes; unrelated APIs use the same fictional stubs. No claim of full historical deployment equivalence, production throughput, or physical disk I/O. Direct writes and atomic replacements are destination publication operations, reported separately. Timing includes in-process HTTP handling; input handler timing is a local responsiveness proxy. Paired fixed workload extends trailing observation to 32 seconds to allow legacy timer to complete; prior E workload remains separately retained. Historical source misbinds the editing handler; actual visible edits, model captures, and persisted text are observed separately. No old model updates are injected. Aggregate timings, byte counts and publication operations are observations for identical stimuli, not equal successfully persisted work; historical exact edit payload latency is unavailable if no edit reaches disk."}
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
    except Exception as exc:print("[REVIEW]",repr(exc),flush=True);sys.exit(1)

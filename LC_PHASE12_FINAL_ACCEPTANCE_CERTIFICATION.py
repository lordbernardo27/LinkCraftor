"""12.12: evidence-only scoped local acceptance. Does not launch servers, run
regressions, import the application, modify application code, or touch workspaces."""
import hashlib
import json
import os
import runpy
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Users\HP\Documents\LinkCraftor")
R3_STAMP = "20261222_161037_856167"
R3_NAME = "PHASE12_11E_R3_FINAL_QUALIFICATION_" + R3_STAMP + ".json"
SCRIPTS = {
    "r3": ("LC_PHASE12_E_R3_PAIRED_INPUT_BINDING_QUALIFICATION.py", "abdb4c259ff65e15b8a2f9ce040af820005e0fcf22efb384834ac4a80b83902b"),
    "e": ("LC_PHASE12_E_FINAL_TESTING_GATE.py", "962f131dad6e90038b16fe4450aae613c4e8c965bff7f10b26229dde6c91399d"),
    "d": ("LC_PHASE12_D_R3_REJECTION_RESTORE_BINDING.py", "4725a2485abc4d43d3087ed810705449fcb076422130b61228cc08858e672e29"),
    "c5": ("LC_PHASE12_C5_LOST_ACKNOWLEDGEMENT_RECONCILIATION.py", "4c235570415cea39820c25831efbfda4a150f343270e654733918159c7d440ba"),
}
GATES = {
    10: ("20261216_180845_473720", "SCOPED_LOCAL_RESTORATION", 1127, 12, ["multi_document_restoration_qualified", "document_identity_and_order_qualified", "article_edit_restoration_qualified", "active_document_restoration_qualified", "duplicate_restoration_prevention_qualified", "session_isolation_qualified", "workspace_isolation_qualified", "pending_changes_before_replacement_qualified", "malformed_restoration_protection_qualified", "restored_revision_continuity_qualified", "post_logout_restoration_qualified", "post_restoration_manual_save_qualified"]),
    9: ("20261216_163200_568182", "SCOPED_LOCAL_UX", 1075, 29, ["save_status_feedback_qualified", "acknowledgement_driven_notification_qualified", "failure_feedback_qualified", "revision_conflict_feedback_qualified", "live_region_semantics_qualified"]),
    8: ("20261215_234636_783437", "SCOPED_LOCAL_LOGOUT", 1032, 22, ["manual_save_shortcut_qualified", "conditional_logout_qualified", "failed_save_logout_protection_qualified", "duplicate_save_prevention_qualified", "shared_persistence_authority_qualified"]),
    7: ("20261215_232800_667310", "SCOPED_LOCAL_RECOVERY", 984, 20, ["transaction_recovery_qualified", "existing_session_rollback_qualified", "first_save_recovery_qualified", "interrupted_rollback_qualified", "invalid_recovery_journal_protection_qualified", "lost_acknowledgement_protection_qualified"]),
    6: ("20261215_224239_930549", "SCOPED_LOCAL_STORAGE", 929, 27, ["atomic_json_persistence_qualified", "required_session_storage_qualified", "interrupted_write_protection_qualified", "temporary_file_cleanup_qualified"]),
    5: ("20261215_214914_793222", "SCOPED_LOCAL_INTEGRITY", 870, 33, ["duplicate_navigation_rejected", "missing_active_navigation_rejected", "restored_ui_synchronized", "document_info_actual_ui_qualified", "shared_capture_identity_protection", "actual_browser_candidate_evidence_preserved"]),
}
NAMES = [
    "All approved corrections", "No unconditional requests", "No unchanged-data writes",
    "Document preservation", "Linking modifications", "Workspace isolation",
    "Storage integrity", "Saved-session compatibility", "Connect Domain",
    "Editor", "Phase 4 architecture", "Phase 11 architecture",
    "No obsolete active autosave handlers", "Collective regression",
    "Certification report", "PHASE 12 FINAL FUNCTIONAL ACCEPTANCE",
]
DISK_NAMES = ["P-D01 native requests and exact wire telemetry", "P-D02 foreign fictional sessions unchanged", "P-D03 final browser and actual native disk agree", "P-D04 no unintended browser errors, previews or native route errors"]

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def write_new(path, record):
    # Create a new report, never overwrite a previously accepted certificate.
    with path.open("x", encoding="utf-8") as f:
        json.dump(record, f, indent=2, ensure_ascii=True, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    require(load(path) == record, "Report roundtrip failed: " + str(path))

class Evidence:
    def __init__(self, root):
        self.root = root
        self.reports = root / "certification_reports/phase12"
        self.pins = {}
        self.checks = []

    def pin(self, path, expected=None):
        p = Path(path)
        if not p.is_absolute():
            p = self.root / p
        p = p.resolve()
        require(p.is_relative_to(self.root) and p.is_file(), "Missing or outside-root evidence: " + str(p))
        actual = digest(p)
        require(expected is None or actual == expected, "Fingerprint mismatch: " + str(p))
        rel = p.relative_to(self.root).as_posix()
        require(self.pins.get(rel, actual) == actual, "Evidence changed: " + rel)
        self.pins[rel] = actual
        return p

    def ref(self, record, key, hashkey=None, exact=None):
        p = Path(record[key])
        if not p.is_absolute():
            p = self.reports / p
        p = p.resolve()
        require(p.is_relative_to(self.reports.resolve()), "Unexpected report boundary: " + str(p))
        if exact is not None:
            require(p == exact.resolve(), "Unexpected evidence identity: " + str(p))
        h = record[hashkey or key + "_sha256"]
        require(isinstance(h, str) and len(h) == 64, "Invalid evidence fingerprint: " + key)
        return self.pin(p, h)

    def check(self, n, ok, detail):
        require(n == len(self.checks)+1, "Acceptance inventory order differs")
        require(ok, f"12.12.{n} {NAMES[n-1]}: {detail}")
        entry = {"id":f"12.12.{n}", "name":NAMES[n-1], "status":"PASS", "evidence":detail}
        self.checks.append(entry)
        print(f"[PASS] {entry['id']} {entry['name']}", flush=True)

    def recheck(self):
        for rel, h in self.pins.items():
            require(digest(self.root / rel) == h, "Protected evidence changed: " + rel)

def verify_lineage(ev, d):
    a_final = ev.reports / "PHASE12_11A_FINAL_INTEGRATION_GATE_20261216_190415_149921.json"
    a_rel = a_final.relative_to(ev.root).as_posix()
    a = load(ev.pin(a_final, d["PINS"][a_rel]["sha256"]))
    require(a["phase12_11A_integration_gate_passed"] is True and a["cumulative_successful_checks"] == 1183, "A final certificate differs")
    records = {}
    child = a
    for n, (stamp, label, prior, count, flags) in GATES.items():
        p = ev.ref(child, "previous_gate", exact=ev.reports / f"PHASE12_{n}_FINAL_INTEGRATION_GATE_{stamp}.json")
        rec = load(p)
        require(rec["phase"] == f"12.{n}" and rec["status"] == f"PASS_PHASE12_{n}_{label}_GATE" and
                rec[f"phase12_{n}_integration_gate_passed"] is True and rec["production_activation"] is False and
                rec["previous_successful_checks"] == prior and rec["cumulative_successful_checks"] == prior+count and
                rec["final_integration_checks_passed"] == count and len(rec["checks"]) == count and
                all(rec.get(flag) is True for flag in flags), "Historical gate differs: " + str(p))
        ev.ref(rec, "qualification_report")
        for key, hashkey in (("harness_path", "harness_sha256"), ("correction_report","correction_report_sha256"),
                             ("assessment_report","assessment_report_sha256"),
                             ("frontend_backup","frontend_backup_sha256"), ("backend_backup","backend_backup_sha256")):
            if key in rec and hashkey in rec:
                ev.ref(rec, key, hashkey)
        if "installation_journal" in rec:
            jp = ev.pin(rec["installation_journal"])
            require(jp.is_relative_to(ev.reports.resolve()) and load(jp)["state"] == "COMMITTED_LOCAL", "Uncommitted journal: " + str(jp))
        records[n] = rec
        child = rec
    prior = load(ev.ref(child, "previous_installation_report"))
    require(prior["status"] == "PASS_CANONICAL_NAVIGATION_INSTALLATION" and prior["cumulative_successful_checks"] == 839 and
            prior["production_activation"] is False, "Initial accepted navigation lineage differs")
    journal = ev.pin(prior["installation_journal"])
    require(journal.is_relative_to(ev.reports.resolve()) and load(journal)["state"]=="COMMITTED_LOCAL", "Initial installation journal differs")
    return records

def verify_pair(ev, r3, rec, historical, current, folder):
    expected_checks = [{"name":n,"status":"PASS"} for n in r3["CHECK_NAMES"]]
    summaries = {}
    for mode, assets in (("before",historical),("after",current)):
        path = ev.ref(rec, mode+"_report", exact=folder/mode/"browser_qualification.json")
        raw = load(path)
        b = raw["browser"]
        controller = raw["controller"]
        require(raw["phase"]=="12.11E-R3" and raw["mode"]==mode and raw["status"]=="PASS_PAIRED_MEASUREMENT" and
                raw["candidate_sha256"]==sha(assets[r3["FRONT"]]) and raw["backend_candidate_sha256"]==sha(assets[r3["BACK"]]) and
                raw["production_activation"] is False and raw["storage_released"] is True and not raw["harness_errors"] and
                b["status"]=="PASS" and b["checks"]==expected_checks and raw["browser_progress"]==expected_checks and
                raw["disk_checks"]==[{"name":n,"pass":True} for n in DISK_NAMES] and
                controller["actual_process_exit_verified"] is True and controller["job_active_processes_after"]==0 and
                not raw["independent_native_trace"] and not raw["receipt_trace"] and not raw["decision_trace"] and
                b["errors"]==b["alerts"]==b["previewRequests"]==[], "Retained paired report differs: "+mode)
        ev.pin(path.parent/"served_browser.js", raw["served_js_sha256"])
        trace=raw["native_trace"]
        require(len(trace)==len(b["requests"])==3 and all(
            x["status"]==q["status"]==200 and x["foreign_unchanged"] is True and x["wire_bytes"]==q["payload_bytes"] and
            x["request"]==q["payload"] and x["wire_bytes"]>0
            for x,q in zip(trace,b["requests"])), "Paired native wire evidence differs: "+mode)
        summary=r3["summarize"](raw)
        require(summary==rec[mode], "Paired summary does not reproduce certificate: "+mode)
        summaries[mode]=summary
    b,a=summaries["before"],summaries["after"]
    require(all(abs(b["phase_durations_ms"][n]-a["phase_durations_ms"][n])<=2200 for n in b["phase_durations_ms"]), "Paired timing differs")
    require(b["payload_bytes_total"]==2277 and a["payload_bytes_total"]==2858 and
            b["direct_destination_writes"]==21 and b["atomic_destination_replacements"]==0 and
            a["direct_destination_writes"]==0 and a["atomic_destination_replacements"]==30 and
            b["requests_by_phase"]=={"idle":1,"burst":0,"unchanged":0,"continuous":1,"settle":1} and
            a["requests_by_phase"]=={"idle":0,"burst":1,"unchanged":0,"continuous":1,"settle":1} and
            b["native_processing_ms_total"]==29.225 and a["native_processing_ms_total"]==1090.87 and
            a["burst_last_edit_to_exact_payload_ms"]==5005.8 and a["continuous_last_edit_to_exact_payload_ms"]==5016.4,
            "Paired data differs from observed console results")
    comp=r3["compare"](b,a)
    require(comp==rec["comparison"] and comp["qualification"] is True, "Paired comparison does not reproduce")
    job=load(ev.pin(folder/"windows_job_selftest.json"))
    ev.pin(folder/"windows_job_selftest.log", job["log_sha256"])
    require(job["job_active_processes_before"]>=2 and job["job_active_processes_after"]==0 and job["forced_while_root_running"] is True and job["actual_process_exit_verified"] is True, "Windows job proof differs")
    return b,a,comp

def main():
    root=Path.cwd().resolve()
    require(os.name=="nt" and root==ROOT.resolve() and sys.flags.optimize==0, "Use exact Windows LinkCraftor root with assertions enabled")
    require(Path(sys.executable).resolve()==(root/".venv/Scripts/python.exe").resolve() and Path(__file__).resolve().parent==root, "Use the LinkCraftor virtual environment; save script in project root")
    ev=Evidence(root)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    print("="*72+"\n12.12 - FINAL FUNCTIONAL ACCEPTANCE AND CERTIFICATION\nEvidence only: no server stop, no runtime rerun, no application changes\nPRODUCTION ACTIVATION: NO-GO\n"+"="*72,flush=True)
    modules={}
    for name,(rel,h) in SCRIPTS.items():
        modules[name]=runpy.run_path(str(ev.pin(rel,h)),run_name="lc_verified_"+name)
    r3,e,d,c5=(modules[k] for k in ("r3","e","d","c5"))
    rec=load(ev.pin(ev.reports/R3_NAME))
    require(rec["phase"]=="12.11E" and rec["revision"]=="R3" and rec["status"]=="PASS_E_FINAL_TESTING_GATE" and all(rec[k] is True for k in ("current_performance_pass","historical_comparison_verified","e_qualified","phase12_12_ready")) and
            rec["prior_accepted_checks"]==1348 and rec["accepted_new_checks"]==9 and rec["cumulative_accepted_checks"]==1357 and rec["retained_regression_checks"]==166 and
            rec["production_activation"] is False and rec["application_files_modified"]==0 and rec["customer_data_modified"] is False,
            "Exact R3 final qualification differs")
    prior_e=r3["check_retained"](root,d)
    ev.ref(rec,"prior_e_report",exact=root/r3["E_REL"])
    dpath,groups=e["validate_d"](root,d,c5)
    ev.pin(dpath,prior_e["d_report_sha256"])
    require(groups==prior_e["retained_regression_groups"],"Regression inventory differs from E")
    for item in groups:
        ev.pin(item["report"],item["sha256"])
    for rel,pin in d["PINS"].items():
        ev.pin(rel,d["CANDIDATES"].get(rel,pin["sha256"]))
    folder=dpath.parent/("PHASE12_11D_REGRESSION_"+e["D_STAMP"])
    dr=load(dpath)
    ev.pin(folder/"installation_journal.json")
    for rel,h in d["CANDIDATES"].items():
        ev.pin(folder/"candidate"/rel,h)
        ev.pin(folder/"backup"/rel,dr["original_hashes"][rel])
    ep=ev.ref(prior_e,"current_performance_report")
    ev.ref(prior_e,"historical_inventory")
    eraw=load(ep)
    require(eraw["mode"]=="e" and eraw["status"]=="PASS_E_CURRENT_PERFORMANCE" and eraw["storage_released"] is True and
            eraw["candidate_sha256"]==d["CANDIDATES"][d["FRONT"]] and eraw["backend_candidate_sha256"]==d["PINS"][d["BACK"]]["sha256"] and
            eraw["production_activation"] is False and not eraw["harness_errors"] and eraw["controller"]["actual_process_exit_verified"] is True and
            eraw["controller"]["job_active_processes_after"]==0 and eraw["browser"]["status"]=="PASS","Original current E browser evidence differs")
    require(eraw["browser"]["checks"]==prior_e["current_checks"] and eraw["disk_checks"]==prior_e["current_disk_checks"] and e["measured_summary"](eraw)==prior_e["current_performance_metrics"],"Current E measurement does not reproduce")
    ev.pin(ep.parent/"served_browser.js",eraw["served_js_sha256"])
    require(prior_e["current_performance_metrics"]["idle"]["requests"]==0 and prior_e["current_performance_metrics"]["unchanged"]["requests"]==0,"Current E scheduling evidence differs")
    old=r3["read_historical"](root)
    ev.pin(r3["ZIP_NAME"],r3["ZIP_SHA"])
    require(rec["historical_source_hashes"]==r3["HIST_PINS"] and rec["historical_source_archive_sha256"]==r3["ZIP_SHA"],"Historical source provenance differs")
    current={rel:(root/rel).read_bytes() for rel in d["PINS"] if rel.startswith("frontend/") or rel in (r3["BACK"],r3["STORE"])}
    require(rec["current_source_hashes"]=={r:sha(raw) for r,raw in current.items()},"Current measured source inventory differs")
    historical={**current,**{rel:raw for rel,raw in old.items() if rel.startswith("frontend/") or rel in (r3["BACK"],r3["STORE"])}}
    require(r3["verify_input_binding"](historical,current)==rec["source_binding_evidence"],"Binding evidence differs")
    b,a,comp=verify_pair(ev,r3,rec,historical,current,ev.reports/("PHASE12_11E_R3_PAIRED_"+R3_STAMP))
    lineage=verify_lineage(ev,d)
    reg={item["group"]:item["checks"] for item in groups}
    protected=("backend/server/main.py","backend/server/routes/files.py","backend/server/pipelines/connect_domain/four_pipeline_activation_coordinator.py","frontend/public/assets/js/app/api.js","frontend/public/index.html","frontend/public/assets/js/features/buckets.js")
    for rel in protected:
        ev.pin(rel,r3["HIST_PINS"][rel])
    app=current[r3["FRONT"]].decode("utf-8-sig")
    def section(name):
        start,end="// LC_PHASE12_"+name+"_BEGIN","// LC_PHASE12_"+name+"_END"
        require(app.count(start)==app.count(end)==1,"Retirement boundary differs: "+name)
        return app.split(start,1)[1].split(end,1)[0]
    c3path=ev.reports/"PHASE12_11C3_R4_FINAL_QUALIFICATION_20261218_170313_975117.json"
    c3rec=load(ev.pin(c3path))
    c3source=ev.pin(ev.reports/"PHASE12_11C3_R4_INSTALLATION_20261218_170313_975117/identity_source_regression.js",c3rec["source_regression_sha256"])
    require(c3rec["c3_qualified"] is True and c3rec["state"]=="COMMITTED_LOCAL" and
            "Verified Connect Domain identity boundary synchronized" in c3source.read_text(encoding="utf-8"),"Retained Connect Domain source regression differs")
    connect_anchor='const workspaceId = data.workspace_id;'
    require(app.count(connect_anchor)==1,"Canonical Connect Domain source anchor differs")
    connect=app.split(connect_anchor,1)[1].split("New workspace lifecycle binding failed",1)[0]
    connect_ok=all(x in connect for x in ('localStorage.setItem("lc_workspace_id", workspaceId);',
                     'localStorage.setItem("workspace_id", workspaceId);','lcPhase12RecordLifecycleV2(workspaceId, sessionId)'))
    timer=section("LEGACY_TIMER_RETIREMENT_V2")
    writer=section("LEGACY_COMPATIBILITY_V2")
    # These assertions verify the existing accepted scoped evidence, not new live runtime tests.
    ev.check(1, len(lineage)==6 and sum(reg.values())==166 and rec["cumulative_accepted_checks"]==1357,"Accepted lineage through 12.11E, exact installed D candidate fingerprints and rollback evidence.")
    ev.check(2, a["requests_by_phase"]["idle"]==0 and comp["idle_request_suppression_measured"],"Paired idle request 1 to 0 and original E idle check.")
    ev.check(3, a["requests_by_phase"]["unchanged"]==0 and prior_e["current_performance_metrics"]["unchanged"]["requests"]==0,"Actual Editor unchanged-input suppression; native disk evidence retained.")
    ev.check(4, a["final_edit_persisted"] and reg["A native regression"]==24 and reg["B original browser roundtrip"]==19 and lineage[10]["document_identity_and_order_qualified"],"Native full document/schema, actual Editor roundtrip and final exact text.")
    ev.check(5, reg["D actual link-decision Editor and native disk qualification"]==14 and reg["D native decision correction"]==5,"Retained D apply/undo/restore/reset/decision isolation evidence.")
    ev.check(6, lineage[10]["workspace_isolation_qualified"] and reg["C3 legacy actual termination and restart"]==41 and reg["C3 no_legacy actual termination and restart"]==27,"Native and actual browser isolation; foreign fictional sessions unchanged.")
    ev.check(7, lineage[6]["atomic_json_persistence_qualified"] and lineage[7]["transaction_recovery_qualified"] and reg["C5 transaction regression"]==4 and reg["C5 protected actual Editor and native disk regression"]==15,"Local atomic persistence, transaction rollback and exact acknowledgement proof.")
    ev.check(8, reg["A native regression"]==24 and reg["B original browser roundtrip"]==19 and lineage[10]["post_logout_restoration_qualified"],"Legacy saved-schema compatibility and actual complete roundtrip evidence.")
    ev.check(9, connect_ok and reg["C3 legacy actual termination and restart"]==41 and all(rel in ev.pins for rel in protected),"Retained C3 Connect Domain identity source regression and exact installed canonical lifecycle writes; not live domain activation.")
    ev.check(10, a["input_events_captured_in_model"]==39 and a["final_edit_persisted"] and lineage[5]["restored_ui_synchronized"] and lineage[9]["save_status_feedback_qualified"],"Actual model binding, durable final content and retained Editor status/restoration checks.")
    ev.check(11, all(rel in ev.pins for rel in ("backend/server/routes/files.py","frontend/public/assets/js/app/api.js","frontend/public/index.html")) and reg["B original browser roundtrip"]==19,"Phase 4 autosave-facing protected source and original document roundtrip; not independent whole-architecture recertification.")
    ev.check(12, all(rel in ev.pins for rel in ("backend/server/main.py","backend/server/pipelines/connect_domain/four_pipeline_activation_coordinator.py")),"Phase 11 coordinator and server entrypoint unchanged from exact historical source; no live pipeline activation.")
    ev.check(13, "clearInterval(" in timer and "window.LC_AUTOSAVE_TIMER = null" in timer and "setInterval(" not in timer and "legacy_direct_writer_retired" in writer and "bridge.compatibility(reason)" in writer,"Legacy unconditional timer/direct writer retired; explicitly deferred import compatibility retained.")
    ev.check(14, sum(reg.values())==166 and len(prior_e["current_checks"])+len(prior_e["current_disk_checks"])==9 and comp["qualification"],"166 retained consolidated regressions, 9 accepted current performance checks and paired comparison; no duplicate counting.")
    ev.recheck()
    manifest=ev.reports/("PHASE12_12_ACCEPTANCE_EVIDENCE_"+stamp+".json")
    limits=["Scoped local functional acceptance of the approved Phase 12 autosave/lifecycle changes only.",
            "Phase 4/11 checks protect the verified autosave-facing integration boundaries; no independent certification of either entire architecture.",
            "No production deployment, customer authorization, distributed storage, physical power loss or cloud load certification.",
            "Import pathways explicitly deferred to Phase 14 remain compatible; no new import qualification.",
            rec["measurement_limits"]]
    body={"phase":"12.12","kind":"final_acceptance_evidence","prior_accepted_checks":1357,"production_activation":False,
          "checks":list(ev.checks),"retained_regressions":groups,"paired_summary":{"before":b,"after":a,"comparison":comp},
          "validated_file_sha256":dict(ev.pins),"scope_limits":limits,"application_files_modified":0,"customer_data_modified":False,
          "runtime_tests_rerun":0}
    write_new(manifest,body)
    mh=digest(manifest)
    ev.pin(manifest,mh)
    ev.check(15, load(manifest)==body,"New evidence manifest written, reread and fingerprinted: "+manifest.name)
    ev.recheck()
    ev.check(16, len(ev.checks)==15 and all(x["status"]=="PASS" for x in ev.checks),"All fifteen prerequisite acceptance assertions verified; final scoped certificate to be committed.")
    final=ev.reports/("PHASE12_12_FINAL_ACCEPTANCE_CERTIFICATION_"+stamp+".json")
    record={"phase":"12.12","status":"PASS_PHASE12_FINAL_SCOPED_LOCAL_FUNCTIONAL_ACCEPTANCE","phase12_final_functional_acceptance":True,
            "scope":"approved local functional scope","prior_accepted_checks":1357,"final_acceptance_checks":16,
            "accepted_new_checks":16,"cumulative_accepted_checks":1373,"new_checks_kind":"evidence-only acceptance assertions, not additional runtime tests",
            "checks":ev.checks,"evidence_manifest":str(manifest),"evidence_manifest_sha256":mh,"production_activation":False,
            "application_files_modified":0,"customer_data_modified":False,"runtime_tests_rerun":0,"scope_limits":limits}
    # No PASS certificate is published unless complete evidence is rechecked.
    temp=final.with_suffix(".json.pending")
    write_new(temp,record)
    ev.recheck()
    require(not final.exists(),"Final certificate already exists")
    os.rename(temp,final)
    require(load(final)==record,"Final certificate reread failed")
    print("="*72+"\n12.12: PASS_PHASE12_FINAL_SCOPED_LOCAL_FUNCTIONAL_ACCEPTANCE",flush=True)
    print("Final acceptance assertions: 16/16 | Existing accepted checks: 1357 | Cumulative accepted checks: 1373",flush=True)
    print("Runtime tests rerun: 0 | Application files modified: 0 | Customer data modified: 0",flush=True)
    print("PRODUCTION ACTIVATION: NO-GO\nREPORT: "+str(final)+"\nEVIDENCE: "+str(manifest),flush=True)

if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        traceback.print_exc()
        print("[REVIEW] 12.12 not accepted: "+str(exc),flush=True)
        print("Accepted baseline: 1357 | Production activation: NO-GO",flush=True)
        sys.exit(2)

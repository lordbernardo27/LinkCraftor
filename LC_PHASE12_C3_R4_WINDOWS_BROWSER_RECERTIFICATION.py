# LinkCraftor C3-R4: reuse exact R3 41-check evidence; qualify only no-legacy with a verified Windows test job.
import sys
import subprocess
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd().resolve()
sys.path.insert(0, str(ROOT))
REPORTS = ROOT / "certification_reports/phase12"
R6 = REPORTS / "PHASE12_11C2B_R6_COMBINED_REGRESSION_20261218_012247_894215.json"
R7 = REPORTS / "PHASE12_11C2B_R7_PROTECTED_INSTALLATION_20261218_134928_962317.json"
JOURNAL = REPORTS / "PHASE12_11C2B_R7_INSTALLATION_20261218_134928_962317/installation_journal.json"
BACKUP = JOURNAL.parent / "app.js.before_R7"
R6_HARNESS = REPORTS / "testing_harnesses/phase12_11C2B_R6_combined_regression_20261218_012227_296727.py"
CANDIDATE = REPORTS / "testing_candidates/app.phase12_11C2B_R5B_R4_20261217_201437_995631.js"
GATE = REPORTS / "PHASE12_11B_FINAL_INTEGRATION_GATE_20261216_191132_446980.json"
FRONT_REL = "frontend/public/assets/js/app.js"
OLD_FRONT = "8b6d2d437265c5030c5f2025419fac813b468d105918d56c5a81f6195eabc54d"
NEW_FRONT = "5646bfe5a33138754d1a8ad9130804bc3927249e5d59067fa905c5d2c47b81c1"
R8_HARNESS = REPORTS / "testing_harnesses/phase12_11C2B_R8_candidate_20261218_144113_919208.py"
CORRECTED_CANDIDATE = R8_HARNESS.with_suffix(".candidate.js")
R8_HARNESS_HASH = "9f4e1a4723d37c5937e86aee1b76a507a39b061733a72ab60a59086f2fbedb9a"
R8_TEST = REPORTS / "testing_harnesses/phase12_11C2B_R8_source_test_20261218_144113_919208.js"
R8_TEST_HASH = "277d2f2035dca7a0176398cb0ba49a93a58665ec2607971d4315818f277773ac"
R8_GATE = REPORTS / "PHASE12_11C2B_R8_CANDIDATE_QUALIFICATION_20261218_144134_603815.json"
R8_RUN = REPORTS / "PHASE12_11C2B_R8_CANDIDATE_RUN_20261218_144134_603815"
FAILED_RUN = REPORTS / "PHASE12_11C2B_FINAL_RECERTIFICATION_RUN_20261218_142545_194934/legacy.json"
FAILED_GATE = REPORTS / "PHASE12_11C2B_FINAL_RECERTIFICATION_20261218_142545_194934.json"

CORRECTED_HASH = 'fa304ef275cb240fee356b954328841505ec36a487a299a6406f2fb00606e9c0'
HARN_HASH = "37836ada3d9c062b4818b736ed3555915a79d3df919f15d3f33b4b695ec19414"
R6_HASH = "d3296b0dd23c43315ecf1c54da1f786184163d99efe65f9667bde1fa749d28e6"
R7_HASH = "ec405497593cf05ef64420acf90f4df81041d7202f41611ecdafb25ac2a90623"
Q21_NAME = "Q21 Original missing legacy identity and cache: native baseline and recovery preserved"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def preflight(installed, current_hash=CORRECTED_HASH):
    require(sys.flags.optimize == 0, "Python assertions must be enabled")
    require(ROOT == Path(r"C:\Users\HP\Documents\LinkCraftor").resolve(),
            "Run this script from the LinkCraftor project root")
    pins = {CORRECTED_CANDIDATE:CORRECTED_HASH, R6:R6_HASH, R7:R7_HASH, JOURNAL:R7_HASH,
            R6_HARNESS:HARN_HASH, CANDIDATE:NEW_FRONT, BACKUP:OLD_FRONT,
            R8_HARNESS:R8_HARNESS_HASH, R8_TEST:R8_TEST_HASH}
    for path, expected in pins.items():
        require(path.is_file() and digest(path) == expected, f"Evidence mismatch: {path}")
    r6, r7, gate = read_json(R6), read_json(R7), read_json(GATE)
    require(r6["status"] == "PASS_C2B_COMBINED_RECOVERY_REGRESSION" and
            r6["checks_passed"] == r6["checks_executed"] == len(r6["checks"]) == 31 and
            r6["checks_failed"] == 0 and all(c["status"] == "PASS" for c in r6["checks"]),
            "R6 qualification is incomplete")
    require(r7["state"] == "COMMITTED_LOCAL" and
            r7["status"] == "PASS_C2B_R7_PROTECTED_INSTALLATION" and
            r7["candidate_installed"] is True and r7["accepted_checks"] == 1251 and
            r7["c2b_final_recertification_passed"] is False and
            r7["production_activation"] is False and
            r7["previous_r6_qualification_sha256"] == R6_HASH and
            r7["harness_sha256"] == HARN_HASH and
            read_json(JOURNAL) == r7,
            "R7 commit lineage mismatch")
    require(gate["phase12_11B_integration_gate_passed"] is True and
            gate["cumulative_successful_checks"] == 1216 and
            gate["protected_files"] == r6["protected_files"],
            "Prior accepted baseline lineage mismatch")
    expected = dict(r6["protected_files"])
    require(expected.get(FRONT_REL) == OLD_FRONT, "Old frontend fingerprint mismatch")
    expected[FRONT_REL] = NEW_FRONT
    require(expected == r7["protected_files"], "R7 changed more than the qualified frontend")
    if installed:
        expected[FRONT_REL] = current_hash
    for relative, fingerprint in expected.items():
        path = (ROOT / relative).resolve()
        require(path.is_relative_to(ROOT) and path.is_file() and digest(path) == fingerprint,
                f"Installed protected source mismatch: {relative}")
    pins[GATE] = digest(GATE)
    pins[Path(__file__).resolve()] = digest(Path(__file__).resolve())
    return r6, r7, pins

def identities(record):
    return [(c["group"], c["name"]) for c in record["checks"]]

def write_json_new(path, data):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=True)
    require(read_json(path) == data, f"Evidence write verification failed: {path}")

def expected_inventories(r6):
    full = identities(r6)
    missing = [item for item in full if not (
        item[0] == "INTEGRATED_BROWSER" and
        item[1].split(" ", 1)[0] in {"Q16","Q17","Q18","Q19","Q20"})]
    last = max(i for i,item in enumerate(missing) if item[0] == "INTEGRATED_BROWSER")
    missing.insert(last+1, ("INTEGRATED_BROWSER", Q21_NAME))
    require(len(full)==31 and len(missing)==27 and len(set(full)|set(missing))==32,
            "Unexpected exact check inventory")
    return {"legacy":full, "no_legacy":missing}


def validate_run(rec, mode, expected, protected, installed_hash, status, source):
    require(rec["status"] == status and rec["mode"] == mode and
            rec["checks_executed"] == rec["checks_passed"] == len(expected) and
            rec["checks_failed"] == 0 and rec["qualification_complete"] is True and
            identities(rec) == expected and all(c["status"] == "PASS" for c in rec["checks"]) and
            rec["installed_frontend_sha256"] == installed_hash and
            rec["tested_candidate_sha256"] == rec["candidate_sha256"] == CORRECTED_HASH and
            Path(rec["candidate_path"]).resolve() == source.resolve() and
            rec["protected_files"] == protected and rec["customer_data_modified"] is False and
            rec["application_files_modified"] == 0 and rec["production_activation"] is False and
            rec["accepted_checks"] == 1251 and rec["candidate_installed"] is (installed_hash == CORRECTED_HASH),
            f"{mode}: Qualification or source identity mismatch")
    e = rec["process_evidence"]
    require(e["termination_executed"] is True and e["restart_executed"] is True and
            e["same_profile_reused"] is True and e["restart_report_received"] is True and
            e["first_pid"] != e["restarted_pid"] and
            e["termination_controller"]["actual_process_exit_verified"] is True and
            e["controlled_precommit_interruption"] is True and
            e["native_baseline_preserved_after_kill"] is True and
            e["native_posts_at_termination"] == e["native_posts_after_termination"] == e["native_posts_after_restart"] and
            all(x["native_dispatched"] is False for x in e["interrupted_transport_requests"]),
            f"{mode}: Native precommit interruption evidence mismatch")
    d = rec["browser_result"]["crashDiagnostics"]
    require(rec["browser_result"]["status"] == "PASS" and not rec["browser_result"].get("errors",[]) and
            all(d.get(k) is True for k in (
                "completeCheckpointRecovered","startupDiscoveryVerified","editorReconstructionVerified",
                "nativeReturnVerified","checkpointRetainedAfterReview")) and
            d["recoveryOpenOutcome"]["result"]["revisionMatches"] is True and
            d["nativeReturnOutcome"]["result"]["checkpointRetained"] is True,
            f"{mode}: Recovery diagnostics mismatch")
    if mode == "legacy":
        require(all(d.get(k) is True for k in (
            "changedLegacyCacheRejected","divergentLegacyHandoffVerified","competingWritersVerified",
            "emptyRecoveryVerified","storageFailureVerified","coalescedCheckpointWritesVerified")),
            "Legacy recovery diagnostics incomplete")
    else:
        p = d["noLegacyPreboot"]
        require(d["noLegacyRecoveryVerified"] is True and p["raw"] is None and
                p["identity"] == {"workspace":None,"legacyWorkspace":None,"session":None},
                "Original absent-cache/identity scenario not proved")


def prior_r8(r6, r7):
    expected = expected_inventories(r6)
    g = read_json(R8_GATE)
    require(g["status"] == "PASS_C2B_R8_CORRECTION_CANDIDATE" and
            g["correction_candidate_qualified"] is True and g["c2b_final_recertification_passed"] is False and
            g["r6_sha256"] == R6_HASH and g["r7_sha256"] == R7_HASH and
            g["installed_frontend_sha256"] == NEW_FRONT and g["tested_candidate_sha256"] == CORRECTED_HASH and
            Path(g["tested_candidate_path"]).resolve() == CORRECTED_CANDIDATE.resolve() and
            g["protected_files"] == r7["protected_files"] and g["protected_application_unchanged"] is True and
            g["unique_candidate_checks"] == 32 and g["total_check_executions_expected"] == 58 and
            g["previous_accepted_checks"] == g["cumulative_successful_checks"] == 1251 and
            g["accepted_certification_checks_added"] == 0 and
            g["c3_ready"] is False and g["production_activation"] is False and
            g["error"] is None and set(g["runs"]) == set(expected), "R8 candidate gate mismatch")
    pins = {R8_GATE:digest(R8_GATE)}
    for mode, inventory in expected.items():
        path = R8_RUN / (mode+".json")
        r = g["runs"][mode]
        require(Path(r["path"]).resolve() == path.resolve() and r["sha256"] == digest(path) and
                r["passed"] == r["expected"] == len(inventory) and
                r["status"] == "PASS_C2B_R8_CANDIDATE_ISOLATED_PASS",
                f"{mode}: R8 report fingerprint/summary mismatch")
        validate_run(read_json(path), mode, inventory, r7["protected_files"], NEW_FRONT,
                     "PASS_C2B_R8_CANDIDATE_ISOLATED_PASS", CORRECTED_CANDIDATE)
        pins[path] = r["sha256"]
    failure, gate = read_json(FAILED_RUN), read_json(FAILED_GATE)
    require(failure["checks_passed"]==24 and failure["checks_failed"]==7 and
            {x["name"].split(" ",1)[0] for x in failure["checks"] if x["status"]=="FAIL"} ==
            {"Q14","Q15","Q16","Q17","Q18","Q19","H02"} and
            gate["status"]=="C2B_FINAL_REVIEW_REQUIRED" and
            gate["runs"]["legacy"]["sha256"]==digest(FAILED_RUN), "Prior failed evidence mismatch")
    pins.update({FAILED_RUN:digest(FAILED_RUN), FAILED_GATE:digest(FAILED_GATE)})
    return pins


def verify_pins(pins):
    for path, expected in pins.items():
        require(path.is_file() and digest(path) == expected, f"Evidence changed: {path}")


R9_SCRIPT = ROOT/"LC_PHASE12_C2B_R9_INSTALL_AND_RECERTIFY.py"
R9_SCRIPT_HASH = "f8c3cdb8c53bf3cdc9a80bf479aa7b3bc5c2c817250f1f43fd4cdf9f6b4e78b1"
R9_DIR = REPORTS/"PHASE12_11C2B_R9_INSTALLATION_20261218_150419_492332"
R9_FINAL = REPORTS/"PHASE12_11C2B_R9_FINAL_INSTALLED_RECERTIFICATION_20261218_150419_492332.json"
C3_BROWSER_NAMES = ['C3-01 Full native snapshots and existing checkpoint inventory preserved', 'C3-02 Identical writer ID remains isolated across workspace and session keys', 'C3-03 Mixed lifecycle payloads and foreign recovery cache keys rejected', 'C3-04 Actual session and workspace navigation reject a detached foreign recovery selection', 'C3-05 Independent native writer advances revision and stale compare-and-save fails closed', 'C3-06 Native receipt cannot retire foreign or different recovery snapshots', 'C3-07 Actual reopened native revision places older recovered work in protected divergent review', 'C3-08 Native return restores the new revision and retains all independent recovery records']
C3_DISK_NAMES = [
    "C3-D01 Exact independent native commit and stale conflict verified on disk",
    "C3-D02 Final native snapshots protected from recovery and foreign changes"
]
C3_DIAGNOSTICS = (
    "c3FullBaseline","c3SameWriterIsolation","c3MixedIdentityRejected","c3NavigationIsolated",
    "c3NativeRevisionCAS","c3ReceiptIsolation","c3RealDivergenceProtected","c3NativeReturnAndRetention"
)

def c3_preflight(current_hash=CORRECTED_HASH):
    r6,r7,pins = preflight(installed=True,current_hash=current_hash)
    pins.update(prior_r8(r6,r7))
    require(digest(R9_SCRIPT)==R9_SCRIPT_HASH,"R9 certification script identity changed")
    gate = read_json(R9_FINAL)
    journal = R9_DIR/"installation_journal.json"
    backup = R9_DIR/"app.js.before_R8"
    protected = dict(r7["protected_files"])
    protected[FRONT_REL]=CORRECTED_HASH
    require(read_json(journal)==gate and digest(backup)==NEW_FRONT and
            gate["state"]=="COMMITTED_LOCAL" and gate["status"]=="PASS_C2B_FINAL_INSTALLED_RECERTIFICATION" and
            gate["candidate_installed"] is True and gate["c2b_final_recertification_passed"] is True and
            gate["c3_ready"] is True and gate["production_activation"] is False and
            gate["cumulative_successful_checks"]==1283 and gate["accepted_certification_checks_added"]==32 and
            gate["installed_frontend_sha256"]==CORRECTED_HASH and gate["protected_files"]==protected and
            gate["certification_script_sha256"]==R9_SCRIPT_HASH and
            gate["candidate_gate_sha256"]==pins[R8_GATE] and
            gate["error"] is None and Path(gate["backup"]).resolve()==backup.resolve(),
            "C2B final installation/certification gate mismatch")
    expected=expected_inventories(r6)
    require(set(gate["runs"])==set(expected),"C2B final evidence incomplete")
    for mode,inventory in expected.items():
        path=R9_DIR/(mode+".json")
        run=gate["runs"][mode]
        require(Path(run["path"]).resolve()==path.resolve() and digest(path)==run["sha256"] and
                run["passed"]==run["expected"]==len(inventory),"C2B final mode report mismatch")
        validate_run(read_json(path),mode,inventory,protected,CORRECTED_HASH,
                     "PASS_C2B_R9_INSTALLED_ISOLATED_PASS",ROOT/FRONT_REL)
        pins[path]=run["sha256"]
    pins.update({R9_SCRIPT:R9_SCRIPT_HASH,R9_FINAL:digest(R9_FINAL),journal:digest(journal),backup:NEW_FRONT})
    protected[FRONT_REL]=current_hash
    return r6,r7,pins,protected

def c3_inventory(r6):
    inventory=identities(r6)
    pos=max(i for i,x in enumerate(inventory) if x[0]=="INTEGRATED_BROWSER")+1
    inventory[pos:pos]=[("INTEGRATED_BROWSER",x) for x in C3_BROWSER_NAMES]
    pos=max(i for i,x in enumerate(inventory) if x[0]=="DISK_PROTECTION")+1
    inventory[pos:pos]=[("DISK_PROTECTION",x) for x in C3_DISK_NAMES]
    require(len(inventory)==41 and len(set(inventory))==41,"C3 check inventory mismatch")
    return inventory

NEW_C3_HASH="d898ef2be36ba45a8dd7788af983db30a55c781977c8f6e722241685e7072215"
SOURCE_EDITS=[(b'        localStorage.setItem("lc_workspace_id", workspaceId);\r\n        localStorage.setItem("lc_domain", cleanDomain);', b'        localStorage.setItem("lc_workspace_id", workspaceId);\r\n        localStorage.setItem("workspace_id", workspaceId);\r\n        localStorage.setItem("lc_domain", cleanDomain);'), (b'    try { localStorage.setItem("lc_workspace_id", workspaceId); localStorage.setItem("lc_active_session_id_" + workspaceId, sessionId); } catch {}', b'    try { localStorage.setItem("lc_workspace_id", workspaceId); localStorage.setItem("workspace_id", workspaceId); localStorage.setItem("lc_active_session_id_" + workspaceId, sessionId); } catch {}')]
C3_OLD_SCRIPT=ROOT/"LC_PHASE12_C3_ISOLATION_REVISION_SAFETY.py"
C3_OLD_SCRIPT_HASH="6166122c0dfbe8e6f90d9a59f07bdbf543eede757c17fa6f8fb49c28ff73f79b"
C3_FAILED=REPORTS/"PHASE12_11C3_ISOLATION_RUN_20261218_151729_965543/legacy.json"
C3_FAILED_GATE=REPORTS/"PHASE12_11C3_RECOVERY_ISOLATION_REVISION_SAFETY_20261218_151729_965543.json"

def failed_c3_pins():
    require(digest(C3_OLD_SCRIPT)==C3_OLD_SCRIPT_HASH,"Failed C3 harness changed")
    failure=read_json(C3_FAILED)
    gate=read_json(C3_FAILED_GATE)
    require(failure["status"]=="C3_ISOLATED_REVIEW_REQUIRED" and
            failure["checks_executed"]==37 and failure["checks_passed"]==33 and failure["checks_failed"]==4 and
            failure["installed_frontend_sha256"]==CORRECTED_HASH and
            gate["status"]=="C3_REVIEW_REQUIRED" and gate["cumulative_successful_checks"]==1283 and
            gate["run"]["sha256"]==digest(C3_FAILED), "Failed C3 report lineage changed")
    errors=[x for x in failure["checks"] if x["status"]=="FAIL"]
    require({x["name"] for x in errors}=={C3_BROWSER_NAMES[3],"Navigation does not request native original preview",*C3_DISK_NAMES},
            "Original failed check identities differ")
    primary=next(x for x in errors if x["name"]==C3_BROWSER_NAMES[3])
    result=failure["browser_result"]
    alerts=result.get("alerts",[])
    print("FAILED BROWSER CONTEXT:",json.dumps(result.get("context")),flush=True)
    print("FAILED BROWSER ALERTS:",json.dumps(alerts),flush=True)
    require("Wrong lifecycle identity" in primary["error"] and ":16688:5" in primary["error"] and
            result.get("context") is None and any("Restored lifecycle binding failed" in str(x) for x in alerts),
            "Failed report did not corroborate the exact C workspace identity-binding defect. No source change authorized; return displayed diagnostics.")
    return {C3_OLD_SCRIPT:C3_OLD_SCRIPT_HASH,C3_FAILED:digest(C3_FAILED),C3_FAILED_GATE:digest(C3_FAILED_GATE)}

R1_SCRIPT=ROOT/"LC_PHASE12_C3_R1_IDENTITY_CORRECTION_AND_QUALIFICATION.py"
R1_SCRIPT_HASH="3048b83461aee5e08e8316a46a28e718c91b2b92002be55dcd40283d514a2c9a"
R1_DIR=REPORTS/"PHASE12_11C3_R1_INSTALLATION_20261218_152713_081427"
R1_RUN=R1_DIR/"legacy.json"
R1_GATE=REPORTS/"PHASE12_11C3_R1_FINAL_QUALIFICATION_20261218_152713_081427.json"

def failed_r1_pins():
    require(digest(R1_SCRIPT)==R1_SCRIPT_HASH,"Historical R1 script fingerprint changed")
    g=read_json(R1_GATE)
    r=read_json(R1_RUN)
    result=r.get("browser_result",{})
    print("R1 BROWSER RESULT:",json.dumps(result,ensure_ascii=True),flush=True)
    print("R1 PROCESS EVIDENCE:",json.dumps(r.get("process_evidence",{}),ensure_ascii=True),flush=True)
    j=R1_DIR/"installation_journal.json"
    require(read_json(j)==g and g["state"]=="ROLLED_BACK" and g["status"]=="C3_R1_REVIEW_REQUIRED" and
            g["installed_frontend_sha256"]==CORRECTED_HASH and g["cumulative_successful_checks"]==1283 and
            g["runs"]["legacy"]["sha256"]==digest(R1_RUN) and
            g["runs"]["legacy"]["passed"]==6 and g["runs"]["legacy"]["expected"]==41 and
            r["status"]=="C3_R1_ISOLATED_REVIEW_REQUIRED" and r["installed_frontend_sha256"]==NEW_C3_HASH and
            r["checks_passed"]==6 and r["checks_failed"]==5 and r["checks_executed"]==13 and
            not any(x["group"]=="INTEGRATED_BROWSER" for x in r["checks"]),
            "R1 failure, rollback or evidence identity mismatch")
    backup=R1_DIR/"app.js.before_C3_R1"
    candidate=R1_DIR/"app.js.candidate"
    require(digest(backup)==CORRECTED_HASH and digest(candidate)==NEW_C3_HASH,"R1 retained source evidence changed")
    # A reported early application exception is actionable; do not overwrite or retry it blindly.
    require(result.get("status")=="REVIEW" and result.get("error")=="Browser final report unavailable",
            "R1 recorded a specific browser failure rather than a missing report. Return the printed browser evidence; no source changed.")
    return {R1_SCRIPT:R1_SCRIPT_HASH,R1_RUN:digest(R1_RUN),R1_GATE:digest(R1_GATE),j:digest(j),
            backup:CORRECTED_HASH,candidate:NEW_C3_HASH}

R3_SCRIPT=ROOT/"LC_PHASE12_C3_R3_REPORTING_COLLISION_CORRECTION.py"
R3_SCRIPT_HASH="1fd2d8545f75fa09cc21d1cf4ce01f084fcc2c8f75fd24d4a19ced16cb39c3c4"
R3_DIR=REPORTS/"PHASE12_11C3_R3_INSTALLATION_20261218_161022_703733"
R3_GATE=REPORTS/"PHASE12_11C3_R3_FINAL_QUALIFICATION_20261218_161022_703733.json"
R3_LEGACY=R3_DIR/"legacy.json"

def mode_artifact_pins(data,folder,mode,labels):
    diag=data["startup_evidence"]
    expected_log=folder/(mode+"_browser.log")
    require(Path(diag["browser_log_path"]).resolve()==expected_log.resolve() and
            digest(expected_log)==diag["browser_log_sha256"],"Browser evidence log mismatch")
    pins={expected_log:diag["browser_log_sha256"]}
    artifacts=diag["served_javascript"]
    require(len(artifacts)==len(labels),"Invalid served JavaScript evidence count")
    for label,evidence in zip(labels,artifacts):
        artifact=folder/(mode+"_"+label+"_served.js")
        require(Path(evidence["path"]).resolve()==artifact.resolve() and digest(artifact)==evidence["sha256"],
                "Served JavaScript evidence mismatch")
        pins[artifact]=evidence["sha256"]
    return pins

def validate_c3_mode(data,mode,inventory,protected,status,job_required=False):
    require(data["status"]==status and data["mode"]==mode and data["checks_failed"]==0 and
            data["checks_executed"]==data["checks_passed"]==len(inventory) and
            data["qualification_complete"] is True and identities(data)==inventory and
            all(x["status"]=="PASS" for x in data["checks"]) and
            data["installed_frontend_sha256"]==data["tested_candidate_sha256"]==data["candidate_sha256"]==NEW_C3_HASH and
            Path(data["candidate_path"]).resolve()==(ROOT/FRONT_REL).resolve() and
            data["protected_files"]==protected and data["accepted_checks"]==1283 and
            data["application_files_modified"]==0 and data["customer_data_modified"] is False and data["production_activation"] is False,
            f"{mode}: full qualification or source identity mismatch")
    e=data["process_evidence"]
    require(e["termination_executed"] is True and e["restart_executed"] is True and
            e["same_profile_reused"] is True and e["restart_report_received"] is True and
            e["first_pid"]!=e["restarted_pid"] and
            e["termination_controller"]["actual_process_exit_verified"] is True and
            e["controlled_precommit_interruption"] is True and e["native_baseline_preserved_after_kill"] is True and
            e["native_posts_at_termination"]==e["native_posts_after_termination"]==e["native_posts_after_restart"] and
            all(x["native_dispatched"] is False for x in e["interrupted_transport_requests"]),
            f"{mode}: process and native protection evidence mismatch")
    if job_required:
        tc=e["termination_controller"]
        require(tc["controller"]=="windows_job_object" and tc["target_pid"]==e["first_pid"] and
                tc["forced_while_root_running"] is True and tc["job_active_processes_after"]==0 and
                e["final_cleanup"]["job_active_processes_after"]==0,"Windows test job termination evidence incomplete")
    d=data["browser_result"]["crashDiagnostics"]
    require(data["browser_result"]["status"]=="PASS" and not data["browser_result"].get("errors",[]) and
            all(d.get(k) is True for k in ("completeCheckpointRecovered","startupDiscoveryVerified","editorReconstructionVerified",
                                              "nativeReturnVerified","checkpointRetainedAfterReview")),
            f"{mode}: browser recovery diagnostics mismatch")
    if mode=="legacy":
        require(all(d.get(k) is True for k in C3_DIAGNOSTICS+("changedLegacyCacheRejected","divergentLegacyHandoffVerified",
                    "competingWritersVerified","emptyRecoveryVerified","storageFailureVerified","coalescedCheckpointWritesVerified")),
                "R3 C3/legacy diagnostic evidence incomplete")
    else:
        require(d["noLegacyRecoveryVerified"] is True and d["noLegacyPreboot"]["raw"] is None and
                d["noLegacyPreboot"]["identity"]=={"workspace":None,"legacyWorkspace":None,"session":None},
                "Original absent-cache/identity scenario not proved")

def prior_r3_pins(r6,protected):
    require(digest(R3_SCRIPT)==R3_SCRIPT_HASH,"R3 exact script fingerprint mismatch")
    gate=read_json(R3_GATE)
    journal=R3_DIR/"installation_journal.json"
    old=R3_DIR/"app.js.before_C3_R1"
    new=R3_DIR/"app.js.candidate"
    restored=dict(protected);restored[FRONT_REL]=CORRECTED_HASH
    tested=dict(protected);tested[FRONT_REL]=NEW_C3_HASH
    require(read_json(journal)==gate and gate["state"]=="ROLLED_BACK" and gate["status"]=="C3_R3_REVIEW_REQUIRED" and
            gate["installed_frontend_sha256"]==gate["previous_frontend_sha256"]==CORRECTED_HASH and
            gate["certification_script_sha256"]==R3_SCRIPT_HASH and gate["protected_files"]==restored and
            gate["accepted_certification_checks_added"]==0 and gate["cumulative_successful_checks"]==1283 and
            gate["error"]=="no_legacy: complete installed recertification failed" and
            gate["c3_qualified"] is False and gate["customer_data_modified"] is False and gate["production_activation"] is False and
            digest(old)==CORRECTED_HASH and digest(new)==NEW_C3_HASH and
            set(gate["runs"])=={"legacy","no_legacy"},"R3 rollback/source/report identity mismatch")
    pins={R3_SCRIPT:R3_SCRIPT_HASH,R3_GATE:digest(R3_GATE),journal:digest(journal),old:CORRECTED_HASH,new:NEW_C3_HASH}
    for mode,total in (("legacy",41),("no_legacy",27)):
        path=R3_DIR/(mode+".json")
        run=gate["runs"][mode];data=read_json(path)
        require(Path(run["path"]).resolve()==path.resolve() and run["sha256"]==digest(path) and
                run["status"]==data["status"] and run["expected"]==total and run["passed"]==data["checks_passed"],
                "R3 mode report identity mismatch")
        pins[path]=run["sha256"]
        if mode=="legacy":
            validate_c3_mode(data,mode,c3_inventory(r6),tested,"PASS_C3_R3_INSTALLED_ISOLATED")
            pins.update(mode_artifact_pins(data,R3_DIR,mode,("first","restart")))
        else:
            require(data["status"]=="C3_R3_ISOLATED_REVIEW_REQUIRED" and data["checks_passed"]==6 and
                    data["checks_executed"]==6 and data["checks_failed"]==0 and
                    not data["startup_evidence"]["boot_events"] and not data["startup_evidence"]["check_progress"] and
                    not any(x["group"]=="INTEGRATED_BROWSER" for x in data["checks"]) and
                    "Unexpected Windows termination error" in data["browser_result"].get("harness_traceback","") and
                    "TimeoutExpired" in data["browser_result"].get("harness_traceback","") and
                    not data["process_evidence"]["termination_executed"],
                    "R3 failure was not the exact no-navigation/process-controller failure")
            pins.update(mode_artifact_pins(data,R3_DIR,mode,("first",)))
    print("[PASS] Exact R3 41/41 legacy evidence, both browser logs, source fingerprints and rollback verified",flush=True)
    return pins

class WindowsTestJob:
    """Own only the test process and descendants; create suspended, assign, resume."""
    def __init__(self,args,output):
        import ctypes as ct
        from ctypes import wintypes as wt
        import os,msvcrt
        require(os.name=="nt","Windows job controller requires Windows")
        self.ct=ct
        self.wt=wt
        self.pid=None
        self.job=None
        self.handle=None
        self.returncode=None
        self.closed=False
        k=ct.WinDLL("kernel32",use_last_error=True)
        self.k=k
        class BASIC_LIMIT(ct.Structure):
            _fields_=[("PerProcessUserTimeLimit",ct.c_longlong),("PerJobUserTimeLimit",ct.c_longlong),
                ("LimitFlags",wt.DWORD),("MinimumWorkingSetSize",ct.c_size_t),("MaximumWorkingSetSize",ct.c_size_t),
                ("ActiveProcessLimit",wt.DWORD),("Affinity",ct.c_size_t),("PriorityClass",wt.DWORD),("SchedulingClass",wt.DWORD)]
        class IO_COUNTERS(ct.Structure):
            _fields_=[(n,ct.c_ulonglong) for n in ("ReadOperationCount","WriteOperationCount","OtherOperationCount",
                "ReadTransferCount","WriteTransferCount","OtherTransferCount")]
        class EXTENDED_LIMIT(ct.Structure):
            _fields_=[("BasicLimitInformation",BASIC_LIMIT),("IoInfo",IO_COUNTERS),
                ("ProcessMemoryLimit",ct.c_size_t),("JobMemoryLimit",ct.c_size_t),
                ("PeakProcessMemoryUsed",ct.c_size_t),("PeakJobMemoryUsed",ct.c_size_t)]
        class ACCOUNTING(ct.Structure):
            _fields_=[(n,ct.c_longlong) for n in ("TotalUserTime","TotalKernelTime","ThisPeriodTotalUserTime","ThisPeriodTotalKernelTime")]+[
                (n,wt.DWORD) for n in ("TotalPageFaultCount","TotalProcesses","ActiveProcesses","TotalTerminatedProcesses")]
        class STARTUPINFO(ct.Structure):
            _fields_=[("cb",wt.DWORD),("lpReserved",wt.LPWSTR),("lpDesktop",wt.LPWSTR),("lpTitle",wt.LPWSTR),
                ("dwX",wt.DWORD),("dwY",wt.DWORD),("dwXSize",wt.DWORD),("dwYSize",wt.DWORD),
                ("dwXCountChars",wt.DWORD),("dwYCountChars",wt.DWORD),("dwFillAttribute",wt.DWORD),
                ("dwFlags",wt.DWORD),("wShowWindow",wt.WORD),("cbReserved2",wt.WORD),
                ("lpReserved2",ct.POINTER(ct.c_ubyte)),("hStdInput",wt.HANDLE),("hStdOutput",wt.HANDLE),("hStdError",wt.HANDLE)]
        class PROCESSINFO(ct.Structure):
            _fields_=[("hProcess",wt.HANDLE),("hThread",wt.HANDLE),("dwProcessId",wt.DWORD),("dwThreadId",wt.DWORD)]
        self.Accounting=ACCOUNTING
        def api(name,args,ret):
            fn=getattr(k,name)
            fn.argtypes=args
            fn.restype=ret
        api("CreateJobObjectW",[ct.c_void_p,wt.LPCWSTR],wt.HANDLE)
        api("SetInformationJobObject",[wt.HANDLE,ct.c_int,ct.c_void_p,wt.DWORD],wt.BOOL)
        api("QueryInformationJobObject",[wt.HANDLE,ct.c_int,ct.c_void_p,wt.DWORD,ct.POINTER(wt.DWORD)],wt.BOOL)
        api("CreateProcessW",[wt.LPCWSTR,wt.LPWSTR,ct.c_void_p,ct.c_void_p,wt.BOOL,wt.DWORD,
            ct.c_void_p,wt.LPCWSTR,ct.POINTER(STARTUPINFO),ct.POINTER(PROCESSINFO)],wt.BOOL)
        api("AssignProcessToJobObject",[wt.HANDLE,wt.HANDLE],wt.BOOL)
        api("IsProcessInJob",[wt.HANDLE,wt.HANDLE,ct.POINTER(wt.BOOL)],wt.BOOL)
        api("ResumeThread",[wt.HANDLE],wt.DWORD)
        api("TerminateProcess",[wt.HANDLE,wt.UINT],wt.BOOL)
        api("TerminateJobObject",[wt.HANDLE,wt.UINT],wt.BOOL)
        api("WaitForSingleObject",[wt.HANDLE,wt.DWORD],wt.DWORD)
        api("GetExitCodeProcess",[wt.HANDLE,ct.POINTER(wt.DWORD)],wt.BOOL)
        api("CloseHandle",[wt.HANDLE],wt.BOOL)
        self.job=k.CreateJobObjectW(None,None)
        self.ok(self.job,"CreateJobObjectW")
        pi=PROCESSINFO()
        assigned=False
        try:
            limits=EXTENDED_LIMIT()
            # KILL_ON_JOB_CLOSE, no BREAKAWAY permission. Last handle close is a safety net.
            limits.BasicLimitInformation.LimitFlags=0x2000
            self.ok(k.SetInformationJobObject(self.job,9,ct.byref(limits),ct.sizeof(limits)),"SetInformationJobObject")
            si=STARTUPINFO()
            si.cb=ct.sizeof(si)
            si.dwFlags=0x100 # STARTF_USESTDHANDLES
            with open(os.devnull,"rb") as inp:
                infd=os.dup(inp.fileno())
                outfd=None
                try:
                    outfd=os.dup(output.fileno())
                    os.set_inheritable(infd,True)
                    os.set_inheritable(outfd,True)
                    si.hStdInput=msvcrt.get_osfhandle(infd)
                    si.hStdOutput=si.hStdError=msvcrt.get_osfhandle(outfd)
                    args=[str(a) for a in args]
                    command=ct.create_unicode_buffer(subprocess.list2cmdline(args))
                    self.ok(k.CreateProcessW(args[0],command,None,None,True,0x08000004,None,None,ct.byref(si),ct.byref(pi)),"CreateProcessW suspended")
                    self.handle=pi.hProcess
                    self.pid=int(pi.dwProcessId)
                finally:
                    if outfd is not None:os.close(outfd)
                    os.close(infd)
            self.ok(k.AssignProcessToJobObject(self.job,self.handle),"AssignProcessToJobObject before execution")
            assigned=True
            member=wt.BOOL()
            self.ok(k.IsProcessInJob(self.handle,self.job,ct.byref(member)),"IsProcessInJob")
            require(member.value and self.active_count()==1,"Suspended process is not exclusively contained in the new test job")
            self.ok(k.ResumeThread(pi.hThread)!=0xFFFFFFFF,"ResumeThread")
        except BaseException:
            if self.handle and not assigned:
                # Only the new, never-resumed process handle; no PID-wide operations.
                k.TerminateProcess(self.handle,1)
                k.WaitForSingleObject(self.handle,10000)
            self.close()
            raise
        finally:
            if pi.hThread:k.CloseHandle(pi.hThread)
    def ok(self,value,operation):
        if not value:
            raise OSError(f"{operation}: {self.ct.WinError(self.ct.get_last_error())}")
    def active_count(self):
        require(not self.closed and self.job,"Job already closed")
        data=self.Accounting()
        self.ok(self.k.QueryInformationJobObject(self.job,1,self.ct.byref(data),self.ct.sizeof(data),None),"QueryInformationJobObject")
        return int(data.ActiveProcesses)
    def poll(self):
        if self.returncode is not None:return self.returncode
        require(not self.closed and self.handle,"Process handle unavailable")
        wait=self.k.WaitForSingleObject(self.handle,0)
        if wait==258:return None
        self.ok(wait==0,"WaitForSingleObject")
        code=self.wt.DWORD()
        self.ok(self.k.GetExitCodeProcess(self.handle,self.ct.byref(code)),"GetExitCodeProcess")
        self.returncode=int(code.value)
        return self.returncode
    def stop_verified(self,cleanup=False,timeout=45):
        import time
        require(not self.closed,"Job already closed")
        try:
            before_exit=self.poll()
            before_active=self.active_count()
            require(cleanup or (before_exit is None and before_active>0),"Crash target already exited before forced termination")
            if before_active:
                self.ok(self.k.TerminateJobObject(self.job,1),"TerminateJobObject")
            deadline=time.monotonic()+timeout
            while True:
                exit_code=self.poll()
                active=self.active_count()
                if exit_code is not None and active==0:break
                if time.monotonic()>=deadline:
                    raise TimeoutError(f"Contained job not drained: pid={self.pid}; active={active}")
                time.sleep(.05)
            return {"controller":"windows_job_object","target_pid":self.pid,
                "actual_process_exit_verified":True,"job_active_processes_before":before_active,
                "job_active_processes_after":active,"forced_while_root_running":before_exit is None,
                "exit_code":exit_code}
        finally:
            self.close()
    def close(self):
        if not self.closed:
            # Job handle is never inherited; closing it terminates only owned processes.
            if self.job:self.k.CloseHandle(self.job)
            if self.handle:self.k.CloseHandle(self.handle)
            self.job=None
            self.handle=None
            self.closed=True

def windows_job_selftest(folder):
    """Actual Windows root+child containment and forced exit, before source modification."""
    import time
    log=folder/"windows_job_selftest.log"
    marker="LC_JOB_SELFTEST_READY"
    script=("import subprocess,sys,time;"
            "subprocess.Popen([sys.executable,'-c','import time; time.sleep(120)']);"
            "print("+repr(marker)+",flush=True);time.sleep(120)")
    with log.open("xb") as out:
        proc=WindowsTestJob([sys.executable,"-B","-c",script],out)
        try:
            deadline=time.monotonic()+15
            while marker not in log.read_text(encoding="utf-8",errors="replace") or proc.active_count()<2:
                require(proc.poll() is None and time.monotonic()<deadline,"Job self-test child did not start")
                time.sleep(.05)
            evidence=proc.stop_verified(timeout=15)
            require(evidence["job_active_processes_before"]>=2 and evidence["job_active_processes_after"]==0 and
                    evidence["forced_while_root_running"],"Job self-test did not prove root and descendant termination")
        finally:
            if not proc.closed:proc.stop_verified(cleanup=True,timeout=15)
    evidence["log_sha256"]=digest(log)
    record=folder/"windows_job_selftest.json"
    write_json_new(record,evidence)
    print("[PASS] Actual Windows test job root and child isolated and terminated; zero active processes",flush=True)
    return record


def atomic_write(path,raw,mode=False):
    import os,tempfile,shutil
    fd,name=tempfile.mkstemp(prefix=".lc_c3r1_",dir=str(path.parent))
    temp=Path(name)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        if mode:
            shutil.copymode(path,temp)
        os.replace(temp,path)
    finally:
        if temp.exists():temp.unlink()

def write_journal(path,rec):
    atomic_write(path,(json.dumps(rec,indent=2,ensure_ascii=True)+"\n").encode("utf-8"))
    require(read_json(path)==rec,"Journal write verification failed")

def source_regression(original,replacement,folder):
    # Extract the actual strict resolver and both exact activation write blocks.
    import re
    old=original.decode("utf-8-sig")
    new=replacement.decode("utf-8-sig")
    resolver=re.search(r"function lcPhase12RecoveryContextV2\(w, storage\) \{.*?\n\}",old,re.S)
    require(resolver and resolver.group(0) in new,"Exact identity validator not preserved")
    restore_old=SOURCE_EDITS[1][0].decode().strip()
    restore_new=SOURCE_EDITS[1][1].decode().strip()
    require(restore_old in old and restore_new in new,"Exact restore write block unavailable")
    # Exercise the actual restore block and the actual Connect Domain alias writes.
    connect_old=SOURCE_EDITS[0][0].decode().split("        localStorage.setItem(\"lc_domain")[0]
    connect_new=SOURCE_EDITS[0][1].decode().split("        localStorage.setItem(\"lc_domain")[0]
    script='const assert=require("node:assert/strict");\n'+resolver.group(0)+r'''
function scenario(block,legacy,workspaceId,sessionId,connect=false){
 const map=new Map([["lc_workspace_id","ws_A"],["lc_active_session_id_ws_A","session_B"],["protected_checkpoint","retain"]]);
 if(legacy!==null)map.set("workspace_id",legacy);
 const localStorage={getItem:k=>map.get(k)??null,setItem:(k,v)=>map.set(k,String(v))};
 const w={LINKCRAFTOR_WORKSPACE_ID:workspaceId,LC_WORKSPACE_ID:workspaceId,CURRENT_WORKSPACE_ID:workspaceId,LC_ACTIVE_SESSION_ID:sessionId};
 Function("localStorage","workspaceId","sessionId",block)(localStorage,workspaceId,sessionId);
 if(connect)localStorage.setItem("lc_active_session_id_"+workspaceId,sessionId);
 return {ctx:lcPhase12RecoveryContextV2(w,localStorage),map,w,localStorage};
}
''' + "\nconst oldRestore="+json.dumps(restore_old)+";\nconst newRestore="+json.dumps(restore_new)+";\nconst oldConnect="+json.dumps(connect_old)+";\nconst newConnect="+json.dumps(connect_new)+";\n"+r'''
assert.equal(scenario(oldRestore,"ws_A","ws_C","session_C").ctx,null);
console.log("[PASS] Original cross-workspace legacy alias mismatch reproduced");
assert.deepEqual(scenario(newRestore,"ws_A","ws_C","session_C").ctx,{workspace_id:"ws_C",session_id:"session_C"});
console.log("[PASS] Corrected canonical restore synchronizes identity");
assert.deepEqual(scenario(newRestore,null,"ws_C","session_C").ctx,{workspace_id:"ws_C",session_id:"session_C"});
console.log("[PASS] Missing legacy key remains supported");
assert.deepEqual(scenario(newRestore,"ws_A","ws_A","session_B").ctx,{workspace_id:"ws_A",session_id:"session_B"});
console.log("[PASS] Same-workspace session transition preserved");
assert.equal(scenario(oldConnect,"ws_A","ws_C","session_C",true).ctx,null);
assert.deepEqual(scenario(newConnect,"ws_A","ws_C","session_C",true).ctx,{workspace_id:"ws_C",session_id:"session_C"});
console.log("[PASS] Verified Connect Domain identity boundary synchronized");
const f=scenario(newRestore,"ws_A","ws_C","session_C");
assert.equal(f.map.get("lc_active_session_id_ws_A"),"session_B");
assert.equal(f.map.get("protected_checkpoint"),"retain");
f.map.set("workspace_id","ws_foreign");
assert.equal(lcPhase12RecoveryContextV2(f.w,f.localStorage),null);
console.log("[PASS] Prior session cache retained and strict mismatch protection unchanged");
'''
    test=folder/"identity_source_regression.js"
    with test.open("x",encoding="utf-8",newline="\n") as f:f.write(script)
    subprocess.run(["node",str(test)],check=True,timeout=60)
    return test

def installation_pins(folder,pins):
    j=folder/"installation_journal.json"
    b=folder/"app.js.before_C3_R1"
    candidate=folder/"app.js.candidate"
    rec=read_json(j)
    require(rec["state"]=="INSTALLED_PENDING_RECERTIFICATION" and
            rec["installed_frontend_sha256"]==NEW_C3_HASH and rec["previous_frontend_sha256"]==CORRECTED_HASH and
            rec["failed_report_sha256"]==pins[C3_FAILED] and
            rec["prior_missing_browser_report_sha256"]==pins[R1_RUN] and
            rec["reused_legacy_sha256"]==pins[R3_LEGACY] and
            rec["job_selftest_sha256"]==digest(folder/"windows_job_selftest.json") and
            rec["certification_script_sha256"]==pins[Path(__file__).resolve()] and
            digest(b)==CORRECTED_HASH and digest(candidate)==NEW_C3_HASH and
            digest(folder/"identity_source_regression.js")==rec["source_regression_sha256"],
            "C3 correction installation journal/backup mismatch")
    return {j:digest(j),b:CORRECTED_HASH,candidate:NEW_C3_HASH,
            folder/"identity_source_regression.js":rec["source_regression_sha256"],
            folder/"windows_job_selftest.json":rec["job_selftest_sha256"]}

def parent():
    r6,r7,pins,protected=c3_preflight()
    pins.update(failed_c3_pins())
    pins.update(failed_r1_pins())
    pins.update(prior_r3_pins(r6,protected))
    verify_pins(pins)
    print("[PASS] Original C3-04 failure corroborates canonical cross-workspace binding defect",flush=True)
    # Do not change a live installation while a development server is serving it.
    quiet=subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",
        "$ErrorActionPreference='Stop'; $l=@(Get-NetTCPConnection -State Listen | Where-Object LocalPort -eq 8001); if($l.Count){$l | Select-Object LocalAddress,LocalPort,OwningProcess | Format-Table; exit 21}; exit 0"],
        capture_output=True,text=True,errors="replace",timeout=45)
    if quiet.returncode!=0:print(quiet.stdout,quiet.stderr,flush=True)
    require(quiet.returncode==0,"Port 8001 listener check did not pass. Stop the displayed local server; no installed source changed.")
    front=ROOT/FRONT_REL
    original=front.read_bytes()
    replacement=original
    for a,b in SOURCE_EDITS:
        require(replacement.count(a)==1,"Exact source anchor missing or duplicated")
        replacement=replacement.replace(a,b,1)
    require(hashlib.sha256(replacement).hexdigest()==NEW_C3_HASH,"Targeted source correction fingerprint mismatch")
    stamp=datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    folder=REPORTS/("PHASE12_11C3_R4_INSTALLATION_"+stamp)
    folder.mkdir()
    report=REPORTS/("PHASE12_11C3_R4_FINAL_QUALIFICATION_"+stamp+".json")
    backup=folder/"app.js.before_C3_R1"
    candidate=folder/"app.js.candidate"
    journal=folder/"installation_journal.json"
    for path,raw in ((backup,original),(candidate,replacement)):
        with path.open("xb") as f:
            import os
            f.write(raw);f.flush();os.fsync(f.fileno())
    require(digest(backup)==CORRECTED_HASH and digest(candidate)==NEW_C3_HASH,"Candidate or backup mismatch")
    job_test=windows_job_selftest(folder)
    source_test=source_regression(original,replacement,folder)
    # Node syntax check requires a recognised .js suffix.
    syntax_path=folder/"syntax_candidate.js"
    with syntax_path.open("xb") as f:f.write(replacement)
    subprocess.run(["node","--check",str(syntax_path)],check=True,timeout=60)
    require(digest(syntax_path)==NEW_C3_HASH,"Candidate syntax verification file changed")
    new_protected=dict(protected);new_protected[FRONT_REL]=NEW_C3_HASH
    rec={"phase":"12.11C3-R4","state":"PREPARED","status":"INSTALLATION_PENDING",
        "target":str(front),"backup":str(backup),"candidate":str(candidate),
        "previous_frontend_sha256":CORRECTED_HASH,"installed_frontend_sha256":CORRECTED_HASH,
        "failed_report":str(C3_FAILED),"failed_report_sha256":pins[C3_FAILED],
        "prior_missing_browser_report":str(R1_RUN),"prior_missing_browser_report_sha256":pins[R1_RUN],
        "certification_script_sha256":pins[Path(__file__).resolve()],
        "reused_legacy_report":str(R3_LEGACY),"reused_legacy_sha256":pins[R3_LEGACY],
        "job_selftest_sha256":digest(job_test),
        "source_regression_sha256":digest(source_test),"protected_files":protected,
        "c2b_final_report_sha256":pins[R9_FINAL],"c2b_final_recertification_passed":True,
        "c3_qualified":False,"c4_ready":False,"c5_ready":False,
        "previous_accepted_checks":1283,"accepted_certification_checks_added":0,"cumulative_successful_checks":1283,
        "application_files_modified":0,"customer_data_modified":False,"production_activation":False,"runs":{},"error":None}
    write_journal(journal,rec)
    attempted=False
    runs={"legacy":{"path":str(R3_LEGACY),"sha256":pins[R3_LEGACY],
                    "status":"PASS_C3_R3_INSTALLED_ISOLATED","passed":41,"expected":41,"reused_verified":True}}
    try:
        c3_preflight();verify_pins(pins)
        require(digest(front)==CORRECTED_HASH and digest(backup)==CORRECTED_HASH and digest(candidate)==NEW_C3_HASH,"Preinstall bytes changed")
        attempted=True
        atomic_write(front,replacement,True)
        require(digest(front)==NEW_C3_HASH,"Installed frontend digest mismatch")
        subprocess.run(["node","--check",str(front)],check=True,timeout=60)
        c3_preflight(NEW_C3_HASH);verify_pins(pins)
        rec.update(state="INSTALLED_PENDING_RECERTIFICATION",status="CORRECTION_INSTALLED_PENDING_TESTS",
            installed_frontend_sha256=NEW_C3_HASH,protected_files=new_protected,application_files_modified=1)
        write_journal(journal,rec)
        install_pins=installation_pins(folder,pins)
        print("[PASS] Exact two identity-write corrections installed; strict validator preserved",flush=True)
        modes={"no_legacy":expected_inventories(r6)["no_legacy"]}
        print("[PASS] Legacy 41/41 verified; running ONLY outstanding no-legacy 27-check regression",flush=True)
        for mode,inventory in modes.items():
            target=folder/(mode+".json")
            result=subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),"--isolated-pass",mode,str(target)],cwd=str(ROOT))
            require(target.is_file(),f"{mode}: browser report unavailable")
            data=read_json(target)
            runs[mode]={"path":str(target),"sha256":digest(target),"status":data["status"],
                        "passed":data["checks_passed"],"expected":len(inventory)}
            require(result.returncode==0,"No-legacy child qualification failed")
            validate_c3_mode(data,mode,inventory,new_protected,"PASS_C3_R4_NO_LEGACY_REGRESSION",job_required=True)
            pins.update(mode_artifact_pins(data,folder,mode,("first","restart")))
            c3_preflight(NEW_C3_HASH);verify_pins(pins);verify_pins(install_pins)
        for run in runs.values():require(digest(Path(run["path"]))==run["sha256"],"Qualification report changed")
        rec.update(state="COMMITTED_LOCAL",status="PASS_C3_R4_FINAL_QUALIFICATION",runs=runs,
            c3_qualified=True,c4_ready=True,accepted_certification_checks_added=10,cumulative_successful_checks=1293)
        write_journal(journal,rec)
        write_json_new(report,rec)
    except BaseException as exc:
        print("[FAIL]",str(exc),flush=True)
        rec.update(state="REVIEW_REQUIRED",status="C3_R4_REVIEW_REQUIRED",runs=runs,error=str(exc),
                   c3_qualified=False,c4_ready=False,accepted_certification_checks_added=0,cumulative_successful_checks=1283)
        try:
            require(digest(backup)==CORRECTED_HASH,"Rollback backup changed")
            if attempted and digest(front)==NEW_C3_HASH:atomic_write(front,backup.read_bytes(),True)
            require(digest(front)==CORRECTED_HASH,"Unexpected frontend hash; refusing to overwrite")
            c3_preflight();verify_pins(pins)
            rec.update(state="ROLLED_BACK",installed_frontend_sha256=CORRECTED_HASH,protected_files=protected,application_files_modified=0)
            print("[PASS] Exact previous R8 source restored; failure reports retained",flush=True)
        except BaseException as rollback:
            rec["error"]+="; rollback: "+str(rollback)
            print("[REVIEW] Rollback verification failed:",rollback,flush=True)
        write_journal(journal,rec)
        if not report.exists():write_json_new(report,rec)
        print("C3: REVIEW REQUIRED | C4: BLOCKED | C5: BLOCKED | Accepted checks: 1283",flush=True)
        print("REPORT:",report,flush=True)
        return 1
    print("C3 R4 PROTECTED CORRECTION AND QUALIFICATION: PASS")
    print("C3: 41/41 PASS | C2B no-legacy regression: 27/27 PASS")
    print("Accepted new C3 checks: 10 | Cumulative accepted checks: 1293")
    print("C4: READY (not executed) | C5: BLOCKED | PRODUCTION ACTIVATION: NO-GO")
    print("REPORT:",report)
    return 0


if len(sys.argv) == 1:
    raise SystemExit(parent())
require(len(sys.argv) == 4 and sys.argv[1] == "--isolated-pass" and
        sys.argv[2]=="no_legacy", "Invalid certification arguments")
MODE = sys.argv[2]
MODE_REPORT = Path(sys.argv[3]).resolve()
require(MODE_REPORT.parent.parent == REPORTS.resolve() and
        MODE_REPORT.parent.name.startswith("PHASE12_11C3_R4_INSTALLATION_") and
        MODE_REPORT.name == MODE + ".json" and MODE_REPORT.parent.is_dir() and
        not MODE_REPORT.exists(), "Invalid isolated report destination")
R6_RECORD, R7_RECORD, EVIDENCE_PINS, C3_PROTECTED = c3_preflight(NEW_C3_HASH)
EVIDENCE_PINS.update(failed_c3_pins())
EVIDENCE_PINS.update(failed_r1_pins())
EVIDENCE_PINS.update(prior_r3_pins(R6_RECORD,C3_PROTECTED))
EVIDENCE_PINS.update(installation_pins(MODE_REPORT.parent,EVIDENCE_PINS))
EXPECTED_BROWSER = 28 if MODE=="legacy" else 16
EXPECTED_TOTAL = 41 if MODE=="legacy" else 27

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote
from fastapi import FastAPI
from fastapi.testclient import TestClient

import datetime
import hashlib
import importlib
import json
import mimetypes
import re
import subprocess
import sys
import threading
import types
import uuid

root = Path.cwd()
reports = root / "certification_reports/phase12"
public = root / "frontend/public"

front = public / "assets/js/app.js"
back = root / "backend/server/routes/workspace_autosave.py"
index = public / "index.html"

print("=" * 72, flush=True)
print("12.11C3-R4 - INSTRUMENTED INSTALLED SOURCE QUALIFICATION: "+MODE.upper())
print("=" * 72)
print("PowerShell history dependency: NONE")
print("Production activation: NO-GO")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def stamp():
    return datetime.datetime.now(
        datetime.timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

print()







gate_path = reports / (
    "PHASE12_11B_FINAL_INTEGRATION_GATE_"
    "20261216_191132_446980.json"
)

gate = load(gate_path)

assert gate["phase12_11B_integration_gate_passed"] is True
assert gate["cumulative_successful_checks"] == 1216

protected = dict(R7_RECORD["protected_files"])
protected[FRONT_REL] = NEW_C3_HASH

def verify_protected():
    for relative, expected in protected.items():
        path = (root / relative).resolve()
        assert path.is_relative_to(root.resolve())
        assert sha(path.read_bytes()) == expected, relative

verify_protected()

front_raw = front.read_bytes()
back_raw = back.read_bytes()
index_raw = index.read_bytes()

front_candidate = front_raw
back_candidate = back_raw

front_candidate_path = front
back_candidate_path = back

original_front_path = BACKUP
original_front = BACKUP.read_bytes()
assert sha(original_front) == OLD_FRONT
assert sha(front_candidate) == NEW_C3_HASH

run_stamp = stamp()

docinfo_path = (
    root / "frontend/public/assets/js/sidebar/docinfo.js"
)

docinfo_baseline = docinfo_path.read_bytes()
navigation_inventory = []

print("[PASS] Exact installed frontend and backend selected")

print("3 - NATIVE BROWSER TEST PREPARATION")

store = importlib.import_module(
    "backend.server.stores.workspace_session_store"
)

files_routes = importlib.import_module(
    "backend.server.routes.files"
)

assert Path(files_routes.__file__).resolve() == (
    root/"backend/server/routes/files.py"
).resolve()

assert hasattr(files_routes, "DOCS_DIR")
assert hasattr(files_routes, "_ws_dir")
assert hasattr(files_routes, "_index_path")

native_preview_checks = []
preview_trace = []

suffix = uuid.uuid4().hex[:12]

A = {
    "workspace_id":"ws_integrity_a_"+suffix,
    "session_id":"session_1"
}

B = {
    "workspace_id":A["workspace_id"],
    "session_id":"session_2"
}

C = {
    "workspace_id":"ws_integrity_c_"+suffix,
    "session_id":"session_1"
}

D = {
    "workspace_id":"ws_integrity_invalid_"+suffix,
    "session_id":"session_1"
}

allowed = {
    (ctx["workspace_id"],ctx["session_id"])
    for ctx in [A,B,C,D]
}

SAVE = "/api/workspace/autosave"
RESTORE = "/api/workspace/saved-session"

def document(identity,text):

    return {
        "document_id":identity,
        "doc_id":identity,
        "docId":identity,
        "title":identity,
        "filename":identity+".html",
        "ext":".html",
        "html":"<div class='doc-root'><p>"+text+"</p></div>",
        "text":text,
        "metadata":{},
        "code":""
    }

def fixture(ctx,label):

    return {
        **ctx,
        "expected_revision":"new",
        "domain":"https://example.com",
        "title":"Integrity "+label,
        "active_document_id":"doc_1",
        "documents":[
            document("doc_1",label+" Article 1"),
            document("doc_2",label+" Article 2")
        ],
        "imported_urls":[],
        "draft_topics":[],
        "decisions":[],
        "engine_state":{
            "reason":"after_article_edit",
            "last_engine_run":None,
            "accepted_links":[],
            "rejected_links":[],
            "manual_links":[]
        }
    }

bootstrap = r"""
<script>
(()=>{
  const nativeFetch=window.fetch.bind(window);

  window.LINKCRAFTOR_API_BASE=location.origin;

  const T=window.__LC_INTEGRITY_GATE={
    requests:[],
    alerts:[],
    errors:[],
    previewGate:null,
    nativePreview:false,
    previewRequests:[]
  };

  // Harness-only telemetry; never grants lifecycle or write authority.
  T.boot=(stage,detail="")=>{
    try {
      void nativeFetch("/__gate",{
        method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({type:"boot",stage,detail:String(detail).slice(0,2000),
          readyState:document.readyState})
      }).catch(e=>console.warn("LC boot report failed",String(e)));
    }catch(e){console.warn("LC boot report failed",String(e));}
  };
  T.boot("bootstrap_enter",location.origin);
  document.addEventListener("DOMContentLoaded",()=>T.boot("dom_content_loaded"));
  window.addEventListener("load",()=>T.boot("window_load"));
  window.addEventListener("error",e=>{
    const target=e.target;
    T.boot("browser_error",e.error?.stack || e.message || target?.src || target?.href || "resource load error");
  },true);
  window.addEventListener("unhandledrejection",e=>T.boot("browser_rejection",e.reason?.stack || e.reason));
  window.alert=value=>T.alerts.push(String(value));
  window.confirm=()=>true;

  window.addEventListener("error",e=>{
    if(e.error){
      T.errors.push(String(e.error.stack||e.error));
    }
  });

  window.addEventListener("unhandledrejection",e=>{
    T.errors.push(String(e.reason?.stack||e.reason));
  });

  const respond=(data,status=200)=>new Response(
    JSON.stringify(data),
    {
      status,
      headers:{"Content-Type":"application/json"}
    }
  );

  T.read=async ctx=>{

    const response=await nativeFetch(
      "/api/workspace/saved-session?"+
      new URLSearchParams(ctx)
    );

    if(!response.ok){
      throw Error("Native read HTTP "+response.status);
    }

    return response.json();
  };

  // Test-only independent native writer; never used by application autosave.
  T.externalAdvance=async(ctx,expectedRevision)=>{
    const response=await nativeFetch("/__c3_native",{
      method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({...ctx,expected_revision:expectedRevision})
    });
    return {status:response.status,body:await response.json()};
  };

  T.report=async body=>{

    const response=await nativeFetch("/__gate",{
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify(body)
    });

    if(!response.ok){
      throw Error("Gate reporting failed");
    }
  };

  window.fetch=async(input,options={})=>{

    const url=new URL(
      typeof input==="string"?input:input.url,
      location.origin
    );

    const path=url.pathname;

    if(path==="/api/workspace/autosave"){

      const record={
        payload:JSON.parse(options.body),
        status:null
      };

      T.requests.push(record);

      const forwarded={...options,headers:new Headers(options.headers||{})};
      forwarded.headers.set("X-LC-C2B-Test-Phase",
        window.__LC_C2B_CRASH_EVIDENCE ? "restart" : "first");
      const response=await nativeFetch(path,forwarded);
      record.status=response.status;

      return response;
    }

    if(path==="/api/workspace/saved-session"){

      return nativeFetch(path+url.search,options);
    }

    if(path==="/api/files/preview"){
      T.previewRequests.push(path+url.search);


      if(T.nativePreview){

        return nativeFetch(
          path+url.search,options
        );
      }

      const id=url.searchParams.get("doc_id");

      const current=window.LC_getDocsSnapshot?.()
        ?.find(d=>(d.doc_id||d.docId||d.document_id)===id);

      if(!current){
        return respond({ok:false},404);
      }

      const doc=JSON.parse(JSON.stringify(current));

      const held=T.previewGate;

      if(held && !held.entered){

        held.entered=true;

        await held.promise;

        held.delivered=true;
      }

      return respond({
        ...doc,
        doc:{...doc},
        ok:true
      });
    }

    if(path.startsWith("/api/")){

      const workspace_id=
        url.searchParams.get("workspace_id")||
        window.LC_WORKSPACE_ID||"";

      return respond({
        ok:true,
        workspace_id,
        status:"connected",
        connected:true,
        count:0,
        total:0,
        items:[],
        rows:[],
        urls:[],
        files:[],
        documents:[],
        imported_urls:[],
        draft_topics:[],
        decisions:[],
        state:{
          workspace_id,
          last_reload_at:null
        },
        result:{
          ok:true,
          workspace_id,
          processed:0,
          failed:0,
          remaining:0
        }
      });
    }

    if(url.origin!==location.origin){
      return respond({ok:false},403);
    }

    return nativeFetch(input,options);
  };
})();
</script>
"""

contexts = "\n".join(
    "const "+name+"="+json.dumps(ctx)+";"
    for name,ctx in [
        ("A",A),("B",B),("C",C),("D",D)
    ]
)

suite = r"""

;(async()=>{

const T=window.__LC_INTEGRITY_GATE;
T?.boot?.("suite_enter");

""" + contexts + r"""

const checks=[];
const diagnostics={};
const delay=ms=>new Promise(r=>setTimeout(r,ms));

const ctx=()=>lcPhase12ReadLifecycleV2();
const bridge=()=>lcPhase12GetLiveBridgeV2();
const state=()=>bridge()?.inspect();

const same=(a,b)=>
  !!a&&!!b&&
  a.workspace_id===b.workspace_id&&
  a.session_id===b.session_id;

function require(condition,message){

  if(!condition) throw Error(message);
}

async function until(predicate,timeout=15000){

  const started=Date.now();

  while(Date.now()-started<timeout){

    if(predicate()) return;

    await delay(50);
  }

  throw Error("Condition timeout");
}

async function check(name,fn,fatal=true){

  try{

    await fn();

    checks.push({name,status:"PASS"});

    await T.report({
      type:"check",name,status:"PASS"
    });

  }catch(error){

    const detail={
      name,
      status:"FAIL",
      error:String(error.stack||error)
    };

    checks.push(detail);

    await T.report({
      type:"check",...detail
    });

    if(fatal) throw error;
  }
}

function id(d){
  return d.document_id||d.doc_id||d.docId;
}

async function restore(target){

  await window.LC_openWorkspaceFileInEditor(
    target.workspace_id,target.session_id
  );

  require(same(ctx(),target),"Wrong lifecycle identity: "+JSON.stringify({
    target,context:ctx(),recorded:window.LC_PHASE12_LIFECYCLE_CONTEXT,
    globals:[window.LINKCRAFTOR_WORKSPACE_ID,window.CURRENT_WORKSPACE_ID,window.LC_WORKSPACE_ID],
    stored:localStorage.getItem("lc_workspace_id"),legacy:localStorage.getItem("workspace_id"),
    session:window.LC_ACTIVE_SESSION_ID,lastAlert:T.alerts[T.alerts.length-1],scheduler:state()
  }));

  require(
    state()?.confirmed===true &&
    !state()?.pending &&
    !state()?.conflict,
    "Restoration did not confirm revision"
  );

  require(
    !lcPhase12RuntimeV2().operation,
    "Transition remains active"
  );
}

function capture(){

  return lcPhase12CaptureSessionV2(
    "restore_baseline",ctx()
  );
}

function edit(text){

  viewerEl.innerHTML=
    "<div class='doc-root'><p>"+
    text+"</p></div>";

  viewerEl.dispatchEvent(
    new Event("input",{bubbles:true})
  );
}

async function flush(){

  const result=await bridge().flush();

  require(
    result.ok===true,
    "Save failed: "+JSON.stringify(result)
  );

  require(!state().pending,"Save remains pending");
}

function select(identity){

  allDocs.value=identity;

  allDocs.dispatchEvent(
    new Event("change",{bubbles:true})
  );
}

function rejectWorkingMutation(mutator){

  const original=window.LC_getDocsSnapshot;

  const snapshot=JSON.parse(
    JSON.stringify(original())
  );

  const before=T.requests.length;

  mutator(snapshot);

  try{

    window.LC_getDocsSnapshot=()=>snapshot;

    const result=bridge().note("after_article_edit");

    require(
      result.ok===false,
      "Invalid working identity accepted"
    );

    require(
      !state().pending,
      "Invalid working snapshot queued"
    );

    require(
      T.requests.length===before,
      "Invalid working snapshot transmitted"
    );

  }finally{

    window.LC_getDocsSnapshot=original;

    require(
      bridge().note("after_article_edit").ok,
      "Valid working snapshot not recovered"
    );
  }
}



async function choose(identity,index){

  select(identity);

  await until(()=>
    currentIndex===index &&
    window.LC_ACTIVE_DOC_ID===identity,
    5000
  );

  await flush();
}

async function position(target,index){

  T.nativePreview=false;

  await restore(target);

  if(currentIndex!==index){

    await choose(
      "doc_"+String(index+1),index
    );
  }
}

function articleState(){

  return JSON.stringify({
    active:window.LC_ACTIVE_DOC_ID,
    index:currentIndex,

    documents:docs.map(d=>({
      id:id(d),
      html:d.html,
      text:d.text
    }))
  });
}

try{

  

  

  

  

  

  

  

  const FIRST="LC_R4_FIRST_CHECKPOINT";
  const SECOND="LC_R4_NEWER_PENDING";
  const DIRTY="LC_R5A_CRASH_CHECKPOINT";

  const evidence=
    window.__LC_C2B_CRASH_EVIDENCE || null;

  const store=lcPhase12DurableStoreV1();

  async function waitRecords(context,predicate){

    const started=Date.now();

    while(Date.now()-started<4500){

      const records=await store.list(context);

      if(predicate(records)){

        return records;

      }

      await delay(30);

    }

    throw new Error(
      "Expected durable checkpoint state not reached"
    );

  }

  function marker(record){

    return record?.payload?.documents?.[0]?.text;

  }

  await until(
    ()=>document.readyState==="complete" &&
        !!viewerEl,
    10000
  );

  T.boot("editor_ready");
  if(!evidence){

    let baseline=null;
    let baselineB=null;
    let baselineC=null;

    let firstRecord=null;
    let newerRecord=null;
    let pendingRecord=null;

    await check(
      "Q01 Actual Editor mutation automatically commits checkpoint",
      async()=>{

        baselineB=await T.read(B);
        baselineC=await T.read(C);

        await position(A,0);

        const initial=await T.read(A);

        const before=T.requests.length;

        edit(FIRST);

        const records=await waitRecords(
          A,
          values=>values.length===1 &&
            marker(values[0])===FIRST
        );

        firstRecord=records[0];

        require(
          state()?.pending===true &&
          state()?.saving===false &&
          firstRecord.base_revision===initial.revision &&
          firstRecord.payload.workspace_id===A.workspace_id &&
          firstRecord.payload.session_id===A.session_id &&
          T.requests.length===before,
          "Automatic local checkpoint evidence incomplete"
        );

      },
      false
    );

    await check(
      "Q02 Earlier native acknowledgement preserves newer checkpoint",
      async()=>{

        require(firstRecord,"First checkpoint unavailable");

        const originalFetch=window.fetch;

        let held=false;
        let release=null;
        let flight=null;

        window.fetch=async function(url,init){

          const response=await originalFetch.call(
            window,url,init
          );

          const path=new URL(
            typeof url==="string" ? url : url.url,
            location.href
          ).pathname;

          if(
            path==="/api/workspace/autosave" &&
            String(init?.method).toUpperCase()==="POST"
          ){

            const body=JSON.parse(init.body);

            if(body.documents?.[0]?.text===FIRST){

              await new Promise(resolve=>{

                release=resolve;
                held=true;

              });

            }

          }

          return response;

        };

        try{

          flight=bridge().flush();

          await until(()=>held,10000);

          edit(SECOND);

          const pending=await waitRecords(
            A,
            values=>values.length===1 &&
              marker(values[0])===SECOND
          );

          require(
            pending[0].base_revision===
              firstRecord.base_revision &&
            pending[0].sequence>firstRecord.sequence,
            "Newer pending checkpoint not preserved"
          );

          release();

          const result=await flight;

          require(
            result?.ok===true,
            "First native acknowledgement failed"
          );

          const saved=await T.read(A);

          require(
            saved.documents.documents[0].text===FIRST,
            "Expected earlier native snapshot unavailable"
          );

          const rebased=await waitRecords(
            A,
            values=>values.length===1 &&
              marker(values[0])===SECOND &&
              values[0].base_revision===saved.revision
          );

          newerRecord=rebased[0];

          require(
            newerRecord.sequence>pending[0].sequence &&
            newerRecord.writer_id===firstRecord.writer_id &&
            state()?.pending===true &&
            docs[0]?.text===SECOND,
            "Earlier acknowledgement discarded newer work"
          );

        }finally{

          if(release) release();

          window.fetch=originalFetch;

          if(flight){

            await flight.catch(()=>{});

          }

        }

      },
      false
    );

    await check(
      "Q03 Exact confirmed generation retires after native save",
      async()=>{

        require(
          newerRecord,
          "Rebased checkpoint unavailable"
        );

        await flush();

        baseline=await T.read(A);

        require(
          baseline.documents.documents[0].text===SECOND &&
          state()?.confirmed===true &&
          state()?.pending===false &&
          state()?.revision===baseline.revision,
          "Second native acknowledgement unavailable"
        );

        await waitRecords(
          A,
          values=>values.length===0
        );

        require(
          await store.read(
            A,newerRecord.writer_id
          )===null,
          "Confirmed generation did not retire"
        );

      },
      false
    );

    await check(
      "Q04 New unacknowledged generation commits before forced termination",
      async()=>{

        require(
          baseline,
          "Confirmed crash baseline unavailable"
        );

        const before=T.requests.length;

        docs[0].metadata={
          ...(docs[0].metadata || {}),
          lc_recovery_fixture:{
            generation:3,
            nested:{preserve:true}
          }
        };

        window.LC_LINK_DECISIONS=[
          {
            fixture:"LC_R5A_DECISION",
            action:"retain"
          }
        ];

        edit(DIRTY);

        const records=await waitRecords(
          A,
          values=>values.length===1 &&
            marker(values[0])===DIRTY
        );

        pendingRecord=records[0];

        const actual=lcPhase12CaptureSessionV2(
          "after_article_edit",A
        );

        require(
          lcPhase12DurableEqualV1(
            pendingRecord.payload,actual
          ) &&
          pendingRecord.base_revision===
            baseline.revision &&
          pendingRecord.sequence>
            newerRecord.sequence &&
          pendingRecord.writer_id===
            newerRecord.writer_id &&
          state()?.pending===true &&
          state()?.saving===false &&
          T.requests.length===before,
          "Final automatic durable checkpoint incomplete"
        );

      },
      false
    );

    require(
      checks.length===4 &&
      checks.every(item=>item.status==="PASS"),
      "Integrated first-process qualification failed"
    );

    await T.report({

      type:"complete",
      status:"CRASH_READY",

      checks,

      crashEvidence:{

        baseline,
        baselineB,
        baselineC,

        pendingRecord,

        pendingCache:pendingRecord.raw,
        cacheKey:pendingRecord.cache_key,

        checks:JSON.parse(
          JSON.stringify(checks)
        )

      },

      requests:T.requests,
      previewRequests:T.previewRequests,
      errors:T.errors

    });

    return;

  }

  require(
    evidence.checks?.length===4 &&
    evidence.checks.every(
      item=>item.status==="PASS"
    ),
    "First-process evidence missing"
  );

  checks.push(...evidence.checks);


  await check(
    "Q05 Automatically created checkpoint survives abrupt process exit",
    async()=>{

      const recovered=await store.read(
        A,evidence.pendingRecord.writer_id
      );

      require(
        lcPhase12DurableEqualV1(
          recovered,
          evidence.pendingRecord
        ),
        "Integrated checkpoint lost after termination"
      );

      diagnostics.completeCheckpointRecovered=true;

    },
    false
  );

  await check(
    "Q06 Actual startup discovers durable work without identity promotion",
    async()=>{

      await until(()=>{

        const element=document.getElementById(
          "lcDurableRecoveryNotice"
        );

        return element &&
          element.dataset.pendingCount==="1" &&
          !element.hidden;

      },10000);

      require(
        await store.countPending()===1 &&
        state()?.confirmed!==true &&
        T.requests.length===0,
        "Startup discovery granted unsafe save ownership"
      );

      diagnostics.startupDiscoveryVerified=true;

    },
    false
  );

  await check(
    "Q07 Native confirmed baseline remains untouched",
    async()=>{

      require(
        same(
          await T.read(A),
          evidence.baseline
        ) &&
        T.requests.length===0,
        "Durable discovery changed native data"
      );

    },
    false
  );

  await check(
    "Q08 Independent workspace and session isolation preserved",
    async()=>{

      require(
        (await store.list(B)).length===0 &&
        (await store.list(C)).length===0 &&
        same(
          await T.read(B),
          evidence.baselineB
        ) &&
        same(
          await T.read(C),
          evidence.baselineC
        ),
        "Foreign recovery scope affected"
      );

    },
    false
  );

  await check(
    "Q09 Restart retains protected error-free discovery state",
    async()=>{

      require(
        await store.countPending()===1 &&
        T.requests.length===0 &&
        T.previewRequests.length===0 &&
        T.errors.length===0 &&
        !lcPhase12RuntimeV2().operation,
        "Restart safety evidence incomplete"
      );

    },
    false
  );






  await check(

    "Q16 Changed legacy recovery cache cannot authorize replacement",

    async()=>{

      const fixture=window.__LC_R6_LEGACY_FIXTURE;

      require(
        fixture?.applied===true,
        "Controlled legacy fixture was not applied"
      );

      const startup=lcPhase12StartupRecoveryV1();

      require(
        startup &&
        startup.raw===fixture.raw &&
        !startup.loading &&
        !startup.dirty,
        "Expected divergent startup recovery unavailable"
      );

      const originalWorking=
        lcPhase12RecoveryDocumentViewV1(
          docs,currentIndex
        );

      const originalRaw=localStorage.getItem(
        fixture.key
      );

      require(
        originalRaw===fixture.raw,
        "Legacy recovery cache differs from fixture"
      );

      const changed=JSON.parse(originalRaw);

      changed.docs[0].text=
        "LC_R6_UNVERIFIED_LEGACY_CHANGE";

      changed.docs[0].html=
        '<div class="doc-root">'+
        '<p>LC_R6_UNVERIFIED_LEGACY_CHANGE</p>'+
        '</div>';

      const alertCount=T.alerts.length;

      try{

        localStorage.setItem(
          fixture.key,
          JSON.stringify(changed)
        );

        await window.LC_openWorkspaceFileInEditor(
          A.workspace_id,
          A.session_id
        );

        require(

          T.alerts.length>alertCount &&

          T.alerts.slice(alertCount).some(
            message=>String(message).includes(
              "Local recovery differs"
            )
          ) &&

          state()?.confirmed===false &&

          lcPhase12StartupRecoveryV1()===startup &&

          lcPhase12DurableEqualV1(

            lcPhase12RecoveryDocumentViewV1(
              docs,currentIndex
            ),

            originalWorking

          ) &&

          T.requests.length===0 &&

          same(
            await T.read(A),
            evidence.baseline
          ),

          "Changed local cache acquired replacement authority"

        );

        require(

          lcPhase12DurableEqualV1(

            await store.read(
              A,
              evidence.pendingRecord.writer_id
            ),

            evidence.pendingRecord

          ),

          "Rejection changed protected checkpoint"

        );

        diagnostics.changedLegacyCacheRejected=true;

      }finally{

        localStorage.setItem(
          fixture.key,
          originalRaw
        );

      }

    },

    false

  );


  let recoveredNative=null;

  await check(
    "Q10 Canonical session opening offers only scoped recovery",
    async()=>{

      diagnostics.restoreBefore={

        context:ctx(),

        state:state(),

        recovery:lcPhase12StartupRecoveryV1(),

        documentCount:docs.length,

        currentIndex

      };

      try{

        await restore(A);

      }finally{

        diagnostics.restoreAfter={

          context:ctx(),

          state:state(),

          recovery:lcPhase12StartupRecoveryV1(),

          documentCount:docs.length,

          currentIndex,

          alerts:[...(T.alerts || [])],

          errors:[...(T.errors || [])],

          handoff:
            window.LC_PHASE12_DURABLE_HANDOFF_DIAGNOSTICS_V1
            || null,

          reviewProof:
            !!lcPhase12RuntimeV2().api?.reviewBaseline()

        };

      }

      recoveredNative=await T.read(A);

      require(
        same(
          recoveredNative,
          evidence.baseline
        ),
        "Opened native baseline differs"
      );

      require(
        state()?.confirmed===true &&
        state()?.pending===false &&
        state()?.revision===
          recoveredNative.revision,
        "Verified native session ownership unavailable"
      );

      await until(()=>{

        const panel=document.getElementById(
          "lcDurableRecoveryReviewPanel"
        );

        return panel &&
          !panel.hidden &&
          panel.querySelectorAll(
            "[data-recovery-writer]"
          ).length===1;

      },10000);

      const button=document.querySelector(
        "[data-recovery-writer]"
      );

      require(
        button.dataset.recoveryWriter===
          evidence.pendingRecord.writer_id &&
        T.requests.length===0,
        "Recovery offer scope incorrect"
      );

    },
    false
  );

  await check(
    "Q11 Foreign lifecycle recovery selection is rejected",
    async()=>{

      const result=
        await lcPhase12DurableReviewOpenV1(

          B,

          evidence.pendingRecord.writer_id,

          evidence.pendingRecord

        );

      require(
        result.ok===false &&
        !lcPhase12DurableReviewStateV1() &&
        state()?.confirmed===true &&
        same(
          await T.read(A),
          evidence.baseline
        ) &&
        T.requests.length===0,
        "Foreign checkpoint acquired review authority"
      );

    },
    false
  );

  await check(
    "Q12 Actual recovery selection reconstructs complete Editor",
    async()=>{

      const button=document.querySelector(
        "[data-recovery-writer]"
      );

      require(button,"Recovery review button missing");

      const originalOpen=
        lcPhase12DurableReviewOpenV1;

      const originalApply=
        lcPhase12DurableReviewApplyV1;

      let handlerOutcome=null;

      diagnostics.recoveryApplyErrors=[];

      lcPhase12DurableReviewApplyV1=function(...args){

        try{

          return originalApply.apply(this,args);

        }catch(error){

          diagnostics.recoveryApplyErrors.push({

            message:String(error?.message || error),

            stack:String(error?.stack || error),

            currentIndex,

            documentCount:docs.length,

            reviewActive:!!lcPhase12DurableReviewStateV1(),

            startupRecoveryActive:
              !!lcPhase12StartupRecoveryV1()

          });

          throw error;

        }

      };

      lcPhase12DurableReviewOpenV1=async function(...args){

        try{

          const result=await originalOpen.apply(
            this,args
          );

          handlerOutcome={

            completed:true,

            result

          };

          diagnostics.recoveryOpenOutcome=handlerOutcome;

          return result;

        }catch(error){

          handlerOutcome={

            completed:true,

            error:String(error?.message || error),

            stack:String(error?.stack || error)

          };

          diagnostics.recoveryOpenOutcome=handlerOutcome;

          throw error;

        }

      };

      try{

        button.click();

        await until(
          ()=>handlerOutcome?.completed===true,
          10000
        );

        require(

          handlerOutcome.result?.ok===true,

          "Actual recovery handler failed: "+
          JSON.stringify(handlerOutcome)

        );

        require(

          lcPhase12DurableReviewStateV1()?.ready===true,

          "Recovery handler completed without ready state"

        );

      }finally{

        lcPhase12DurableReviewApplyV1=originalApply;

        lcPhase12DurableReviewOpenV1=originalOpen;

        diagnostics.recoverySelectionState={

          handlerOutcome,

          ready:
            lcPhase12DurableReviewStateV1()?.ready===true,

          runtimeOperation:
            !!lcPhase12RuntimeV2().operation,

          state:state(),

          panelMessage:
            document.getElementById(
              "lcDurableRecoveryReviewPanel"
            )?.textContent || ""

        };

      }

      const expected=evidence.pendingRecord.payload;

      const actual=lcPhase12CaptureSessionV2(
        "after_article_edit",A
      );

      require(
        lcPhase12DurableEqualV1(
          actual,expected
        ) &&
        docs[0]?.text===DIRTY &&
        viewerEl.textContent.includes(DIRTY) &&
        currentIndex===0 &&
        window.LC_ACTIVE_DOC_ID===
          expected.active_document_id,
        "Complete recovered working model mismatch"
      );

      require(
        lcPhase12StartupRecoveryV1()?.durableReview===true &&
        state()?.confirmed===false &&
        state()?.recoveryReview===true &&
        T.requests.length===0,
        "Reconstructed Editor acquired unsafe persistence"
      );

      diagnostics.editorReconstructionVerified=true;

    },
    false
  );

  await check(
    "Q13 Recovery review blocks persistence and replacement",
    async()=>{

      require(
        lcPhase12DurableReviewStateV1()?.ready,
        "Recovery review unavailable"
      );

      const before=T.requests.length;

      const result=await bridge().flush();

      require(
        result.ok===false &&
        result.reason==="durable_recovery_review_active",
        "Recovery review allowed native persistence"
      );

      const switchResult=
        await window.LC_openWorkspaceFileInEditor(
          B.workspace_id,
          B.session_id
        );

      require(
        switchResult?.ok===false &&
        lcPhase12BeginTransitionV2("logout")===null &&
        lcPhase12BeginTransitionV2("upload")===null &&
        docs[0]?.text===DIRTY &&
        T.requests.length===before,
        "Recovery review allowed unsafe replacement"
      );

      require(
        same(
          await T.read(A),
          evidence.baseline
        ) &&
        lcPhase12DurableEqualV1(
          await store.read(
            A,evidence.pendingRecord.writer_id
          ),
          evidence.pendingRecord
        ),
        "Protected recovery or native baseline changed"
      );

    },
    false
  );

  await check(
    "Q14 Actual return action restores native working model",
    async()=>{

      const button=document.getElementById(
        "lcDurableRecoveryReturn"
      );

      require(button,"Protected return button missing");

      const originalReturn=
        lcPhase12DurableReviewReturnV1;

      const originalApply=
        lcPhase12DurableReviewApplyV1;

      let handlerOutcome=null;

      diagnostics.nativeReturnApplyErrors=[];

      lcPhase12DurableReviewApplyV1=function(...args){

        try{

          return originalApply.apply(this,args);

        }catch(error){

          diagnostics.nativeReturnApplyErrors.push({

            message:String(error?.message || error),

            stack:String(error?.stack || error)

          });

          throw error;

        }

      };

      lcPhase12DurableReviewReturnV1=async function(...args){

        try{

          const result=await originalReturn.apply(
            this,args
          );

          handlerOutcome={completed:true,result};

          diagnostics.nativeReturnOutcome=handlerOutcome;

          return result;

        }catch(error){

          handlerOutcome={

            completed:true,

            error:String(error?.message || error),

            stack:String(error?.stack || error)

          };

          diagnostics.nativeReturnOutcome=handlerOutcome;

          throw error;

        }

      };

      try{

        button.click();

        await until(
          ()=>handlerOutcome?.completed===true,
          10000
        );

        require(

          handlerOutcome.result?.ok===true,

          "Actual return handler failed: "+
          JSON.stringify(handlerOutcome)

        );

        await until(

          ()=>!lcPhase12DurableReviewStateV1() &&
            !lcPhase12StartupRecoveryV1() &&
            !lcPhase12RuntimeV2().operation,

          10000

        );

      }finally{

        lcPhase12DurableReviewApplyV1=originalApply;

        lcPhase12DurableReviewReturnV1=originalReturn;

      }

      require(
        docs[0]?.text===SECOND &&
        viewerEl.textContent.includes(SECOND) &&
        state()?.confirmed===true &&
        state()?.pending===false &&
        state()?.revision===evidence.baseline.revision &&
        document.body.inert===false &&
        T.requests.length===0,
        "Confirmed native working model not restored"
      );

      diagnostics.nativeReturnVerified=true;

    },
    false
  );

  await check(
    "Q15 Recovery checkpoint remains available after native return",
    async()=>{

      require(

        diagnostics.editorReconstructionVerified===true &&

        diagnostics.nativeReturnVerified===true &&

        !lcPhase12DurableReviewStateV1() &&

        !lcPhase12StartupRecoveryV1(),

        "Successful recovery review and native return required"

      );

      const retained=await store.read(
        A,
        evidence.pendingRecord.writer_id
      );

      require(
        lcPhase12DurableEqualV1(
          retained,evidence.pendingRecord
        ) &&
        await store.countPending()===1,
        "Recovery checkpoint was discarded by review"
      );

      require(
        same(
          await T.read(A),
          evidence.baseline
        ) &&
        same(
          await T.read(B),
          evidence.baselineB
        ) &&
        same(
          await T.read(C),
          evidence.baselineC
        ) &&
        T.requests.length===0 &&
        T.previewRequests.length===0 &&
        T.errors.length===0,
        "Recovery reconstruction affected native storage"
      );

      diagnostics.checkpointRetainedAfterReview=true;

    },
    false
  );




  await check(

    "Q17 Verified divergent legacy cache completes protected handoff",

    async()=>{

      const handoff=diagnostics.restoreAfter?.handoff;

      require(

        diagnostics.changedLegacyCacheRejected===true &&

        handoff?.status==="preserved" &&

        handoff.reason==="verified_durable_handoff" &&

        handoff.matchingWriters>=1 &&

        handoff.nativeRevision===
          evidence.baseline.revision &&

        diagnostics.editorReconstructionVerified===true &&

        diagnostics.nativeReturnVerified===true &&

        diagnostics.checkpointRetainedAfterReview===true,

        "Actual protected legacy handoff not demonstrated"

      );

      require(

        lcPhase12DurableEqualV1(

          await store.read(
            A,
            evidence.pendingRecord.writer_id
          ),

          evidence.pendingRecord

        ),

        "Legacy handoff changed original durable checkpoint"

      );

      diagnostics.divergentLegacyHandoffVerified=true;

    },

    false

  );

  // ---------------------------------------------------------
  // Helpers for isolated additional recovery fixtures
  // ---------------------------------------------------------

  function r6Record(writer,label,empty=false){

    const record=lcPhase12DurableCopyV1(
      evidence.pendingRecord
    );

    record.writer_id=writer;

    record.sequence=1;

    if(empty){

      record.payload.documents=[];

      record.payload.active_document_id="";

    }else{

      record.payload.documents[0].text=label;

      record.payload.documents[0].html=
        '<div class="doc-root"><p>'+
        label+
        '</p></div>';

    }

    record.raw=JSON.stringify({

      version:2,

      workspace_id:A.workspace_id,

      session_id:A.session_id,

      docs:record.payload.documents,

      currentIndex:empty ? -1 : 0

    });

    return record;

  }

  function r6Button(writer){

    return Array.from(

      document.querySelectorAll(
        "[data-recovery-writer]"
      )

    ).find(
      button=>button.dataset.recoveryWriter===writer
    );

  }

  async function r6Return(){

    const button=document.getElementById(
      "lcDurableRecoveryReturn"
    );

    require(button,"Recovery return action unavailable");

    button.click();

    await until(

      ()=>!lcPhase12DurableReviewStateV1() &&
        !lcPhase12StartupRecoveryV1() &&
        !lcPhase12RuntimeV2().operation,

      10000

    );

    require(

      state()?.confirmed===true &&

      state()?.pending===false &&

      state()?.revision===evidence.baseline.revision &&

      docs[0]?.text===SECOND &&

      viewerEl.textContent.includes(SECOND),

      "Native working state not recovered after review"

    );

  }

  let competingRecord=null;

  await check(

    "Q18 Multiple writers remain isolated and stale selections are rejected",

    async()=>{

      require(
        diagnostics.nativeReturnVerified===true,
        "Successful native return prerequisite missing"
      );

      const writer=crypto.randomUUID();

      const first=r6Record(
        writer,
        "LC_R6_COMPETING_WRITER_FIRST"
      );

      // Deliberately different server revision.
      // This must remain a read-only recovery review.

      first.base_revision="r1-"+"a".repeat(64);

      if(first.base_revision===evidence.baseline.revision){

        first.base_revision="r1-"+"b".repeat(64);

      }

      const saved=await store.put(first);

      require(
        saved.completed===true &&
        saved.durability==="strict",
        "Competing writer checkpoint not committed"
      );

      require(

        await lcPhase12DurableReviewOfferV1(A)===true,

        "Multiple recovery offer unavailable"

      );

      const staleButton=r6Button(writer);

      require(

        staleButton &&

        r6Button(
          evidence.pendingRecord.writer_id
        ) &&

        (await store.list(A)).length===2,

        "Independent writer choices unavailable"

      );

      const updated=r6Record(
        writer,
        "LC_R6_COMPETING_WRITER_NEWER"
      );

      updated.sequence=2;

      updated.base_revision=first.base_revision;

      await store.put(updated);

      // Click the old selection after its checkpoint changed.

      staleButton.click();

      await until(

        ()=>!lcPhase12RuntimeV2().operation &&
          document.getElementById(
            "lcDurableRecoveryReviewPanel"
          )?.textContent.includes(
            "Recovery checkpoint changed"
          ),

        10000

      );

      require(

        !lcPhase12DurableReviewStateV1() &&

        state()?.confirmed===true &&

        T.requests.length===0 &&

        docs[0]?.text===SECOND,

        "Stale writer selection acquired review authority"

      );

      await lcPhase12DurableReviewOfferV1(A);

      const updatedButton=r6Button(writer);

      require(
        updatedButton,
        "Updated competing writer unavailable"
      );

      updatedButton.click();

      await until(

        ()=>lcPhase12DurableReviewStateV1()?.ready===true &&
          !lcPhase12RuntimeV2().operation,

        10000

      );

      const review=lcPhase12DurableReviewStateV1();

      require(

        review.record.writer_id===writer &&

        review.record.sequence===2 &&

        review.record.base_revision!==
          review.nativeRevision &&

        docs[0]?.text===
          "LC_R6_COMPETING_WRITER_NEWER" &&

        state()?.confirmed===false &&

        state()?.recoveryReview===true,

        "Competing or divergent revision review mismatch"

      );

      const blocked=await bridge().flush();

      require(

        blocked.ok===false &&

        T.requests.length===0 &&

        same(
          await T.read(A),
          evidence.baseline
        ),

        "Divergent writer acquired save authority"

      );

      await r6Return();

      competingRecord=updated;

      require(

        lcPhase12DurableEqualV1(

          await store.read(A,writer),

          updated

        ) &&

        lcPhase12DurableEqualV1(

          await store.read(
            A,
            evidence.pendingRecord.writer_id
          ),

          evidence.pendingRecord

        ),

        "Review changed an independent writer checkpoint"

      );

      diagnostics.competingWritersVerified=true;

    },

    false

  );

  await check(

    "Q19 Empty document recovery and native return remain protected",

    async()=>{

      const empty=r6Record(

        crypto.randomUUID(),

        "",

        true

      );

      const receipt=await store.put(empty);

      require(
        receipt.completed===true &&
        receipt.durability==="strict",
        "Empty recovery fixture not committed"
      );

      await lcPhase12DurableReviewOfferV1(A);

      const button=r6Button(empty.writer_id);

      require(button,"Empty recovery selection unavailable");

      button.click();

      await until(

        ()=>lcPhase12DurableReviewStateV1()?.ready===true &&
          !lcPhase12RuntimeV2().operation,

        10000

      );

      const view=lcPhase12RecoveryDocumentViewV1(
        docs,currentIndex
      );

      require(

        docs.length===0 &&

        currentIndex===-1 &&

        window.LC_ACTIVE_DOC_ID==="" &&

        view?.documents.length===0 &&

        view.active_document_id==="" &&

        state()?.recoveryReview===true &&

        state()?.confirmed===false,

        "Empty working state reconstruction failed"

      );

      const blocked=await bridge().flush();

      require(

        blocked.ok===false &&

        T.requests.length===0,

        "Empty recovery review authorized server deletion"

      );

      await r6Return();

      require(

        lcPhase12DurableEqualV1(

          await store.read(
            A,empty.writer_id
          ),

          empty

        ) &&

        same(
          await T.read(A),
          evidence.baseline
        ),

        "Empty recovery changed native state or checkpoint"

      );

      diagnostics.emptyRecoveryVerified=true;

    },

    false

  );

  await check(

    "Q20 Storage failure feedback and overlapping checkpoint transactions",

    async()=>{

      // Use the real durable coordinator and a separate
      // IndexedDB database. No native persistence is invoked.

      const originalStore=
        window.LC_PHASE12_DURABLE_STORE_V1;

      const originalStatus=document.getElementById(
        "lcDurableCheckpointStatus"
      )?.textContent || "";

      const testStore=lcCreateDurableRecoveryStoreV1({

        databaseName:
          "lc_r6_regression_"+crypto.randomUUID()

      });

      const failedStore=lcCreateDurableRecoveryStoreV1({

        databaseName:
          "lc_r6_fault_"+crypto.randomUUID(),

        indexedDB:{

          open(){

            throw new Error(
              "LC_R6_SIMULATED_STORAGE_UNAVAILABLE"
            );

          }

        }

      });

      const coordinator=
        lcPhase12CreateDurableCoordinatorV1();

      const pendingState={

        pending:true,

        revision:evidence.baseline.revision

      };

      const first=r6Record(
        "fixture","LC_R6_QUEUE_FIRST"
      ).payload;

      const second=r6Record(
        "fixture","LC_R6_QUEUE_SECOND"
      ).payload;

      const third=r6Record(
        "fixture","LC_R6_QUEUE_LATEST"
      ).payload;

      const writes=[];

      const receipts=[];

      let release=null;

      let firstHeld=false;

      function status(){

        return document.getElementById(
          "lcDurableCheckpointStatus"
        )?.textContent || "";

      }

      try{

        window.LC_PHASE12_DURABLE_STORE_V1=
          failedStore;

        coordinator.observe(
          A,first,pendingState
        );

        await until(

          ()=>status().includes(
            "requires attention"
          ),

          10000

        );

        require(

          !status().includes(
            "Changes protected locally"
          ),

          "Failed transaction claimed local protection"

        );

        // Restore real IndexedDB storage while retaining
        // the same coordinator, writer and pending payload.

        window.LC_PHASE12_DURABLE_STORE_V1={

          async put(record){

            writes.push(
              lcPhase12DurableCopyV1(record)
            );

            if(writes.length===1){

              await new Promise(resolve=>{

                release=resolve;

                firstHeld=true;

              });

            }

            const receipt=await testStore.put(record);

            receipts.push(receipt);

            return receipt;

          },

          read:(...args)=>testStore.read(...args),

          list:(...args)=>testStore.list(...args),

          retire:(...args)=>testStore.retire(...args),

          countPending:()=>testStore.countPending()

        };

        coordinator.observe(
          A,first,pendingState
        );

        await until(()=>firstHeld,10000);

        require(

          !status().includes(
            "Changes protected locally"
          ) &&

          (await testStore.list(A)).length===0,

          "Checkpoint acknowledged before transaction completion"

        );

        coordinator.observe(
          A,second,pendingState
        );

        coordinator.observe(
          A,third,pendingState
        );

        release();

        await until(

          ()=>receipts.length===2 &&
            status()==="Changes protected locally.",

          10000

        );

        const records=await testStore.list(A);

        require(

          writes.length===2 &&

          records.length===1 &&

          receipts.every(
            receipt=>
              receipt.completed===true &&
              receipt.durability==="strict"
          ) &&

          records[0].writer_id===writes[0].writer_id &&

          records[0].sequence>writes[0].sequence &&

          lcPhase12DurableEqualV1(
            records[0].payload,third
          ) &&

          T.requests.length===0,

          "Failed-write retry or overlapping-write ordering failed"

        );

        diagnostics.storageFailureVerified=true;

        diagnostics.coalescedCheckpointWritesVerified=true;

      }finally{

        if(release) release();

        window.LC_PHASE12_DURABLE_STORE_V1=
          originalStore;

        lcPhase12DurableStatusV1(
          A,originalStatus
        );

        await testStore.close();

      }

      require(

        same(
          await T.read(A),
          evidence.baseline
        ) &&

        same(
          await T.read(B),
          evidence.baselineB
        ) &&

        same(
          await T.read(C),
          evidence.baselineC
        ) &&

        lcPhase12DurableEqualV1(

          await store.read(
            A,
            evidence.pendingRecord.writer_id
          ),

          evidence.pendingRecord

        ) &&

        T.requests.length===0 &&

        T.errors.length===0,

        "Regression changed protected native data"

      );

    },

    false

  );


  // C3 extends the certified C2B baseline without altering application bytes.
  const eq3=lcPhase12DurableEqualV1;
  const writer3=evidence.pendingRecord.writer_id;
  let originalA3=null, scopedB3=null, scopedC3=null, nativeAdvanced3=null, externalReceipt3=null;
  let oldAButton3=null;
  const exact3=async(target,baseline)=>eq3(await T.read(target),baseline);

  async function reject3(operation,label){
    let refused=false;
    try{await operation();}catch(error){refused=true;}
    require(refused,label+" was not rejected");
  }
  function record3(target,baseline,label){
    const record=r6Record(writer3,label);
    Object.assign(record,target);
    Object.assign(record.payload,target);
    record.base_revision=baseline.revision;
    record.cache_key=lcPhase12RecoveryKeyV2(target);
    const raw=JSON.parse(record.raw);
    Object.assign(raw,target);
    record.raw=JSON.stringify(raw);
    return record;
  }
  async function stored3(target,record){
    require(eq3(await store.read(target,record.writer_id),record),"Scoped checkpoint differs");
  }
  async function return3(target,baseline){
    const button=document.getElementById("lcDurableRecoveryReturn");
    require(button,"Actual native return action unavailable");
    button.click();
    await until(()=>!lcPhase12DurableReviewStateV1() &&
      !lcPhase12StartupRecoveryV1() && !lcPhase12RuntimeV2().operation,10000);
    require(same(ctx(),target) && state()?.confirmed===true &&
      state()?.pending===false && state()?.revision===baseline.revision &&
      docs[0]?.text===baseline.documents.documents[0].text &&
      viewerEl.textContent.includes(baseline.documents.documents[0].text),
      "Native return did not restore the scoped opened revision");
    require(await exact3(target,baseline),"Native contents changed during return");
  }

  await check("C3-01 Full native snapshots and existing checkpoint inventory preserved",async()=>{
    require(checks.every(x=>x.status==="PASS"),"C2B regression prerequisite failed");
    require(await exact3(A,evidence.baseline) &&
      await exact3(B,evidence.baselineB) && await exact3(C,evidence.baselineC),
      "Full native snapshot changed during C2B baseline replay");
    originalA3=await store.list(A);
    require(originalA3.length===3 && (await store.list(B)).length===0 &&
      (await store.list(C)).length===0 && T.requests.length===0,
      "Unexpected pre-C3 checkpoint scope or native writes");
    await stored3(A,evidence.pendingRecord);
    diagnostics.c3FullBaseline=true;
  });

  await check("C3-02 Identical writer ID remains isolated across workspace and session keys",async()=>{
    scopedB3=record3(B,evidence.baselineB,"LC_C3_SESSION_B");
    scopedC3=record3(C,evidence.baselineC,"LC_C3_WORKSPACE_C");
    const pb=await store.put(scopedB3),pc=await store.put(scopedC3);
    require(pb.completed===true && pc.completed===true &&
      pb.durability==="strict" && pc.durability==="strict",
      "Independent scoped durable transactions not confirmed");
    await stored3(A,evidence.pendingRecord);
    await stored3(B,scopedB3);
    await stored3(C,scopedC3);
    require(eq3(await store.list(A),originalA3) &&
      eq3(await store.list(B),[scopedB3]) && eq3(await store.list(C),[scopedC3]) &&
      await store.countPending()===originalA3.length+2,
      "Same writer ID caused cross-scope lookup, replacement or count mismatch");
    diagnostics.c3SameWriterIsolation=true;
  });

  await check("C3-03 Mixed lifecycle payloads and foreign recovery cache keys rejected",async()=>{
    const invalidRaw=lcPhase12DurableCopyV1(scopedB3);
    invalidRaw.sequence+=1;
    const raw=JSON.parse(invalidRaw.raw);
    raw.session_id=A.session_id;
    invalidRaw.raw=JSON.stringify(raw);
    await reject3(()=>store.put(invalidRaw),"Mixed-session raw cache");
    const invalidPayload=lcPhase12DurableCopyV1(scopedC3);
    invalidPayload.sequence+=1;
    invalidPayload.payload.workspace_id=A.workspace_id;
    await reject3(()=>store.put(invalidPayload),"Mixed-workspace native payload");
    const invalidKey=lcPhase12DurableCopyV1(scopedB3);
    invalidKey.cache_key=lcPhase12RecoveryKeyV2(A);
    await reject3(()=>lcPhase12DurableReviewValidateV1(invalidKey,B),"Foreign cache key at review boundary");
    await stored3(B,scopedB3);
    await stored3(C,scopedC3);
    require(eq3(await store.list(A),originalA3),"Invalid records changed valid scope");
    diagnostics.c3MixedIdentityRejected=true;
  });

  await check("C3-04 Actual session and workspace navigation reject a detached foreign recovery selection",async()=>{
    require(await lcPhase12DurableReviewOfferV1(A),"A recovery offer unavailable");
    oldAButton3=r6Button(writer3);
    require(oldAButton3,"A scoped selection unavailable");
    await restore(B);
    require(state()?.revision===evidence.baselineB.revision &&
      docs[0]?.text===evidence.baselineB.documents.documents[0].text &&
      document.querySelectorAll("[data-recovery-writer]").length===1 &&
      r6Button(writer3)!==oldAButton3,"B native state or same-writer choice incorrect");
    oldAButton3.click();
    await until(()=>!lcPhase12RuntimeV2().operation &&
      document.getElementById("lcDurableRecoveryReviewPanel")?.textContent.includes(
        "Confirmed native recovery context unavailable"),10000);
    require(!lcPhase12DurableReviewStateV1() && same(ctx(),B) &&
      state()?.confirmed===true && T.requests.length===0,
      "Detached A selection acquired B review authority");
    r6Button(writer3).click();
    await until(()=>lcPhase12DurableReviewStateV1()?.ready===true &&
      !lcPhase12RuntimeV2().operation,10000);
    require(eq3(lcPhase12DurableReviewStateV1().record,scopedB3) &&
      docs[0]?.text==="LC_C3_SESSION_B" && state()?.recoveryReview===true,
      "B same-writer selection applied wrong recovery");
    await return3(B,evidence.baselineB);
    await restore(C);
    require(localStorage.getItem("lc_workspace_id")===C.workspace_id &&
      localStorage.getItem("workspace_id")===C.workspace_id &&
      localStorage.getItem("lc_active_session_id_"+C.workspace_id)===C.session_id &&
      localStorage.getItem("lc_active_session_id_"+A.workspace_id)===B.session_id,
      "Canonical cross-workspace identity aliases or previous scoped session changed");
    require(document.querySelectorAll("[data-recovery-writer]").length===1 &&
      docs[0]?.text===evidence.baselineC.documents.documents[0].text,
      "C scope recovery offer/native state incorrect");
    r6Button(writer3).click();
    await until(()=>lcPhase12DurableReviewStateV1()?.ready===true &&
      !lcPhase12RuntimeV2().operation,10000);
    require(eq3(lcPhase12DurableReviewStateV1().record,scopedC3) &&
      docs[0]?.text==="LC_C3_WORKSPACE_C" && state()?.recoveryReview===true,
      "C same-writer selection applied wrong recovery");
    await return3(C,evidence.baselineC);
    require(await exact3(A,evidence.baseline) && await exact3(B,evidence.baselineB) &&
      await exact3(C,evidence.baselineC) && T.requests.length===0,
      "Cross-scope review changed native storage");
    diagnostics.c3NavigationIsolated=true;
  });

  await check("C3-05 Independent native writer advances revision and stale compare-and-save fails closed",async()=>{
    require(same(ctx(),C),"Independent writer should not use current Editor binding");
    const advanced=await T.externalAdvance(A,evidence.baseline.revision);
    externalReceipt3=advanced.body;
    require(advanced.status===200 && externalReceipt3.ok===true &&
      same(externalReceipt3,A) && externalReceipt3.previous_revision===evidence.baseline.revision &&
      /^r1-[0-9a-f]{64}$/.test(externalReceipt3.revision) &&
      externalReceipt3.revision!==evidence.baseline.revision,
      "Actual independent native writer did not advance revision");
    nativeAdvanced3=await T.read(A);
    require(nativeAdvanced3.revision===externalReceipt3.revision &&
      nativeAdvanced3.documents.documents[0].text==="LC_C3_NATIVE_ADVANCED Article 1",
      "Native revision/content acknowledgement inconsistent");
    const stale=await T.externalAdvance(A,evidence.baseline.revision);
    require(stale.status===409 &&
      stale.body.detail?.code==="revision_conflict" &&
      stale.body.detail?.current_revision===nativeAdvanced3.revision &&
      stale.body.detail?.expected_revision===evidence.baseline.revision,
      "Stale native expected revision did not fail closed");
    require(await exact3(A,nativeAdvanced3) && await exact3(B,evidence.baselineB) &&
      await exact3(C,evidence.baselineC) && state()?.revision===evidence.baselineC.revision &&
      T.requests.length===0,"External native revision changed independent Editor context");
    diagnostics.c3NativeRevisionCAS=true;
  });

  await check("C3-06 Native receipt cannot retire foreign or different recovery snapshots",async()=>{
    require(externalReceipt3?.ok===true,"Actual native acknowledgement required");
    await reject3(()=>store.retire(scopedB3,externalReceipt3,scopedB3.payload),"Foreign session acknowledgement");
    await reject3(()=>store.retire(scopedC3,externalReceipt3,scopedC3.payload),"Foreign workspace acknowledgement");
    const wrong=lcPhase12DurableCopyV1(evidence.pendingRecord.payload);
    wrong.documents[0].text="LC_C3_ACK_DIFFERENT_PAYLOAD";
    await reject3(()=>store.retire(evidence.pendingRecord,externalReceipt3,wrong),"Different payload acknowledgement");
    const obsolete=lcPhase12DurableCopyV1(evidence.pendingRecord);
    obsolete.sequence+=1;
    await reject3(()=>store.retire(obsolete,externalReceipt3,obsolete.payload),"Unmatched checkpoint generation");
    await stored3(A,evidence.pendingRecord);
    await stored3(B,scopedB3);
    await stored3(C,scopedC3);
    require(eq3(await store.list(A),originalA3),"Rejected retirement changed checkpoints");
    diagnostics.c3ReceiptIsolation=true;
  });

  await check("C3-07 Actual reopened native revision places older recovered work in protected divergent review",async()=>{
    await restore(A);
    require(state()?.revision===nativeAdvanced3.revision &&
      docs[0]?.text==="LC_C3_NATIVE_ADVANCED Article 1" &&
      document.querySelectorAll("[data-recovery-writer]").length===originalA3.length,
      "Restoration did not bind actual new native revision");
    r6Button(writer3).click();
    await until(()=>lcPhase12DurableReviewStateV1()?.ready===true &&
      !lcPhase12RuntimeV2().operation,10000);
    const review=lcPhase12DurableReviewStateV1();
    require(eq3(review.record,evidence.pendingRecord) &&
      review.record.base_revision===evidence.baseline.revision &&
      review.nativeRevision===nativeAdvanced3.revision &&
      review.record.base_revision!==review.nativeRevision &&
      docs[0]?.text===DIRTY && state()?.confirmed===false && state()?.recoveryReview===true &&
      document.getElementById("lcDurableRecoveryReviewPanel")?.textContent.includes("Server revision differs"),
      "Actual divergent revision was not presented as protected review");
    const manual=await lcPhase12ManualSaveV1();
    const flushResult=await bridge().flush();
    const switched=await window.LC_openWorkspaceFileInEditor(B.workspace_id,B.session_id);
    require(manual.ok===false && flushResult.ok===false && switched?.ok===false &&
      lcPhase12BeginTransitionV2("logout")===null && lcPhase12BeginTransitionV2("upload")===null &&
      T.requests.length===0 && await exact3(A,nativeAdvanced3),
      "Divergent recovered state obtained persistence/replacement authority");
    diagnostics.c3RealDivergenceProtected=true;
  });

  await check("C3-08 Native return restores the new revision and retains all independent recovery records",async()=>{
    await return3(A,nativeAdvanced3);
    require(eq3(await store.list(A),originalA3) &&
      eq3(await store.list(B),[scopedB3]) && eq3(await store.list(C),[scopedC3]) &&
      await exact3(A,nativeAdvanced3) && await exact3(B,evidence.baselineB) &&
      await exact3(C,evidence.baselineC) &&
      T.requests.length===0 && T.previewRequests.length===0 && T.errors.length===0,
      "Return changed native revision, independent recoveries or original preview");
    diagnostics.c3NativeReturnAndRetention=true;
    diagnostics.c3ExternalRevision=nativeAdvanced3.revision;
  });

  await T.report({
    type:"complete",
    crashDiagnostics:diagnostics,
    previewRequests:T.previewRequests,
    status:checks.every(x=>x.status==="PASS")
      ?"PASS":"FAIL",
    checks,
    requests:T.requests,
    alerts:T.alerts,
    errors:T.errors
  });

}catch(error){

  await T.report({
    type:"complete",
    status:"FAIL",
    checks,
    crashDiagnostics:diagnostics,
    previewRequests:T.previewRequests,
    error:String(error.stack||error),
    context:(()=>{try{return ctx()}catch(e){return {diagnosticError:String(e)}}})(),
    scheduler:(()=>{try{return state()}catch(e){return {diagnosticError:String(e)}}})(),
    documents:(()=>{try{return window.LC_getDocsSnapshot?.()}catch(e){return {diagnosticError:String(e)}}})(),
    requests:T.requests,
    alerts:T.alerts,
    errors:T.errors
  });
}

})();
"""


if MODE == "no_legacy":
    # Remove the legacy-cache-specific Q16-Q20 from this separate pass.
    # Q01-Q15 are unchanged; add explicit proof of the original missing-key scenario.
    start = '  await check(\n\n    "Q16 Changed legacy recovery cache cannot authorize replacement",'
    end = '  let recoveredNative=null;'
    assert suite.count(start) == suite.count(end) == 1
    a,b = suite.index(start),suite.index(end)
    assert a < b
    suite = suite[:a] + suite[b:]
    start = '  await check(\n\n    "Q17 Verified divergent legacy cache completes protected handoff",'
    end = '  await T.report({\n    type:"complete",\n    crashDiagnostics:diagnostics,'
    assert suite.count(start) == suite.count(end) == 1
    a,b = suite.index(start),suite.index(end)
    assert a < b
    new_check = r"""
  await check(
    "Q21 Original missing legacy identity and cache: native baseline and recovery preserved",
    async()=>{
      const preboot=window.__LC_C2B_NO_LEGACY_PREBOOT;
      require(
        preboot && preboot.origin===location.origin &&
        preboot.cacheKey===evidence.pendingRecord.cache_key &&
        preboot.raw===null &&
        preboot.identity.workspace===null &&
        preboot.identity.legacyWorkspace===null &&
        preboot.identity.session===null &&
        !window.__LC_R6_LEGACY_FIXTURE &&
        diagnostics.restoreBefore?.recovery===null,
        "Legacy lifecycle and cache absence not demonstrated"
      );
      require(
        diagnostics.completeCheckpointRecovered===true &&
        diagnostics.startupDiscoveryVerified===true &&
        diagnostics.editorReconstructionVerified===true &&
        diagnostics.nativeReturnVerified===true &&
        diagnostics.checkpointRetainedAfterReview===true &&
        lcPhase12DurableEqualV1(await T.read(A),evidence.baseline) &&
        lcPhase12DurableEqualV1(await T.read(B),evidence.baselineB) &&
        lcPhase12DurableEqualV1(await T.read(C),evidence.baselineC) &&
        lcPhase12DurableEqualV1(
          await store.read(A,evidence.pendingRecord.writer_id),
          evidence.pendingRecord
        ) &&
        T.requests.length===0 && T.errors.length===0,
        "Missing legacy cache recovery or exact native baseline protection failed"
      );
      diagnostics.noLegacyPreboot=preboot;
      diagnostics.noLegacyRecoveryVerified=true;
    },
    false
  );

"""
    suite = suite[:a] + new_check + suite[b:]

html = index_raw.decode("utf-8-sig")

head = re.search(r"<head\b[^>]*>",html,re.I)

assert head

html = (
    html[:head.end()] +
    bootstrap +
    html[head.end():]
).encode("utf-8")

instrumented = (
    front_candidate.decode("utf-8-sig") +
    "\n\n" + suite
).encode("utf-8")

result = {}
trace = []
completed = threading.Event()
guard = threading.RLock()
crash_transport_release = threading.Event()
crash_transport_blocked = []
c3_external_trace = []
boot_events = []
http_events = []
check_progress = []
launch_attempts = []
syntax_artifacts = []
def check_served_js(label,raw):
    path=MODE_REPORT.parent/(MODE+"_"+label+"_served.js")
    with path.open("xb") as handle:handle.write(raw)
    subprocess.run(["node","--check",str(path)],check=True,timeout=60)
    syntax_artifacts.append({"path":str(path),"sha256":sha(raw)})
    print("[PASS] Exact "+label+" served JavaScript syntax",flush=True)
check_served_js("first",instrumented)

module_name = (
    "backend.server.routes."
    "_phase12_5_selection_" + suffix
)

module = types.ModuleType(module_name)

module.__file__ = str(back_candidate_path)
module.__package__ = "backend.server.routes"

sys.modules[module_name] = module

browser = Path(
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
)

assert browser.is_file(), "Microsoft Edge unavailable"

disk_checks = []

def disk_check(name,condition,executed=True):

    status = (
        "PASS" if condition else "FAIL"
    ) if executed else "NOT_RUN"

    disk_checks.append({
        "name":name,
        "status":status
    })

    print("["+status+"]",name,flush=True)

with TemporaryDirectory(
    prefix="lc_phase12_5_selection_store_"
) as tmp:

    isolated = Path(tmp).resolve()

    with patch.object(
        store,"DATA_DIR",isolated
    ), patch.object(
        files_routes,"DOCS_DIR",
        isolated/"original_uploads"
    ):

        try:

            exec(
                compile(
                    back_candidate,
                    str(back_candidate_path),
                    "exec"
                ),
                module.__dict__
            )

            app = FastAPI()
            app.include_router(module.router)
            app.include_router(files_routes.router)

            assert len([
                route for route in app.routes
                if route.path == "/api/files/preview"
                and "GET" in getattr(
                    route,"methods",set()
                )
            ]) == 1

            with TestClient(app) as client:

                def session(ctx):

                    path = store.session_root(
                        ctx["workspace_id"],
                        ctx["session_id"]
                    ).resolve()

                    assert isolated in path.parents

                    return path

                def snapshot(ctx):

                    path = session(ctx)

                    return {
                        p.relative_to(path).as_posix():
                            sha(p.read_bytes())

                        for p in path.rglob("*")
                        if p.is_file()
                    }

                for context,label in [
                    (A,"A"),(B,"B"),(C,"C"),(D,"D")
                ]:

                    session(context)

                    response = client.post(
                        SAVE,json=fixture(context,label)
                    )

                    assert response.status_code==200, (
                        response.text
                    )

                historical = (
                    session(D)/"documents/documents.json"
                )

                malformed = load(historical)

                malformed["documents"][1] = dict(
                    malformed["documents"][0]
                )

                historical.write_text(
                    json.dumps(malformed,indent=2),
                    encoding="utf-8"
                )

                untouched_c = snapshot(C)
                untouched_d = snapshot(D)

                print("[PASS] Four fictional sessions prepared")
                print("[PASS] Historical malformed fixture prepared")


                original_root = (
                    isolated/"original_uploads"
                ).resolve()

                original_root.mkdir(
                    parents=True,exist_ok=True
                )

                for context,label,upload_doc_ids in [
                    (A,"A",["doc_1","doc_2"]),
                    (C,"C",["doc_1"])
                ]:

                    ws = context["workspace_id"]

                    folder = Path(
                        files_routes._ws_dir(ws)
                    ).resolve()

                    idx = Path(
                        files_routes._index_path(ws)
                    ).resolve()

                    assert original_root in folder.parents
                    assert idx.parent == folder

                    folder.mkdir(
                        parents=True,exist_ok=True
                    )

                    records = []

                    for identity in upload_doc_ids:

                        stored = identity+"__original.html"

                        article = (
                            label+" ORIGINAL UPLOAD "+
                            identity
                        )

                        (folder/stored).write_text(
                            "<html><body><p>"+
                            article+
                            "</p></body></html>",
                            encoding="utf-8"
                        )

                        records.append({
                            "doc_id":identity,
                            "filename":identity+".html",
                            "stored_name":stored,
                            "ext":".html",
                            "content_type":"text/html"
                        })

                    idx.write_text(
                        json.dumps(records,indent=2),
                        encoding="utf-8"
                    )

                def originals_snapshot():

                    return {
                        p.relative_to(original_root).as_posix():
                            sha(p.read_bytes())

                        for p in original_root.rglob("*")
                        if p.is_file()
                    }

                originals_before = originals_snapshot()

                def preview_check(name, condition, evidence):

                    status = "PASS" if condition else "FAIL"

                    native_preview_checks.append({
                        "name":name,
                        "status":status,
                        "evidence":evidence
                    })

                    print("["+status+"]",name,flush=True)

                    if not condition:
                        print(evidence,flush=True)

                def native_preview(ctx,identity):

                    return client.get(
                        "/api/files/preview",
                        params={
                            "workspace_id":ctx["workspace_id"],
                            "doc_id":identity
                        }
                    )

                for context,label in [(A,"A"),(C,"C")]:

                    response = native_preview(context,"doc_1")
                    data = response.json()

                    preview_check(
                        label+" original preview identity and content",

                        response.status_code==200
                        and data.get("workspace_id")==
                            context["workspace_id"]
                        and data.get("doc_id")=="doc_1"
                        and label+" ORIGINAL UPLOAD doc_1"
                            in str(data.get("text","")),

                        {
                            "status":response.status_code,
                            "response":data
                        }
                    )

                missing = native_preview(C,"doc_2")

                preview_check(
                    "Missing original does not fall back across workspaces",
                    missing.status_code==404,
                    {"status":missing.status_code}
                )

                preview_check(
                    "Original preview endpoint is read-only",
                    originals_snapshot()==originals_before,
                    {}
                )



                class Handler(BaseHTTPRequestHandler):

                    def log_message(self,*args):
                        with guard:
                            if len(http_events)<1500:
                                http_events.append({"method":self.command,"path":urlparse(self.path).path,
                                                    "message":(str(args[0])%args[1:])[:1000]})

                    def send_data(
                        self,data,status=200,
                        kind="application/json"
                    ):

                        self.send_response(status)
                        self.send_header("Content-Type",kind)
                        self.send_header(
                            "Content-Length",str(len(data))
                        )
                        self.send_header(
                            "Cache-Control","no-store"
                        )
                        self.send_header(
                            "Content-Security-Policy",
                            "default-src 'self' data: blob:; "
                            "script-src 'self' 'unsafe-inline' "
                            "'unsafe-eval' blob:; "
                            "style-src 'self' 'unsafe-inline'; "
                            "img-src 'self' data: blob:; "
                            "connect-src 'self'; "
                            "object-src 'none'; "
                            "frame-src 'none'; "
                            "form-action 'self'"
                        )

                        self.end_headers()
                        self.wfile.write(data)

                    def send_json(self,data,status=200):

                        return self.send_data(
                            json.dumps(data).encode("utf-8"),
                            status
                        )

                    def do_GET(self):

                        url = urlparse(self.path)
                        path = unquote(url.path)



                        if path == "/api/files/preview":

                            q = parse_qs(url.query)

                            ws = q.get(
                                "workspace_id",[""]
                            )[0]

                            did = q.get(
                                "doc_id",[""]
                            )[0]

                            if (
                                ws not in {
                                    pair[0] for pair in allowed
                                }
                                or did not in ["doc_1","doc_2"]
                            ):

                                return self.send_json(
                                    {"ok":False},403
                                )

                            response = client.get(
                                "/api/files/preview",

                                params={
                                    "workspace_id":ws,
                                    "doc_id":did
                                }
                            )

                            with guard:

                                preview_trace.append({
                                    "workspace_id":ws,
                                    "doc_id":did,
                                    "status":response.status_code,
                                    "response":response.json()
                                })

                            return self.send_data(
                                response.content,
                                response.status_code
                            )

                        if path=="/__health":
                            return self.send_json({"ok":True,"html_sha256":sha(html),
                                                   "served_js_sha256":sha(instrumented)})

                        if path==RESTORE:

                            q = parse_qs(url.query)

                            ws = q.get(
                                "workspace_id",[""]
                            )[0]

                            sid = q.get(
                                "session_id",[""]
                            )[0]

                            if (ws,sid) not in allowed:

                                return self.send_json(
                                    {"ok":False},403
                                )

                            response = client.get(
                                RESTORE,
                                params={
                                    "workspace_id":ws,
                                    "session_id":sid
                                }
                            )

                            with guard:

                                trace.append({
                                    "method":"GET",
                                    "workspace_id":ws,
                                    "session_id":sid,
                                    "status":response.status_code
                                })

                            return self.send_data(
                                response.content,
                                response.status_code
                            )

                        if path in ["/","/index.html"]:

                            return self.send_data(
                                html,
                                kind="text/html; charset=utf-8"
                            )

                        if path=="/assets/js/app.js":

                            return self.send_data(
                                instrumented,
                                kind="text/javascript; charset=utf-8"
                            )

                        if path.startswith("/api/"):

                            return self.send_json(
                                {"ok":False},403
                            )

                        file = (
                            public/path.lstrip("/")
                        ).resolve()

                        if (
                            not file.is_relative_to(public.resolve())
                            or not file.is_file()
                        ):

                            return self.send_json(
                                {"ok":False},404
                            )

                        kind = mimetypes.guess_type(
                            str(file)
                        )[0] or "application/octet-stream"

                        if file.suffix in [".js",".mjs"]:
                            kind="text/javascript"

                        return self.send_data(
                            file.read_bytes(),kind=kind
                        )

                    def do_POST(self):

                        length = int(
                            self.headers.get(
                                "Content-Length","0"
                            )
                        )

                        if not 0 < length <= 5000000:

                            return self.send_json(
                                {"ok":False},400
                            )

                        body = json.loads(
                            self.rfile.read(length)
                        )

                        path = urlparse(self.path).path

                        if path=="/__gate":

                            final = (
                                body.get("type")=="complete"
                            )

                            with guard:

                                if body.get("type")=="boot":
                                    body["phase"]="restart" if len(syntax_artifacts)==2 else "first"
                                    if len(boot_events)<250:
                                        boot_events.append(body)
                                    if body.get("stage") in {"bootstrap_enter","suite_enter","editor_ready","browser_error","browser_rejection"}:
                                        print("[BROWSER]",body.get("phase"),body.get("stage"),body.get("detail",""),flush=True)
                                elif body.get("type")=="check":
                                    check_progress.append(body)

                                    print(
                                        "["+body["status"]+"]",
                                        body["name"],
                                        flush=True
                                    )

                                    if body["status"]=="FAIL":

                                        print(
                                            body.get("error"),
                                            flush=True
                                        )

                                elif final:

                                    result.update(body)

                            self.send_json({"ok":True})

                            if final:
                                completed.set()

                            return

                        if path=="/__c3_native":
                            # Scope is fixed to fictional A; only the two explicit C3 CAS
                            # attempts are allowed. Dispatch through the real native route.
                            if ((body.get("workspace_id"),body.get("session_id")) !=
                                (A["workspace_id"],A["session_id"]) or
                                set(body)!={"workspace_id","session_id","expected_revision"} or
                                not isinstance(body.get("expected_revision"),str) or
                                not re.fullmatch(r"r1-[0-9a-f]{64}",body["expected_revision"]) or
                                len(c3_external_trace)>=2):
                                return self.send_json({"ok":False},403)
                            session(A)
                            before = snapshot(A)
                            foreign_before = [snapshot(c) for c in (B,C,D)]
                            payload = fixture(A,"LC_C3_NATIVE_ADVANCED")
                            payload["expected_revision"] = body["expected_revision"]
                            response = client.post(SAVE,json=payload)
                            after = snapshot(A)
                            foreign_after = [snapshot(c) for c in (B,C,D)]
                            with guard:
                                c3_external_trace.append({
                                    "expected_revision":body["expected_revision"],
                                    "status":response.status_code,"response":response.json(),
                                    "before":before,"after":after,
                                    "foreign_before":foreign_before,"foreign_after":foreign_after
                                })
                            return self.send_data(response.content,response.status_code)

                        if path!=SAVE:

                            return self.send_json(
                                {"ok":False},403
                            )

                        ws=body.get("workspace_id")
                        sid=body.get("session_id")

                        if (ws,sid) not in allowed:

                            return self.send_json(
                                {"ok":False},403
                            )

                        # Only the specific final dirty fixture from the first test
                        # process is interrupted BEFORE native storage. Restart
                        # traffic and all other saves use the original native path.
                        generation = self.headers.get("X-LC-C2B-Test-Phase")
                        documents = body.get("documents")
                        if (generation == "first" and (ws,sid) == (A["workspace_id"],A["session_id"])
                            and isinstance(documents,list) and documents
                            and isinstance(documents[0],dict)
                            and documents[0].get("text") == "LC_R5A_CRASH_CHECKPOINT"):
                            with guard:
                                crash_transport_blocked.append({
                                    "workspace_id":ws, "session_id":sid,
                                    "expected_revision":body.get("expected_revision"),
                                    "marker":"LC_R5A_CRASH_CHECKPOINT",
                                    "generation":generation,
                                    "native_dispatched":False,
                                })
                            crash_transport_release.wait(timeout=30)
                            self.close_connection = True
                            return

                        session({
                            "workspace_id":ws,
                            "session_id":sid
                        })

                        response = client.post(
                            SAVE,json=body
                        )

                        with guard:

                            trace.append({
                                "method":"POST",
                                "workspace_id":ws,
                                "session_id":sid,
                                "status":response.status_code,
                                "expected_revision":
                                    body.get("expected_revision"),
                                "active_document_id":
                                    body.get("active_document_id"),
                                "documents":body.get("documents"),
                                "response":response.json()
                            })

                        return self.send_data(
                            response.content,
                            response.status_code
                        )

                server = ThreadingHTTPServer(
                    ("127.0.0.1",0),Handler
                )

                worker = threading.Thread(
                    target=server.serve_forever,
                    daemon=True
                )

                worker.start()

                browser_log = ""
                log = MODE_REPORT.parent/(MODE+"_browser.log")
                log.touch(exist_ok=False)
                crash_events = {"termination_executed":False,"restart_executed":False}

                print()
                print("4 - ACTUAL EDITOR BROWSER REQUALIFICATION")

                try:

                    with TemporaryDirectory(
                        prefix="lc_phase12_5_selection_profile_",
                        ignore_cleanup_errors=True
                    ) as browser_tmp:

                        profile = Path(browser_tmp)/"profile"

                        port = server.server_address[1]

                        # Prove the loopback served identity before launching the browser.
                        # http.client connects directly, independently of proxy environment variables.
                        from http.client import HTTPConnection
                        probe=HTTPConnection("127.0.0.1",port,timeout=10)
                        try:
                            probe.request("GET","/__health")
                            response=probe.getresponse()
                            assert response.status==200
                            health=json.loads(response.read())
                        finally:
                            probe.close()
                        assert health=={"ok":True,"html_sha256":sha(html),"served_js_sha256":sha(instrumented)}
                        print("[PASS] Isolated browser HTTP service and source identity verified",flush=True)
                        with log.open("ab") as output:

                            assert profile.resolve().is_relative_to(
                                Path(browser_tmp).resolve()
                            )

                            browser_args = [
                                str(browser),
                                "--headless=new",
                                "--enable-logging=stderr",
                                "--v=0",
                                "--disable-gpu",
                                "--no-first-run",
                                "--no-default-browser-check",
                                "--disable-background-networking",
                                "--no-proxy-server",
                                "--disable-sync",
                                "--disable-background-timer-throttling",
                                "--disable-renderer-backgrounding",
                                "--user-data-dir="+str(profile),
                                f"http://127.0.0.1:{port}/"
                            ]

                            def start_test_browser():
                                return WindowsTestJob(browser_args,output)

                            def terminate_test_tree(process, cleanup=False):
                                evidence=process.stop_verified(cleanup=cleanup)
                                if not cleanup:
                                    crash_events["termination_controller"]=evidence
                                else:
                                    launch_attempts[-1]["cleanup"]=evidence
                                print("[PASS] Dedicated Windows job drained; active processes: 0; PID:",process.pid,
                                      "exit code:",evidence["exit_code"],flush=True)
                                return evidence["exit_code"]

                            def native_post_count():

                                with guard:
                                    return sum(
                                        x["method"]=="POST"
                                        for x in trace
                                    )

                            def wait_report(process,phase,seconds=180):
                                import time
                                start=time.monotonic()
                                while time.monotonic()-start<seconds:
                                    if completed.wait(timeout=0.25):
                                        return True
                                    if process.poll() is not None:
                                        print("[BROWSER] "+phase+" exited before report:",process.returncode,flush=True)
                                        return False
                                    # Early abort only if browser has never navigated to the isolated page.
                                    if phase=="first" and time.monotonic()-start>=60:
                                        with guard:
                                            navigated=any(x["method"]=="GET" and x["path"] in {"/","/index.html"} for x in http_events)
                                            no_activity=not navigated and not boot_events and not check_progress and not trace
                                        if no_activity:
                                            print("[BROWSER] No navigation after 60 seconds",flush=True)
                                            return False
                                return completed.is_set()

                            process = start_test_browser()
                            launch_attempts.append({"pid":process.pid,"profile":profile.name,"phase":"first"})
                            print("[BROWSER] Started dedicated process:",process.pid,flush=True)

                            first_pid = process.pid

                            crash_events["first_pid"] = first_pid

                            finished = False

                            try:

                                first_finished = wait_report(process,"first")
                                # Retry once only when the first process never navigated, executed
                                # a test, or dispatched native traffic. Never retry an app failure.
                                with guard:
                                    never_started=(not first_finished and not boot_events and not check_progress and not trace
                                        and not any(x["method"]=="GET" and x["path"] in {"/","/index.html"} for x in http_events))
                                if never_started:
                                    terminate_test_tree(process,cleanup=True)
                                    launch_attempts[-1].update(exit_code=process.returncode,reason="No isolated page navigation")
                                    with guard:
                                        require(not boot_events and not check_progress and not trace and
                                            not any(x["method"]=="GET" and x["path"] in {"/","/index.html"} for x in http_events),
                                            "Browser activity raced with startup cleanup; refusing to repeat an attempted test")
                                    old_profile=profile
                                    profile=Path(browser_tmp)/"profile_retry"
                                    assert profile.resolve().is_relative_to(Path(browser_tmp).resolve()) and profile!=old_profile
                                    browser_args=[("--user-data-dir="+str(profile)) if x.startswith("--user-data-dir=") else x for x in browser_args]
                                    process=start_test_browser()
                                    first_pid=process.pid
                                    crash_events["first_pid"]=first_pid
                                    launch_attempts.append({"pid":first_pid,"profile":profile.name,"phase":"first_retry"})
                                    print("[BROWSER] Retrying one clean isolated startup:",first_pid,flush=True)
                                    first_finished=wait_report(process,"first")
                                launch_attempts[-1]["report_received"]=first_finished

                                finished = first_finished

                                if (
                                    first_finished
                                    and result.get("status")=="CRASH_READY"
                                ):

                                    assert process.poll() is None

                                    first_evidence = result.get("crashEvidence")

                                    assert isinstance(first_evidence,dict)

                                    assert len(first_evidence["checks"])==4

                                    assert all(
                                        x["status"]=="PASS"
                                        for x in first_evidence["checks"]
                                    )

                                    before_termination = native_post_count()

                                    assert before_termination > 0

                                    # Forced process-tree termination.
                                    # No graceful close or application shutdown call.

                                    exit_code = terminate_test_tree(process)
                                    crash_transport_release.set()

                                    crash_events.update({
                                        "termination_executed":True,
                                        "terminated_pid":first_pid,
                                        "termination_exit_code":exit_code,
                                        "native_posts_at_termination":before_termination,
                                        "native_posts_after_termination":
                                            native_post_count()
                                    })

                                    print(
                                        "[PASS] Dedicated browser process tree forcibly terminated:",
                                        first_pid,
                                        flush=True
                                    )

                                    # Verify that the expected pending edit did not
                                    # reach native storage during process termination.

                                    native_after_termination = client.get(
                                        RESTORE,
                                        params=A
                                    )

                                    assert native_after_termination.status_code==200

                                    crash_events["native_baseline_preserved_after_kill"] = (
                                        native_after_termination.json()
                                        == first_evidence["baseline"]
                                    )

                                    assert profile.is_dir()

                                    # Test-only evidence supplied in served JavaScript.
                                    # This does NOT populate localStorage, sessionStorage,
                                    # the Editor or the application's recovery cache.

                                    evidence_prefix = (
                                        "window.__LC_C2B_CRASH_EVIDENCE = "
                                        + json.dumps(
                                            first_evidence,
                                            ensure_ascii=True
                                        )
                                        + ";\n"
                                    ).encode("utf-8")

                                    if MODE == "no_legacy":
                                        instrumented = evidence_prefix + b'\n;(function(){\n  const record=window.__LC_C2B_CRASH_EVIDENCE.pendingRecord;\n  if(!record || !record.cache_key || !record.workspace_id) throw Error("Missing crash record");\n  const sessionKey="lc_active_session_id_"+record.workspace_id;\n  // Simulate original legacy keys absent, in the dedicated temporary browser profile.\n  // Do not write or delete IndexedDB, native storage, or any other keys.\n  for(const key of ["lc_workspace_id","workspace_id",sessionKey,record.cache_key]){\n    localStorage.removeItem(key);\n  }\n  window.__LC_C2B_NO_LEGACY_PREBOOT={\n    origin:location.origin,\n    cacheKey:record.cache_key,\n    raw:localStorage.getItem(record.cache_key),\n    identity:{\n      workspace:localStorage.getItem("lc_workspace_id"),\n      legacyWorkspace:localStorage.getItem("workspace_id"),\n      session:localStorage.getItem(sessionKey)\n    }\n  };\n})();\n' + instrumented
                                    else:
                                        instrumented = evidence_prefix + b'\n\n(function(){\n\n  const evidence=window.__LC_C2B_CRASH_EVIDENCE;\n\n  if(!evidence) return;\n\n  const record=evidence.pendingRecord;\n\n  if(!record || typeof record.raw!=="string"){\n\n    throw new Error(\n      "R6 controlled recovery fixture unavailable"\n    );\n\n  }\n\n  const ctx={\n\n    workspace_id:record.workspace_id,\n\n    session_id:record.session_id\n\n  };\n\n  localStorage.setItem(\n    "lc_workspace_id",\n    ctx.workspace_id\n  );\n\n  localStorage.setItem(\n    "workspace_id",\n    ctx.workspace_id\n  );\n\n  localStorage.setItem(\n    "lc_active_session_id_"+ctx.workspace_id,\n    ctx.session_id\n  );\n\n  localStorage.setItem(\n    record.cache_key,\n    record.raw\n  );\n\n  window.__LC_R6_LEGACY_FIXTURE={\n\n    applied:true,\n\n    context:ctx,\n\n    key:record.cache_key,\n\n    raw:record.raw\n\n  };\n\n})();\n\n' + b'\n\n(function(){\n\n  const evidence=window.__LC_C2B_CRASH_EVIDENCE;\n\n  if(!evidence) return;\n\n  try{\n\n    window.__LC_C2B_PREBOOT_OBSERVATION={\n\n      origin:location.origin,\n\n      cacheKey:evidence.cacheKey,\n\n      raw:localStorage.getItem(evidence.cacheKey),\n\n      identity:{\n        workspace:localStorage.getItem("lc_workspace_id"),\n\n        legacyWorkspace:\n          localStorage.getItem("workspace_id"),\n\n        session:localStorage.getItem(\n          "lc_active_session_id_"+\n          evidence.baseline.workspace_id\n        )\n      }\n\n    };\n\n  }catch(error){\n\n    window.__LC_C2B_PREBOOT_OBSERVATION={\n      error:String(error)\n    };\n\n  }\n\n})();\n\n' + instrumented

                                    check_served_js("restart",instrumented)
                                    with guard:

                                        result.clear()
                                        completed.clear()

                                    # Restart against the same origin and same profile.

                                    process = start_test_browser()

                                    assert process.pid != first_pid

                                    crash_events.update({
                                        "restart_executed":True,
                                        "restarted_pid":process.pid,
                                        "same_profile_reused":True
                                    })

                                    print(
                                        "[PASS] New dedicated browser process started:",
                                        process.pid,
                                        flush=True
                                    )

                                    launch_attempts.append({"pid":process.pid,"profile":profile.name,"phase":"restart"})
                                    finished = wait_report(process,"restart")
                                    launch_attempts[-1]["report_received"]=finished

                                    crash_events["native_posts_after_restart"] = (
                                        native_post_count()
                                    )

                                    crash_events["restart_report_received"] = finished

                            finally:

                                if not process.closed:
                                    terminate_test_tree(process,cleanup=True)
                                if launch_attempts:
                                    launch_attempts[-1]["exit_code"]=process.returncode
                                    if crash_events.get("restart_executed"):
                                        crash_events["final_cleanup"]=launch_attempts[-1].get("cleanup",{})

                        browser_log=log.read_text(
                            encoding="utf-8",
                            errors="replace"
                        )[-6000:]

                        if not finished:

                            result.update({
                                "status":"REVIEW",
                                "error":
                                    "Browser final report unavailable",
                                "startup_evidence":{"boot_events":boot_events,"check_progress":check_progress,"launch_attempts":launch_attempts,"http_events":http_events}
                            })

                except Exception as browser_exception:
                    import traceback
                    detail=traceback.format_exc()
                    with log.open("a",encoding="utf-8") as log_file:
                        log_file.write("\nHARNESS EXCEPTION:\n"+detail)
                    browser_log=log.read_text(encoding="utf-8",errors="replace")[-6000:]
                    result.update(status="REVIEW",error="Browser harness exception: "+str(browser_exception),harness_traceback=detail)
                    print("[REVIEW] Browser harness exception:",detail,flush=True)
                finally:
                    crash_transport_release.set()
                    server.shutdown()
                    server.server_close()
                    worker.join(timeout=10)

                print()
                print("5 - NATIVE DISK EVIDENCE")



                disk_check(
                    "Original upload files unchanged",
                    originals_snapshot()==originals_before
                )

                disk_check(
                    "Historical malformed fixture unchanged",
                    snapshot(D)==untouched_d
                )

                disk_check(
                    "Navigation does not request native original preview",

                    len(preview_trace)==0
                    and result.get("previewRequests")==[],
                    executed="previewRequests" in result
                )

                posts = [
                    x for x in trace
                    if x["method"]=="POST"
                ]

                disk_check(
                    "Browser saves confined to fictional sessions",

                    bool(posts) and all(
                        (
                            x["workspace_id"],
                            x["session_id"]
                        ) in allowed

                        for x in posts
                    ),executed=bool(posts)
                )

                disk_check(
                    "Native saves retain revision receipts",

                    bool(posts) and all(
                        x["status"]==200
                        and x["response"].get(
                            "previous_revision"
                        )==x["expected_revision"]
                        and bool(
                            x["response"].get("revision")
                        )

                        for x in posts
                    ),executed=bool(posts)
                )

                if MODE=="legacy":
                    external_ok = bool(
                        len(c3_external_trace)==2
                        and c3_external_trace[0]["status"]==200
                        and c3_external_trace[1]["status"]==409
                        and c3_external_trace[0]["response"].get("previous_revision")==c3_external_trace[0]["expected_revision"]
                        and c3_external_trace[0]["response"].get("revision")!=c3_external_trace[0]["expected_revision"]
                        and c3_external_trace[1]["expected_revision"]==c3_external_trace[0]["expected_revision"]
                        and c3_external_trace[1]["response"].get("detail",{}).get("current_revision")==c3_external_trace[0]["response"].get("revision")
                        and c3_external_trace[0]["before"]!=c3_external_trace[0]["after"]
                        and c3_external_trace[1]["before"]==c3_external_trace[0]["after"]==c3_external_trace[1]["after"]
                        and all(x["foreign_before"]==x["foreign_after"] for x in c3_external_trace)
                    )
                    disk_check(C3_DISK_NAMES[0],external_ok,executed=len(c3_external_trace)==2)
                    disk_check(C3_DISK_NAMES[1],bool(
                        external_ok and snapshot(A)==c3_external_trace[0]["after"]
                        and [snapshot(c) for c in (B,C,D)]==c3_external_trace[0]["foreign_before"]
                        and snapshot(C)==untouched_c and snapshot(D)==untouched_d
                        and result.get("requests")==[] and originals_snapshot()==originals_before
                        and result.get("crashDiagnostics",{}).get("c3ExternalRevision")==c3_external_trace[0]["response"].get("revision")
                    ),executed=bool(result.get("crashDiagnostics",{}).get("c3NativeReturnAndRetention")))



        finally:

            sys.modules.pop(module_name,None)

assert not isolated.exists()

print()
print("6 - FINAL APPLICATION PROTECTION")

verify_protected()

assert front.read_bytes()==front_raw
assert back.read_bytes()==back_raw
assert index.read_bytes()==index_raw

assert original_front_path.read_bytes()==original_front

assert front_candidate_path.read_bytes()==front_candidate

assert back_candidate_path.read_bytes()==back_candidate

print("[PASS] Installed application unchanged")
print("[PASS] Original pre-installation rollback backup preserved")
print("[PASS] Installed C3-R1 source preserved")
print("[PASS] Installed native backend preserved")
print("[PASS] Temporary native storage released")

























browser_checks=result.get("checks",[])

diagnostics=result.get("crashDiagnostics") or {}

process_verified=(
    crash_events.get("termination_executed") is True
    and crash_events.get("restart_executed") is True
    and crash_events.get("same_profile_reused") is True
    and crash_events.get("restart_report_received") is True
    and crash_events.get("first_pid")
        !=crash_events.get("restarted_pid")
    and crash_events.get(
        "termination_controller",{}
    ).get("actual_process_exit_verified") is True
    and crash_events["termination_controller"].get("job_active_processes_after")==0
    and crash_events["termination_controller"].get("forced_while_root_running") is True
    and crash_events.get("final_cleanup",{}).get("job_active_processes_after")==0
)

with guard:
    crash_events["interrupted_transport_requests"] = list(crash_transport_blocked)
    crash_events["controlled_precommit_interruption"] = True

native_unchanged=(
    all(item["native_dispatched"] is False
        for item in crash_events["interrupted_transport_requests"])
    and
    crash_events.get(
        "native_baseline_preserved_after_kill"
    ) is True
    and crash_events.get("native_posts_at_termination")
        ==crash_events.get("native_posts_after_termination")
        ==crash_events.get("native_posts_after_restart")
)

process_checks=[
    {
        "name":"H01 Actual isolated termination and restart",
        "status":"PASS" if process_verified else ("FAIL" if crash_events.get("termination_executed") else "NOT_RUN")
    },
    {
        "name":"H02 Native storage protected throughout recovery",
        "status":"PASS" if native_unchanged else ("FAIL" if crash_events.get("termination_executed") else "NOT_RUN")
    }
]

groups={
    "NATIVE_PREVIEW":native_preview_checks,
    "INTEGRATED_BROWSER":browser_checks,
    "DISK_PROTECTION":disk_checks,
    "PROCESS_EVIDENCE":process_checks
}

checks=[
    {"group":group,**item}
    for group,items in groups.items()
    for item in items
]

passed=sum(
    item["status"]=="PASS"
    for item in checks
)

failed=sum(
    item["status"]=="FAIL"
    for item in checks
)

complete=(
    len(native_preview_checks)==4
    and len(browser_checks)==EXPECTED_BROWSER
    and len(disk_checks)==(7 if MODE=="legacy" else 5)
    and len(process_checks)==2

    and identities({"checks":checks})==(c3_inventory(R6_RECORD) if MODE=="legacy" else expected_inventories(R6_RECORD)["no_legacy"])
)

qualified=(
    complete
    and passed==EXPECTED_TOTAL
    and failed==0
    and result.get("status")=="PASS"
    and not result.get("errors",[])
    and (MODE!="legacy" or all(diagnostics.get(key) is True for key in C3_DIAGNOSTICS))

    and all(
        diagnostics.get(key) is True
        for key in (
            "completeCheckpointRecovered",
            "startupDiscoveryVerified",
            "editorReconstructionVerified",
            "nativeReturnVerified",
            "checkpointRetainedAfterReview"
        ) + ((
            "changedLegacyCacheRejected",
            "divergentLegacyHandoffVerified",
            "competingWritersVerified",
            "emptyRecoveryVerified",
            "storageFailureVerified",
            "coalescedCheckpointWritesVerified"
        ) if MODE == "legacy" else ("noLegacyRecoveryVerified",))
    )
)

verify_protected()

assert front.read_bytes()==front_raw
assert back.read_bytes()==back_raw
assert index.read_bytes()==index_raw
assert docinfo_path.read_bytes()==docinfo_baseline

assert sha(
    front_candidate_path.read_bytes()
)==NEW_C3_HASH

for evidence_path, expected_hash in EVIDENCE_PINS.items():
    assert digest(evidence_path) == expected_hash, evidence_path

report=MODE_REPORT

record={

    "phase":"12.11C3-R4-ISOLATED",
    "mode":MODE,
    "installed_frontend_sha256":sha(front_raw),
    "tested_candidate_sha256":sha(front_candidate),
    "installed_backend_sha256":sha(back_raw),
    "r7_qualification_sha256":R7_HASH,

    "status":(
        ("PASS_C3_R4_INSTALLED_ISOLATED" if MODE=="legacy" else "PASS_C3_R4_NO_LEGACY_REGRESSION")
        if qualified else
        "C3_R4_ISOLATED_REVIEW_REQUIRED"
    ),

    "candidate_path":str(front_candidate_path),
    "candidate_sha256":sha(front_candidate),

    "previous_integration_qualification":
        'PHASE12_11C2B_R4_R5A_INTEGRATION_20261217_025159_431130.json',

    "previous_integration_qualification_sha256":
        '19000c945881b4b01681666788a4b95cb2e7d4224f9f862d0e453efea1743803',

    "source_scan":'PHASE12_C2B_R5B_ACTUAL_SOURCE_SCAN_20261217_141116_8560437.txt',
    "source_scan_sha256":'f4a848409a76b17b785bfa272fb58e7e58b552b86a83b488e6f48832df4526e7',
    "correction_of":'PHASE12_11C2B_R5B_RECONSTRUCTION_20261217_030152_406149.json',
    "expected_checks":EXPECTED_TOTAL,

    "previous_r5b_qualification":
        'PHASE12_11C2B_R5B_R4_CORRECTION_20261217_201526_087609.json',

    "controlled_legacy_fixture_used":MODE == "legacy",
    "original_missing_legacy_fixture_used":MODE == "no_legacy",

    "additional_regression_qualified":qualified,

    "application_candidate_changed":False,

    "checks_executed":sum(x["status"]!="NOT_RUN" for x in checks),
    "checks_observed":len(checks),
    "checks_passed":passed,
    "checks_failed":failed,
    "checks":checks,

    "browser_result":result,
    "startup_evidence":{"boot_events":boot_events,"http_events":http_events,
        "check_progress":check_progress,"launch_attempts":launch_attempts,
        "browser_log_path":str(log),"browser_log_sha256":digest(log),"browser_log_tail":browser_log,
        "served_javascript":syntax_artifacts},
    "process_evidence":crash_events,
    "c3_independent_native_writer_evidence":c3_external_trace,
    "qualification_complete":complete,

    "actual_crash_checkpoint_recovery_qualified":
        qualified,

    "scoped_checkpoint_selection_qualified":
        qualified,

    "complete_editor_reconstruction_qualified":
        qualified,

    "read_only_recovery_boundary_qualified":
        qualified,

    "native_working_state_return_qualified":
        qualified,

    "checkpoint_preservation_after_review_qualified":
        qualified,

    "recovered_snapshot_save_resolution_qualified":
        False,

    "lost_acknowledgement_resolution_qualified":
        False,

    "candidate_installed":True,
    "protected_files":protected,

    "accepted_checks":1283,
    "accepted_certification_checks_added":0,

    "application_files_modified":0,
    "customer_data_modified":False,

    "phase12_11C_integration_gate_passed":False,
    "phase12_11_integration_gate_passed":False,
    "production_activation":False

}

with report.open("x",encoding="utf-8") as handle:

    json.dump(
        record,
        handle,
        indent=2,
        ensure_ascii=True
    )

assert load(report)==record

print("="*72)
print("C3 INSTALLED-SOURCE QUALIFICATION")
print("="*72)

for group,items in groups.items():

    print(
        group+":",
        sum(x["status"]=="PASS" for x in items),
        "/",len(items)
    )

for item in checks:

    if item["status"]!="PASS":

        print("["+item["status"]+"]",item)

print("Checks executed:",record["checks_executed"])
print("Checks passed:",passed,"/",EXPECTED_TOTAL)
print("Checks failed:",failed)
print("Checks not reached:",EXPECTED_TOTAL-record["checks_executed"])
print("Qualification complete:",complete)

print("Application files modified: 0")
print("Prior accepted successful checks: 1283")

print("RESTORATION AND HANDOFF DIAGNOSTICS:")

print(json.dumps(
    diagnostics,
    indent=2,
    ensure_ascii=True
))

if not qualified:
    print("BROWSER STARTUP SUMMARY:",json.dumps({"boot_events":boot_events,"launch_attempts":launch_attempts,
          "http_events":http_events[-25:],"browser_log_tail":browser_log},ensure_ascii=True),flush=True)
print("BROWSER LOG:",log)
print("STATUS:",record["status"])
print("REPORT:",report)

if qualified:

    print("ISOLATED RECERTIFICATION: PASS")

else:

    print("ISOLATED RECERTIFICATION: REVIEW REQUIRED")

print("PRODUCTION ACTIVATION: NO-GO")
print("="*72)


if not qualified:
    raise SystemExit(1)

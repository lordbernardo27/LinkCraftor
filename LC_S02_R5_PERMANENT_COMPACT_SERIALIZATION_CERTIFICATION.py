"""Install exact qualified S02 compact codec; verify in a fresh process; rollback on failure."""
import hashlib, io, json, os, runpy, subprocess, sys, traceback, types, zipfile
from datetime import datetime
from pathlib import Path

ROOT=Path.cwd().resolve()
HOME=Path.home()
R2="LC_S02_R2_PERMANENT_INTEGRATION_CERTIFICATION.py"
R2_HASH="f5d4132355ad1923f10ecef25c9b3dbc934e88d0d0081825bf51572eaf00ed8b"
R4="LC_S02_R4_COMPACT_SERIALIZATION_QUALIFICATION.py"
R4_HASH="d88ed3c2051d9b0f7b441c9d878798b8677ea06d865036b4060b1b007e916b58"
R4_ZIP="S02_R4_COMPACT_SERIALIZATION_EVIDENCE_20261222_224817_240791.zip"
R4_ZIP_HASH="c673c85d78681cca75790e2a74de2e3e3ebdd15090e0bff31e91aeb5c318c53a"
TARGET="backend/server/semantic_intelligence/phrase_neighborhood_intelligence_v1.py"
OLD="97bacd62ae50b2f7337fc142a54dcf2b3dc6631207c284c31fc8ff8cf35b01f7"
NEW="79200b62f60f50ab25907c5a55e22f98e94753daecc4786ab99dcd89e76f0947"

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def enc(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def say(s):print(s,flush=True)
def new_file(path,data):
    with path.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())

def authority():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project virtual environment with -B required")
    pin(ROOT/R2,R2_HASH);pin(ROOT/R4,R4_HASH)
    r2=runpy.run_path(str(ROOT/R2));r4=runpy.run_path(str(ROOT/R4))
    pin(ROOT/r4["R3"],r4["R3_HASH"]);r3=runpy.run_path(str(ROOT/r4["R3"]))
    baseline=json.loads(pin(HOME/r4["R3_REPORT"],r4["R3_REPORT_HASH"]))
    need(baseline["status"]=="S02_RESOURCE_BASELINE_RECORDED" and baseline["functional_replay_passed"]==36 and baseline["stress_cases_passed"]==5 and baseline["protected_inputs_preserved"],"R3 authority")
    cert=json.loads(pin(HOME/r3["S02_REPORT"],r3["S02_HASH"]))
    need(cert["status"]=="S02_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and cert["total_runs"]==36 and cert["negative_and_selection_controls"]==7 and cert["installed"] is True and cert["protected_inputs_preserved"] and cert["reader_certification_preserved"] and not cert["errors"],"R2 authority")
    need(cert["installed_fingerprints"][TARGET]==OLD and r3["TARGET"]==TARGET and r3["TARGET_HASH"]==OLD and r4["NEW"]==NEW,"Target lineage")
    with zipfile.ZipFile(io.BytesIO(pin(HOME/R4_ZIP,R4_ZIP_HASH))) as z:
        need(z.testzip() is None and sorted(z.namelist())==["candidate.py","candidate_report.json"],"R4 inventory")
        data=z.read("candidate.py");approved=json.loads(z.read("candidate_report.json"))
    need(sha(data)==NEW and approved["candidate_sha256"]==NEW and approved["original_sha256"]==OLD and approved["r3_authority_sha256"]==r4["R3_REPORT_HASH"],"R4 candidate lineage")
    need(approved["status"]=="S02_R4_COMPACT_SERIALIZATION_CANDIDATE_PASSED" and approved["canonical_replay_runs"]==36 and approved["stress_runs"]==5 and approved["controls"]==8 and approved["protected_inputs_preserved"] is True and approved["application_patches"]==0 and approved["production_activation"]=="NO-GO","R4 qualification authority")
    compile(data,TARGET,"exec")
    return r2,r4,r3,baseline,cert,data,approved

def prepare(installed):
    r2,r4,r3,baseline,cert,data,approved=authority()
    expected=NEW if installed else OLD
    target=ROOT/TARGET
    pin(target,expected)
    pin(ROOT/r2["S01_SCRIPT"],r2["S01_SCRIPT_HASH"])
    s01=runpy.run_path(str(ROOT/r2["S01_SCRIPT"]))
    need(s01["PHRASE"]==TARGET and s01["PHRASE_HASH"]==r2["OLD"],"Historical S01 consumer guard")
    # Reconcile historical S01 consumer hash in memory; never edit its source.
    s01["prepare"].__globals__["PHRASE_HASH"]=expected
    _,f76,q,d3,fixed,docs,vocab,models,reader=s01["prepare"](True)
    for relative,h in cert["installed_fingerprints"].items():
        p=ROOT/relative;h=expected if relative==TARGET else h
        need(p not in fixed or fixed[p]==h,"Conflicting source authority: "+relative)
        fixed[p]=h
    fixed.update({ROOT/R2:R2_HASH,ROOT/R4:R4_HASH,ROOT/r4["R3"]:r4["R3_HASH"],
      HOME/r4["R3_REPORT"]:r4["R3_REPORT_HASH"],HOME/R4_ZIP:R4_ZIP_HASH,
      HOME/r3["S02_REPORT"]:r3["S02_HASH"],HOME/r3["S01_REPORT"]:r3["S01_HASH"],
      HOME/r3["S02_ZIP"]:r3["S02_ZIP_HASH"],HOME/r3["S01_ZIP"]:r3["S01_ZIP_HASH"],
      ROOT/r2["TOPIC"]:r2["TOPIC_HASH"],ROOT/r2["S01_SCRIPT"]:r2["S01_SCRIPT_HASH"]})
    def verify():
        for p,h in fixed.items():pin(p,h)
        models()
        need({p.name for p in s01["VOCAB"].glob("*.json")}==set(vocab),"Vocabulary inventory changed")
    verify()
    return r2,r4,r3,baseline,cert,data,approved,fixed,verify

def compare(result,approved):
    for key in ("canonical_replay_runs","stress_runs","controls","run_details","stress_details"):
        need(enc(result[key])==enc(approved[key]),"Installed R4 replay drift: "+key)
    def stable(resources):
        return [(r["case"],r["legacy"]["json_bytes"],r["compact"]["json_bytes"],r["size_reduction_fraction"]) for r in resources]
    need(stable(result["resource_comparisons"])==stable(approved["resource_comparisons"]),"Resource size drift")
    # Timing and memory peaks are measured anew, not required to be byte-identical.
    need(len(result["resource_comparisons"])==2,"Incomplete resource replay")

def backup_manifest():
    return {"project_root":str(ROOT),"target":TARGET,"original_sha256":OLD,"candidate_sha256":NEW,"candidate_evidence_sha256":R4_ZIP_HASH}

def qualify(out,backup):
    r2,r4,r3,baseline,cert,data,approved,fixed,verify=prepare(True)
    old=pin(backup/Path(TARGET).name,OLD)
    need(json.loads((backup/"backup_manifest.json").read_bytes())==backup_manifest(),"Backup manifest mismatch")
    need(r4["candidate_bytes"](old)==data,"Installed candidate differs from qualified append")
    target=ROOT/TARGET
    # Execute verified installed source bytes in this new interpreter, not the archive candidate.
    installed=pin(target,NEW)
    mod=r4["module"](installed,target)
    need(Path(mod.__file__).resolve()==target.resolve(),"Installed source path mismatch")
    topic=runpy.run_path(str(ROOT/r2["TOPIC"]))["run_topic_intent_intelligence_v1"]
    say("PASS | fresh interpreter loaded exact installed S02 source and pinned S03")
    with zipfile.ZipFile(io.BytesIO(pin(HOME/r3["S01_ZIP"],r3["S01_ZIP_HASH"]))) as a,zipfile.ZipFile(io.BytesIO(pin(HOME/r3["S02_ZIP"],r3["S02_ZIP_HASH"]))) as b:
        need(a.testzip() is None and b.testzip() is None,"Pinned replay archive integrity")
        rows,stress,rejected,n,resources=r4["exercise"](mod,topic,r3,cert,baseline,a,b)
    result={"status":"S02_R5_INSTALLED_COMPACT_SERIALIZATION_PASSED",
       "canonical_replay_runs":len(rows)+rejected,"stress_runs":len(stress),"controls":n,
       "run_details":rows,"stress_details":stress,"resource_comparisons":resources,
       "candidate_sha256":NEW,"original_sha256":OLD,"accepted_r4_evidence_sha256":R4_ZIP_HASH}
    compare(result,approved);verify();new_file(out,enc(result))
    say("PASS | exact canonical graphs, compact sizes, controls and S03 handoff preserved")
    return 0

def main():
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    target=ROOT/TARGET
    need(target.is_file() and target.resolve()==target and not target.is_symlink(),"Unsafe target path")
    backup=HOME/("S02_R5_BACKUP_"+stamp)
    out=HOME/("S02_R5_INSTALLED_REPLAY_"+stamp+".json")
    report=HOME/("S02_R5_PERMANENT_COMPACT_SERIALIZATION_CERTIFICATION_"+stamp+".json")
    lock=HOME/".LinkCraftor_S02_R5_install.lock"
    new_file(lock,str(ROOT).encode())
    changed=False;rollback=False;err=None;r2=None
    try:
        r2,r4,r3,baseline,cert,data,approved,fixed,verify=prepare(False)
        old=pin(target,OLD)
        need(r4["candidate_bytes"](old)==data,"Candidate reconstruction mismatch")
        backup.mkdir(exist_ok=False)
        recovery=backup/target.name
        new_file(recovery,old);pin(recovery,OLD)
        new_file(backup/"backup_manifest.json",enc(backup_manifest()))
        say("PASS | verified recovery backup: "+str(backup))
        pin(target,OLD);changed=True;r2["atomic_replace"](target,data);pin(target,NEW)
        say("PASS | installed exact accepted compact serialization candidate")
        cache=backup/"isolated_pycache";cache.mkdir()
        env=os.environ.copy();env["PYTHONPYCACHEPREFIX"]=str(cache)
        proc=subprocess.run([sys.executable,"-B","-u",str(Path(__file__).resolve()),"--qualify-installed",str(out),str(backup)],cwd=str(ROOT),env=env)
        need(proc.returncode==0 and out.is_file(),"Fresh installed qualification failed")
        result=json.loads(out.read_bytes())
        need(result["status"]=="S02_R5_INSTALLED_COMPACT_SERIALIZATION_PASSED" and result["candidate_sha256"]==NEW and result["accepted_r4_evidence_sha256"]==R4_ZIP_HASH,"Installed report authority")
        compare(result,approved)
        fixed[target]=NEW;verify();pin(recovery,OLD)
        final={**result,"status":"S02_R5_PERMANENT_COMPACT_SERIALIZATION_CERTIFICATION_PASSED",
          "installed_fingerprints":{**cert["installed_fingerprints"],TARGET:NEW},
          "s02_r2_authority_sha256":r3["S02_HASH"],"reader_certification_preserved":True,
          "s01_certification_preserved":True,"s02_canonical_contract_preserved":True,
          "protected_inputs_preserved":True,"application_patches":1,"installed":True,
          "rollback_completed":False,"backup_directory":str(backup),"installed_replay":str(out),
          "installed_replay_sha256":sha(out.read_bytes()),"production_activation":"NO-GO","errors":[],
          "persistence_integration":"NOT_ACTIVATED; opt-in codec only",
          "certification_scope":"36 archived-input replays, 5 stress cases, 8 controls; no concurrency or production persistence qualification"}
        new_file(report,enc(final))
    except BaseException as ex:
        err=repr(ex);traceback.print_exc()
        if changed:
            try:
                current=sha(target.read_bytes())
                if current==NEW:r2["atomic_replace"](target,pin(backup/target.name,OLD));pin(target,OLD);rollback=True
                elif current==OLD:rollback=True
                else:raise RuntimeError("Unexpected target change; preserve verified backup and inspect manually")
            except BaseException as rb:err+="; ROLLBACK REVIEW: "+repr(rb);traceback.print_exc()
        if not report.exists():new_file(report,enc({"status":"S02_R5_REVIEW_REQUIRED","errors":[err],"application_patch_attempted":changed,"rollback_completed":rollback,"backup_directory":str(backup),"production_activation":"NO-GO"}))
    finally:lock.unlink()
    if err is None:
        say("STATUS: S02_R5_PERMANENT_COMPACT_SERIALIZATION_CERTIFICATION_PASSED")
        say("REPLAY: 36/36 | STRESS: 5/5 | CONTROLS: 8/8")
        say("READER AND S01 PRESERVED: YES | APPLICATION PATCHES: 1")
        say("COMPACT PERSISTENCE: NOT ACTIVATED (OPT-IN CODEC)")
    else:
        say("STATUS: S02_R5_REVIEW_REQUIRED");say("ROLLBACK COMPLETED: "+str(rollback))
    say("REPORT: "+str(report));say("REPORT SHA256: "+sha(report.read_bytes()));say("PRODUCTION ACTIVATION: NO-GO")
    return 0 if err is None else 1

if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="--qualify-installed":
        out=Path(sys.argv[2]).resolve();backup=Path(sys.argv[3]).resolve()
        need(out.parent==HOME and out.name.startswith("S02_R5_INSTALLED_REPLAY_") and out.suffix==".json" and backup.parent==HOME and backup.name.startswith("S02_R5_BACKUP_"),"Unexpected qualification paths")
        sys.exit(qualify(out,backup))
    need(len(sys.argv)==1,"Unexpected invocation");sys.exit(main())

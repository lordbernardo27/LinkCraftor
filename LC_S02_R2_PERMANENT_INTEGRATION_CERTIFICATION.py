"""Install only the verified S02 R1 candidate, replay its exact qualification, rollback on failure."""
import os,sys,hashlib,json,zipfile,io,runpy,subprocess,tempfile,shutil,traceback
from datetime import datetime
from pathlib import Path
ROOT=Path.cwd().resolve(); HOME=Path.home()
TARGET="backend/server/semantic_intelligence/phrase_neighborhood_intelligence_v1.py"
OLD="da4333834e5bb51b11f1c3a100ef2fe13e5b1ce6e2236b33ba2a59bdb5aac467"
NEW="97bacd62ae50b2f7337fc142a54dcf2b3dc6631207c284c31fc8ff8cf35b01f7"
R1_SCRIPT="LC_S02_R1_CANDIDATE_QUALIFICATION.py"
R1_SCRIPT_HASH="1a964b0028a6701700c9066eca9689ac235b8ddb099da7c6b6f57994981129c1"
R1_ZIP="S02_R1_CANDIDATE_EVIDENCE_20261222_160158_036342.zip"
R1_HASH="5482169d56fde82e9a42556d1063f84021ba8ce0bbf175bda320d819b9f7b62d"
S01_SCRIPT="LC_S01_R2_PERMANENT_INTEGRATION_CERTIFICATION.py"
S01_SCRIPT_HASH="2b0f256811b75a6ba765c89a98c82ecaee7a818457d4603f91503ecf059fc32d"
S01_CERT="S01_R2_PERMANENT_INTEGRATION_CERTIFICATION_20261222_111100_486501.json"
S01_CERT_HASH="fd3ea3e7b1599b7ed86ca55151a3bd61b5775519204b4e3c56f23d921d912301"
S01_EVIDENCE="S01_R2_INSTALLED_REGRESSION_EVIDENCE_20261222_111100_486501.zip"
S01_EVIDENCE_HASH="ca5a877510531bd9533d04e3d19b71fe7e5ee86049ca77b3b879fc446c7ff381"
TOPIC="backend/server/semantic_intelligence/topic_intent_intelligence_v1.py"
TOPIC_HASH="456f5802fab20aaca5e77cc8f91b1afa3ed054e264056e62fc7d535589cae51a"

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(data): return hashlib.sha256(data).hexdigest()
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    data=p.read_bytes();need(sha(data)==h,"Fingerprint mismatch: "+str(p));return data
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def say(x):print(x,flush=True)
def write_new(p,b):
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
def atomic_replace(p,b):
    fd,tmp=tempfile.mkstemp(prefix=".s02_",suffix=".tmp",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
        shutil.copymode(p,tmp);os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def validate_approved(z):
    need(z.testzip() is None,"S02 approved archive integrity")
    r=json.loads(z.read("candidate_report.json"));candidate=z.read("candidate.py")
    need(r["status"]=="S02_R1_CANDIDATE_QUALIFICATION_PASSED" and r["total_runs"]==36 and len(r["runs"])==36 and r["negative_and_selection_controls"]==7 and r["protected_inputs_preserved"] is True and r["application_patches"]==0 and r["production_activation"]=="NO-GO","Approved R1 report authority")
    need(r["candidate_sha256"]==NEW==sha(candidate) and r["original_sha256"]==OLD and r["s01_authority_sha256"]==S01_CERT_HASH and r["s03_source_sha256"]==TOPIC_HASH,"Approved source identities")
    names=set();expected_files={"candidate.py","candidate_report.json"};positive=0
    for row in r["runs"]:
        key=(row["case"],row["mode"]);need(key not in names and key[1] in {"original_vocabulary","no_vocabulary"},"Duplicate or invalid run");names.add(key)
        if row["status"]=="PASS":
            need(row["new_duplicate_ids"]==0 and row["s03_compatibility"] is True,"R1 graph or S03 result")
            name=key[0]+"/"+key[1]+".json";expected_files.add(name);out=json.loads(z.read(name))
            need(out["semantic_object_count"]==row["full_objects"] and out["neighborhood_count"]==row["new_neighborhoods"] and out["truncated_neighborhood_count"]==0,"R1 output counts")
            positive+=1
        else:need(row["status"]=="PASS_EXPECTED_NO_HANDOFF" and key[0]=="insufficient","Unexpected R1 status")
    need(positive==34 and len({x[0] for x in names})==18 and len(z.namelist())==len(expected_files) and set(z.namelist())==expected_files,"R1 inventory")
    compile(candidate,TARGET,"exec")
    return candidate,r

def prepare(installed):
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project virtual environment with -B required")
    pin(ROOT/R1_SCRIPT,R1_SCRIPT_HASH);pin(ROOT/S01_SCRIPT,S01_SCRIPT_HASH)
    with zipfile.ZipFile(io.BytesIO(pin(HOME/R1_ZIP,R1_HASH))) as z:candidate,approved=validate_approved(z)
    cert=json.loads(pin(HOME/S01_CERT,S01_CERT_HASH))
    need(cert["status"]=="S01_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and cert["runs"]==36 and not cert["errors"] and cert["reader_certification_preserved"] is True and cert["installed_evidence_sha256"]==S01_EVIDENCE_HASH and cert["phrase_consumer_fingerprint"]==OLD,"S01 certification authority")
    harness=runpy.run_path(str(ROOT/R1_SCRIPT));s01=runpy.run_path(str(ROOT/S01_SCRIPT))
    # Only change the historical S01 guard's expected S02 fingerprint in memory,
    # after independently verifying the exact accepted S02 bytes. All other guards remain.
    need(s01["PHRASE"]==TARGET and s01["PHRASE_HASH"]==OLD,"Historical S01 consumer binding")
    expected=NEW if installed else OLD
    pin(ROOT/TARGET,expected)
    s01["prepare"].__globals__["PHRASE_HASH"]=expected
    _,f76,q,d3,fixed,docs,ve,verify_models,reader_report=s01["prepare"](True)
    need(fixed[ROOT/TARGET]==expected,"Historical guard reconciliation")
    fixed.update({ROOT/R1_SCRIPT:R1_SCRIPT_HASH,ROOT/S01_SCRIPT:S01_SCRIPT_HASH,HOME/R1_ZIP:R1_HASH,HOME/S01_CERT:S01_CERT_HASH,HOME/S01_EVIDENCE:S01_EVIDENCE_HASH,ROOT/TOPIC:TOPIC_HASH})
    for p,h in fixed.items():f76["pinned"](p,h)
    return candidate,approved,cert,harness,s01,f76,q,d3,fixed,ve,verify_models

def compare_runs(rows,artifacts,approved,z):
    omit=lambda row:{k:v for k,v in row.items() if k!="candidate_seconds"}
    need(enc([omit(x) for x in rows])==enc([omit(x) for x in approved["runs"]]),"Installed run metrics differ from approved R1")
    expected={x for x in z.namelist() if x not in {"candidate.py","candidate_report.json"}}
    need(set(artifacts)==expected,"Installed output inventory mismatch")
    for name,data in artifacts.items():
        need(data==z.read(name),"Installed graph differs from approved R1: "+name)

def qualify(out,backup):
    candidate,approved,cert,harness,s01,f76,q,d3,fixed,ve,verify_models=prepare(True)
    old_bytes=pin(backup/Path(TARGET).name,OLD)
    manifest=json.loads((backup/"backup_manifest.json").read_bytes())
    need(manifest=={"project_root":str(ROOT),"target":TARGET,"original_sha256":OLD,"candidate_sha256":NEW,"candidate_evidence_sha256":R1_HASH},"Backup manifest mismatch")
    f76["readonly_guard"]()
    get=q["imports"](d3);new=get(TARGET);entity=get(q["E"]);topic=get(TOPIC)
    need(Path(new.__file__).resolve()==(ROOT/TARGET).resolve(),"Wrong installed module")
    pin(Path(new.__file__),NEW)
    old=harness["module"](old_bytes,backup/Path(TARGET).name,"s02_verified_original")
    say("PASS | fresh import of installed S02 and verified original backup")
    absent=HOME/("S02_EMPTY_VOCAB_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    need(not absent.exists(),"Vocabulary path exists")
    vocab=entity.SEMANTIC_VOCAB_ROOT
    with zipfile.ZipFile(io.BytesIO(pin(HOME/S01_EVIDENCE,S01_EVIDENCE_HASH))) as z,zipfile.ZipFile(io.BytesIO(pin(HOME/s01["R1_ZIP"],s01["R1_HASH"]))) as previous,zipfile.ZipFile(io.BytesIO(pin(HOME/R1_ZIP,R1_HASH))) as accepted:
        need(z.testzip() is None and previous.testzip() is None,"S01 archive integrity")
        source_report=json.loads(z.read("installed_regression_report.json"))
        need(source_report["cases"]==cert["cases"] and source_report["status"]=="S01_INSTALLED_REGRESSION_PASSED","S01 report reconciliation")
        rows,artifacts,n=harness["exercise"](old,new,topic,entity,z,source_report,vocab,absent,previous)
        compare_runs(rows,artifacts,approved,accepted)
    for p,h in fixed.items():f76["pinned"](p,h)
    verify_models()
    need(not absent.exists() and entity.SEMANTIC_VOCAB_ROOT==vocab and {p.name for p in vocab.glob("*.json")}==set(ve),"Vocabulary state changed")
    result={"status":"S02_INSTALLED_REGRESSION_PASSED","runs":rows,"total_runs":len(rows),"negative_and_selection_controls":n,"candidate_sha256":NEW,"original_sha256":OLD,"s01_authority_sha256":S01_CERT_HASH,"accepted_candidate_report":R1_ZIP,"accepted_candidate_report_sha256":R1_HASH,"s03_source_sha256":TOPIC_HASH,"installed_fingerprints":{**cert["installed_fingerprints"],TARGET:NEW,TOPIC:TOPIC_HASH},"s01_certification_preserved":True,"reader_certification_preserved":True,"protected_inputs_preserved":True,"application_patches":1,"production_activation":"NO-GO","installed":True,"errors":[]}
    artifacts["candidate.py"]=candidate;artifacts["installed_regression_report.json"]=enc(result)
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for k,v in artifacts.items():z.writestr(k,v)
    with zipfile.ZipFile(out) as z:
        need(z.testzip() is None and set(z.namelist())==set(artifacts) and all(z.read(k)==v for k,v in artifacts.items()),"Installed archive readback")
    say("PASS | 36 installed runs and 7 controls; graph bytes exactly match approved R1")
    return 0

def main():
    target=ROOT/TARGET
    need(target.resolve()==target and target.is_file() and not target.is_symlink(),"Unsafe target path")
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup=HOME/("S02_R2_BACKUP_"+stamp)
    out=HOME/("S02_R2_INSTALLED_REGRESSION_EVIDENCE_"+stamp+".zip")
    report=HOME/("S02_R2_PERMANENT_INTEGRATION_CERTIFICATION_"+stamp+".json")
    lock=HOME/".LinkCraftor_S02_R2_install.lock"
    write_new(lock,str(ROOT).encode())
    changed=False;rollback=False;err=None
    try:
        candidate,approved,cert,harness,s01,f76,q,d3,fixed,ve,verify_models=prepare(False)
        old=pin(target,OLD)
        backup.mkdir(exist_ok=False);recovery=backup/target.name
        write_new(recovery,old);pin(recovery,OLD)
        write_new(backup/"backup_manifest.json",enc({"project_root":str(ROOT),"target":TARGET,"original_sha256":OLD,"candidate_sha256":NEW,"candidate_evidence_sha256":R1_HASH}))
        say("PASS | verified recovery backup: "+str(backup))
        pin(target,OLD);changed=True;atomic_replace(target,candidate);pin(target,NEW)
        say("PASS | installed exact accepted S02 candidate")
        cache=backup/"isolated_pycache";cache.mkdir();env=os.environ.copy();env["PYTHONPYCACHEPREFIX"]=str(cache)
        child=subprocess.run([sys.executable,"-B","-u",str(Path(__file__).resolve()),"--qualify-installed",str(out),str(backup)],cwd=str(ROOT),env=env)
        need(child.returncode==0 and out.is_file(),"Installed regression subprocess failed")
        with zipfile.ZipFile(out) as z,zipfile.ZipFile(io.BytesIO(pin(HOME/R1_ZIP,R1_HASH))) as accepted:
            need(z.testzip() is None,"Installed archive integrity")
            result=json.loads(z.read("installed_regression_report.json"))
            need(result["status"]=="S02_INSTALLED_REGRESSION_PASSED" and result["total_runs"]==36 and result["negative_and_selection_controls"]==7 and not result["errors"] and sha(z.read("candidate.py"))==NEW,"Installed qualification result")
            artifacts={k:z.read(k) for k in z.namelist() if k not in {"candidate.py","installed_regression_report.json"}}
            compare_runs(result["runs"],artifacts,approved,accepted)
        fixed[target]=NEW
        for p,h in fixed.items():f76["pinned"](p,h)
        verify_models();need({p.name for p in s01["VOCAB"].glob("*.json")}==set(ve),"Vocabulary inventory changed");pin(recovery,OLD)
        final={**result,"status":"S02_PERMANENT_INTEGRATION_CERTIFICATION_PASSED","intelligence_certified":True,"certification_scope":"18 cases / 36 evidence replay runs and 7 controls; exact graph regression, not universal accuracy or large-scale performance certification","backup_directory":str(backup),"rollback_completed":False,"installed_evidence":str(out),"installed_evidence_sha256":sha(out.read_bytes())}
        write_new(report,enc(final))
    except BaseException as ex:
        err=repr(ex);traceback.print_exc()
        if changed:
            try:
                current=sha(target.read_bytes())
                if current==NEW:
                    atomic_replace(target,pin(backup/target.name,OLD));pin(target,OLD);rollback=True
                elif current==OLD:rollback=True
                else:raise RuntimeError("Unexpected third-party target change; preserve verified backup and inspect manually.")
            except BaseException as rb:err+="; ROLLBACK REVIEW: "+repr(rb);traceback.print_exc()
        if not report.exists():write_new(report,enc({"status":"S02_PERMANENT_INTEGRATION_REVIEW_REQUIRED","errors":[err],"rollback_completed":rollback,"backup_directory":str(backup),"application_patch_attempted":changed,"production_activation":"NO-GO"}))
    finally:lock.unlink()
    if err is None:
        say("\nSTATUS: S02_PERMANENT_INTEGRATION_CERTIFICATION_PASSED")
        say("INSTALLED RUNS: 36/36 | CONTROLS: 7/7 | S01 AND READER PRESERVED: YES")
        say("EVIDENCE: "+str(out));say("EVIDENCE SHA256: "+sha(out.read_bytes()))
        say("APPLICATION PATCHES: 1")
    else:
        say("\nSTATUS: S02_PERMANENT_INTEGRATION_REVIEW_REQUIRED");say("ROLLBACK COMPLETED: "+str(rollback))
    say("REPORT: "+str(report));say("REPORT SHA256: "+sha(report.read_bytes()));say("PRODUCTION ACTIVATION: NO-GO")
    return 0 if err is None else 1

if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="--qualify-installed":
        out=Path(sys.argv[2]).resolve();backup=Path(sys.argv[3]).resolve()
        need(out.parent==HOME and out.name.startswith("S02_R2_INSTALLED_REGRESSION_EVIDENCE_") and out.suffix==".zip" and backup.parent==HOME and backup.name.startswith("S02_R2_BACKUP_"),"Unexpected qualification paths")
        sys.exit(qualify(out,backup))
    need(len(sys.argv)==1,"Unexpected invocation");sys.exit(main())

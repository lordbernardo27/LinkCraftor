"""Install only the accepted S03 candidate; fresh process regression and rollback."""
import hashlib, io, json, os, runpy, subprocess, sys, traceback, zipfile
from datetime import datetime
from pathlib import Path

ROOT=Path.cwd().resolve()
HOME=Path.home().resolve()
R1="LC_S03_R1_EVIDENCE_DRIVEN_CANDIDATE_QUALIFICATION.py"
R1_HASH="c2194b48483a31a4b51b877ba772545b95722df9de8670e9a3fe870bf8153e9b"
R1_ZIP="S03_R1_CANDIDATE_EVIDENCE_20261224_004655_196942.zip"
R1_ZIP_HASH="3296a676b1f1b77f1b236003030d7a0fe9d98517dac49b2d6cdeb9dda94f4fde"
TARGET="backend/server/semantic_intelligence/topic_intent_intelligence_v1.py"
OLD="456f5802fab20aaca5e77cc8f91b1afa3ed054e264056e62fc7d535589cae51a"
NEW="31590df73874b44bf9fc0840c90906aba801e43d5012a4904e2848be0dcf7d48"

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def say(s):print(s,flush=True)
def new_file(p,b):
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())

def authority():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    pin(ROOT/R1,R1_HASH);r1=runpy.run_path(str(ROOT/R1))
    pin(ROOT/r1["BASE"],r1["BASE_HASH"]);base=runpy.run_path(str(ROOT/r1["BASE"]))
    need(base["S03"]==TARGET and base["S03_HASH"]==OLD and r1["CANDIDATE_HASH"]==NEW,"S03 lineage")
    pin(ROOT/base["R5"],base["R5_HASH"]);r5=runpy.run_path(str(ROOT/base["R5"]))
    cert=json.loads(pin(HOME/base["R5_REPORT"],base["R5_REPORT_HASH"]))
    need(cert["status"]=="S02_R5_PERMANENT_COMPACT_SERIALIZATION_CERTIFICATION_PASSED" and cert["installed"] is True and cert["protected_inputs_preserved"] is True and not cert["errors"],"S02 R5 authority")
    return r1,base,r5,cert

def approved_archive(z,r1,base):
    need(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()),"Approved archive integrity")
    r=json.loads(z.read("candidate_report.json"));data=z.read("candidate.py")
    need(r["status"]=="S03_R1_CANDIDATE_QUALIFICATION_PASSED" and not r["errors"] and r["protected_inputs_preserved"] is True and r["application_patches"]==0 and r["production_activation"]=="NO-GO","R1 qualification authority")
    need(sha(data)==NEW==r["candidate_sha256"] and data==r1["candidate"]() and r["original_sha256"]==OLD and r["baseline_evidence_sha256"]==r1["BASE_ZIP_HASH"] and r["s02_r5_report_sha256"]==base["R5_REPORT_HASH"],"R1 source lineage")
    need(len(r["runs"])==34 and all(x["s04_intake_accepted"] is True for x in r["runs"]), "R1 replay authority")
    need(set(r["upstream_exclusions"])=={"insufficient/original_vocabulary.json","insufficient/no_vocabulary.json"} and len(r["upstream_exclusions"])==2,"Exclusions authority")
    need(len(r["controls"])==10 and len({x["control"] for x in r["controls"]})==10 and all(x["rejected"] for x in r["controls"]),"Controls authority")
    need(len(r["probes"])==10 and len({x["case"] for x in r["probes"]})==10 and all(x["matches_expected"] for x in r["probes"]),"Probes authority")
    need(len(r["native_fixtures"])==6 and {x["case"] for x in r["native_fixtures"]}=={"command","comparison","mention","neutral","measurement","risk"} and all(x["matches"] and x["expected"]==x["observed"] for x in r["native_fixtures"]),"Native fixture authority")
    names={"candidate.py","candidate_report.json"}
    for row in r["runs"]:
        key="outputs/"+row["case"]+"/"+row["mode"]+".json"
        need(key not in names,"Duplicate run identity");names.add(key)
        payload=z.read(key);need(sha(payload)==row["output_sha256"],"R1 output fingerprint "+key)
        out=json.loads(payload);need(out["article_content_intent"]["content_intent"]==row["new_intent"],"R1 output label "+key)
    for row in r["native_fixtures"]:
        key="native/"+row["case"]+".json";names.add(key)
        out=json.loads(z.read(key))["output"]
        need(out["article_content_intent"]["content_intent"]==row["observed"],"Native output label "+key)
    need(set(z.namelist())==names,"Unexpected approved archive inventory")
    return r,data

def approval(r1,base):
    with zipfile.ZipFile(io.BytesIO(pin(HOME/R1_ZIP,R1_ZIP_HASH))) as z:
        return approved_archive(z,r1,base)

def protected(r1,base,r5):
    r2,_,r3,_,cert,_,_,fixed,verify=r5["prepare"](True)
    extra={ROOT/R1:R1_HASH,HOME/R1_ZIP:R1_ZIP_HASH,ROOT/r1["BASE"]:r1["BASE_HASH"],HOME/r1["BASE_ZIP"]:r1["BASE_ZIP_HASH"],ROOT/base["R5"]:base["R5_HASH"],HOME/base["R5_REPORT"]:base["R5_REPORT_HASH"],ROOT/TARGET:OLD,ROOT/base["S04"]:base["S04_HASH"]}
    for p,h in extra.items():
        need(p not in fixed or fixed[p]==h,"Conflicting authority: "+str(p))
        fixed[p]=h
    verify()
    return r2,r3,cert,fixed,verify

def compare(result,approved,z,prior):
    for k in ("runs","upstream_exclusions","controls","probes","native_fixtures","errors"):
        need(enc(result[k])==enc(approved[k]),"Installed replay drift: "+k)
    for k in prior.namelist():
        if k.startswith("outputs/"):
            need(z.read(k)==prior.read(k),"Installed exact output drift: "+k)
        elif k.startswith("native/"):
            actual=json.loads(z.read(k));old=json.loads(prior.read(k))
            # Fresh upstream processing may include operational metadata. Compare
            # complete S03 output and original fixture body, not upstream timings.
            need(actual["body"]==old["body"] and enc(actual["output"])==enc(old["output"]),"Installed native output drift: "+k)
    need(set(z.namelist())=={k for k in prior.namelist() if k.startswith(("outputs/","native/"))},"Installed evidence inventory")

def child(out,backup,manifest_hash):
    r1,base,r5,_=authority()
    manifest=json.loads(pin(backup/"backup_manifest.json",manifest_hash))
    need(manifest["project_root"]==str(ROOT) and manifest["target"]==TARGET and manifest["old"]==OLD and manifest["new"]==NEW and manifest["r1_evidence_sha256"]==R1_ZIP_HASH,"Backup manifest authority")
    pin(backup/Path(TARGET).name,OLD)
    fixed={Path(p):h for p,h in manifest["protected_fingerprints"].items()}
    need(fixed[ROOT/TARGET]==NEW and fixed[ROOT/base["S04"]]==base["S04_HASH"] and fixed[ROOT/r5["TARGET"]]==r5["NEW"],"Installed component authority")
    for p,h in fixed.items():pin(p,h)
    # Historical R5 prepare pins the old S03. Its complete protected map
    # was validated before installation; only its S03 entry is now advanced.
    _,_,r3,_,cert,_,_=r5["authority"]()
    r1_approved,data=approval(r1,base)
    installed=pin(ROOT/TARGET,NEW);need(installed==data,"Installed candidate bytes")
    ns=r1["module"](installed,ROOT/TARGET)
    s04=runpy.run_path(str(ROOT/base["S04"]))
    codec=runpy.run_path(str(ROOT/r5["TARGET"]))
    say("PASS | fresh interpreter, exact installed S03, S02 codec and S04 source")
    with zipfile.ZipFile(io.BytesIO(pin(HOME/r1["BASE_ZIP"],r1["BASE_ZIP_HASH"]))) as baseline,zipfile.ZipFile(io.BytesIO(pin(HOME/r3["S01_ZIP"],r3["S01_ZIP_HASH"]))) as a,zipfile.ZipFile(io.BytesIO(pin(HOME/r3["S02_ZIP"],r3["S02_ZIP_HASH"]))) as b:
        need(all(x.testzip() is None for x in (baseline,a,b)),"Replay archive integrity")
        old_report=json.loads(baseline.read("baseline_report.json"))
        need(baseline.read("source/topic_intent_intelligence_v1.py")==pin(backup/Path(TARGET).name,OLD),"Historical S03 original bytes")
        with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
            rows,excluded,controls,errors=r1["replay"](ns,s04,codec,cert,old_report,a,b,baseline,z,base)
            probes=base["probe"](ns)
            native,native_errors=r1["native_tests"](ns,s04,r5,fixed,z)
        result={"runs":rows,"upstream_exclusions":excluded,"controls":controls,"probes":probes,"native_fixtures":native,"errors":errors+native_errors}
    with zipfile.ZipFile(out) as z,zipfile.ZipFile(io.BytesIO(pin(HOME/R1_ZIP,R1_ZIP_HASH))) as prior:
        need(z.testzip() is None,"Installed evidence archive integrity")
        compare(result,r1_approved,z,prior)
    for p,h in fixed.items():pin(p,h)
    new_file(backup/"installed_result.json",enc({**result,"status":"S03_R2_INSTALLED_REPLAY_PASSED","candidate_sha256":NEW,"r1_evidence_sha256":R1_ZIP_HASH,"evidence_sha256":sha(out.read_bytes())}))
    say("PASS | exact R1 outputs, native S03 outputs, all controls and S04 intake")
    return 0

def main():
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    target=ROOT/TARGET
    need(target.is_file() and target.resolve()==target and not target.is_symlink(),"Unsafe target path")
    backup=HOME/("S03_R2_BACKUP_"+stamp)
    out=HOME/("S03_R2_INSTALLED_REGRESSION_EVIDENCE_"+stamp+".zip")
    report=HOME/("S03_R2_PERMANENT_INTEGRATION_CERTIFICATION_"+stamp+".json")
    lock=HOME/".LinkCraftor_S03_R2_install.lock"
    new_file(lock,str(ROOT).encode())
    changed=False;rollback=False;err=None;r2=None
    try:
        r1,base,r5,s02=authority()
        approved,data=approval(r1,base)
        r2,r3,cert,fixed,verify=protected(r1,base,r5)
        old=pin(target,OLD)
        compile(data,str(target),"exec")
        backup.mkdir(exist_ok=False)
        recovery=backup/target.name
        new_file(recovery,old);pin(recovery,OLD)
        fixed_child={**fixed,target:NEW}
        manifest={"project_root":str(ROOT),"target":TARGET,"old":OLD,"new":NEW,"r1_evidence_sha256":R1_ZIP_HASH,"protected_fingerprints":{str(p):h for p,h in fixed_child.items()}}
        mb=enc(manifest);new_file(backup/"backup_manifest.json",mb);pin(backup/"backup_manifest.json",sha(mb))
        say("PASS | verified R1 authority and recovery backup: "+str(backup))
        pin(target,OLD);changed=True;r2["atomic_replace"](target,data);pin(target,NEW)
        say("PASS | installed exact accepted S03 candidate")
        cache=backup/"isolated_pycache";cache.mkdir()
        env=os.environ.copy();env["PYTHONPYCACHEPREFIX"]=str(cache)
        proc=subprocess.run([sys.executable,"-B","-u",str(Path(__file__).resolve()),"--qualify-installed",str(out),str(backup),sha(mb)],cwd=str(ROOT),env=env)
        need(proc.returncode==0 and out.is_file(),"Fresh installed qualification failed")
        result=json.loads((backup/"installed_result.json").read_bytes())
        need(result["status"]=="S03_R2_INSTALLED_REPLAY_PASSED" and result["candidate_sha256"]==NEW and result["r1_evidence_sha256"]==R1_ZIP_HASH and result["evidence_sha256"]==sha(out.read_bytes()),"Installed report authority")
        with zipfile.ZipFile(out) as z,zipfile.ZipFile(io.BytesIO(pin(HOME/R1_ZIP,R1_ZIP_HASH))) as prior:
            need(z.testzip() is None,"Installed archive integrity")
            compare(result,approved,z,prior)
        # Advance only S03 in the fully verified prior authority, preserving
        # all other exact fingerprints and rechecking vocabulary/model files.
        fixed[target]=NEW;verify();pin(recovery,OLD)
        final={**result,"status":"S03_PERMANENT_INTEGRATION_CERTIFICATION_PASSED",
          "installed_fingerprints":{**s02["installed_fingerprints"],TARGET:NEW,base["S04"]:base["S04_HASH"]},
          "original_sha256":OLD,"s02_r5_authority_sha256":base["R5_REPORT_HASH"],
          "reader_certification_preserved":True,"s01_certification_preserved":True,"s02_certification_preserved":True,
          "s04_source_preserved":True,"protected_inputs_preserved":True,"application_patches":1,"installed":True,
          "rollback_completed":False,"backup_directory":str(backup),"installed_evidence":str(out),
          "production_activation":"NO-GO","scope":approved["scope"],
          "persistence_integration":"NOT ACTIVATED; S02 compact codec remains opt-in"}
        new_file(report,enc(final))
    except BaseException as ex:
        err=repr(ex);traceback.print_exc()
        if changed:
            try:
                current=sha(target.read_bytes())
                if current==NEW:r2["atomic_replace"](target,pin(backup/target.name,OLD));pin(target,OLD);rollback=True
                elif current==OLD:rollback=True
                else:raise RuntimeError("Unexpected target change; preserve verified backup for manual review")
            except BaseException as rb:err+="; ROLLBACK REVIEW: "+repr(rb);traceback.print_exc()
        if not report.exists():new_file(report,enc({"status":"S03_R2_REVIEW_REQUIRED","errors":[err],"application_patch_attempted":changed,"rollback_completed":rollback,"backup_directory":str(backup),"production_activation":"NO-GO"}))
    finally:lock.unlink()
    if err is None:
        say("STATUS: S03_PERMANENT_INTEGRATION_CERTIFICATION_PASSED")
        say("REPLAY: 34/34 | EXCLUSIONS: 2/2 | CONTROLS: 10/10 | DIRECT PROBES: 10/10 | NATIVE FIXTURES: 6/6")
        say("READER, S01, S02 AND S04 SOURCE PRESERVED: YES | APPLICATION PATCHES: 1")
        say("EVIDENCE: "+str(out));say("EVIDENCE SHA256: "+sha(out.read_bytes()))
    else:
        say("STATUS: S03_R2_REVIEW_REQUIRED");say("ROLLBACK COMPLETED: "+str(rollback))
    say("REPORT: "+str(report));say("REPORT SHA256: "+sha(report.read_bytes()));say("PRODUCTION ACTIVATION: NO-GO")
    return 0 if err is None else 1

if __name__=="__main__":
    if len(sys.argv)==5 and sys.argv[1]=="--qualify-installed":
        out=Path(sys.argv[2]).resolve();backup=Path(sys.argv[3]).resolve()
        need(out.parent==HOME and out.name.startswith("S03_R2_INSTALLED_REGRESSION_EVIDENCE_") and out.suffix==".zip" and backup.parent==HOME and backup.name.startswith("S03_R2_BACKUP_"),"Unexpected qualification paths")
        sys.exit(child(out,backup,sys.argv[4]))
    need(len(sys.argv)==1,"Unexpected invocation");sys.exit(main())

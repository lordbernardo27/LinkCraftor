"""Install only the verified S04 R1 candidate, replay exact evidence in a fresh interpreter, rollback on failure."""
import gzip, hashlib, json, os, runpy, shutil, subprocess, sys, tempfile, time, traceback, tracemalloc, zipfile
from datetime import datetime
from pathlib import Path
import importlib.metadata as metadata

ROOT=Path.cwd().resolve()
HOME=Path.home().resolve()
R1="LC_S04_R1_EVIDENCE_DRIVEN_CANDIDATE_QUALIFICATION.py"
R1_HASH="156a3966458c64b0ddd5babfb7e9329d7a045d0018e5c28e972b1d8cb161fe50"
APPROVED="S04_R1_CANDIDATE_EVIDENCE_20261224_012512_367803.zip"
APPROVED_HASH="e6b6f03307d8b19f701a388ebd5df0db63b1156d4d551cb8d88b5c4cd5199605"
TARGET="backend/server/semantic_intelligence/section_evidence_intelligence_v1.py"
OLD="2070128186cfd3383075e008dc722991bdd77e5cf24574d52d313ac8ffff0946"
NEW="8462f3e2dfebb6624f574a40daa937038d39dfb8d98187965bfd4af7f5d83c71"
SOURCE="S01_ENTITY_CONCEPT_SOURCE_EVIDENCE_20261221_000046_761134.zip"
SOURCE_HASH="e31ea2c8e474482fca55c742c53669cebfd40b9e9de65e8527efeb20804e90d9"
PRIOR={
"F7_6_R1_STRUCTURAL_AUTHORITY_CERTIFICATION_20261220_204945_629407.json":("53a3e6cc06ca9eb769f889096fae06044410347795ae61f38df3d71015f18c16","F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION_PASSED"),
"S01_R2_PERMANENT_INTEGRATION_CERTIFICATION_20261222_111100_486501.json":("fd3ea3e7b1599b7ed86ca55151a3bd61b5775519204b4e3c56f23d921d912301","S01_PERMANENT_INTEGRATION_CERTIFICATION_PASSED"),
"S02_R5_PERMANENT_COMPACT_SERIALIZATION_CERTIFICATION_20261222_225741_352506.json":("dce923fa712aabc367c64c82623ea9ee414206f031f1675678238a124dc7997c","S02_R5_PERMANENT_COMPACT_SERIALIZATION_CERTIFICATION_PASSED")}
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def say(s):print(s,flush=True)
def new_file(p,b):
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
def replace(p,b):
    fd,tmp=tempfile.mkstemp(prefix=".s04_",suffix=".tmp",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
        shutil.copymode(p,tmp);os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def accepted(z,h,q):
    need(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()),"R1 archive integrity")
    r=json.loads(z.read("candidate_report.json"));data=z.read("candidate.py")
    need(r["status"]=="S04_R1_CANDIDATE_QUALIFICATION_PASSED" and not r["errors"] and r["protected_inputs_preserved"] is True and r["application_patches"]==0 and r["production_activation"]=="NO-GO","R1 report authority")
    need(sha(data)==NEW==r["candidate_sha256"]==h["CANDIDATE_HASH"] and data==h["candidate"]() and r["original_sha256"]==OLD and r["baseline_evidence_sha256"]==h["BASE_ZIP_HASH"] and r["s03_authority_sha256"]==q["S03_HASH"],"R1 candidate lineage")
    need(len(r["runs"])==40 and len(r["controls"])==10 and len({x["case"] for x in r["controls"]})==10 and all(x["rejected"] is True for x in r["controls"]),"R1 replay and controls")
    need(r["upstream_exclusions"]==["insufficient/original_vocabulary.json","insufficient/no_vocabulary.json"],"R1 exclusions")
    keys={"candidate.py","candidate_report.json"}
    for row in r["runs"]:
        key="outputs/"+row["case"]+"/"+row["mode"]+".json"
        need(key not in keys and row["logical_intake_accepted"] is True and row["object_reference_difference"]==0 and row["statement_records_missing_absolute_spans"]==0,"R1 result "+key)
        keys.add(key);need(sha(z.read(key))==row["output_sha256"],"R1 output hash "+key)
    need(set(z.namelist())==keys,"R1 archive inventory")
    return r,data

def prepare(installed):
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    pin(ROOT/R1,R1_HASH);h=runpy.run_path(str(ROOT/R1))
    pin(ROOT/h["BASE"],h["BASE_HASH"]);q=runpy.run_path(str(ROOT/h["BASE"]))
    need(q["S04"]==TARGET and q["S04_HASH"]==OLD,"S04 original lineage")
    cert=json.loads(pin(HOME/q["S03_REPORT"],q["S03_HASH"]))
    res=json.loads(pin(HOME/q["R3_REPORT"],q["R3_HASH"]))
    need(cert["status"]=="S03_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and cert["installed"] is True and cert["protected_inputs_preserved"] is True and not cert["errors"],"S03 authority")
    need(len(cert["runs"])==34 and len(cert["native_fixtures"])==6 and len(cert["upstream_exclusions"])==2,"S03 runs")
    need(res["status"]=="S03_R3_RESOURCE_BASELINE_RECORDED" and res["actual_articles"]==4 and res["protected_inputs_preserved"] is True,"S03 resource authority")
    fixed={ROOT/p:v for p,v in cert["installed_fingerprints"].items()}
    need(fixed[ROOT/TARGET]==OLD,"Original S04 installation authority");fixed[ROOT/TARGET]=NEW if installed else OLD
    fixed.update({ROOT/R1:R1_HASH,ROOT/h["BASE"]:h["BASE_HASH"],HOME/h["BASE_ZIP"]:h["BASE_ZIP_HASH"],HOME/APPROVED:APPROVED_HASH,ROOT/h["LOGICAL"]:h["LOGICAL_HASH"],HOME/q["S03_REPORT"]:q["S03_HASH"],HOME/q["R3_REPORT"]:q["R3_HASH"],HOME/q["S01_ZIP"]:q["S01_HASH"],HOME/q["S02_ZIP"]:q["S02_HASH"],HOME/q["S03_ZIP"]:q["S03_ZIP_HASH"],HOME/SOURCE:SOURCE_HASH})
    for name,(fingerprint,status) in PRIOR.items():
        r=json.loads(pin(HOME/name,fingerprint));need(r["status"]==status and not r["errors"] and r["protected_inputs_preserved"] is True,"Prior authority "+name)
        fixed[HOME/name]=fingerprint
    pin(HOME/SOURCE,SOURCE_HASH)
    with zipfile.ZipFile(HOME/SOURCE) as z:
        inv=json.loads(z.read("inventory.json"))
        need(inv["status"]=="S01_SOURCE_PREPARATION_COMPLETE","Vocabulary/model authority")
        vocab={name.split("/",1)[1]:v["sha256"] for name,v in inv["inventory"].items() if name.startswith("vocabulary/")}
        need(len(vocab)==6,"Vocabulary count")
    vr=ROOT/"backend/server/data/semantic_vocab"
    for name,v in vocab.items():fixed[vr/name]=v
    for name,spec in inv["models"].items():
        dist=metadata.distribution(name);need(dist.version==spec["version"],"Model version drift "+name)
        for rel,v in spec["files"].items():fixed[Path(dist.locate_file(rel))]=v
    def verify():
        need({p.name for p in vr.glob("*.json")}==set(vocab),"Vocabulary inventory changed")
        for p,v in fixed.items():pin(p,v)
    verify()
    with zipfile.ZipFile(HOME/APPROVED) as z:r,data=accepted(z,h,q)
    return h,q,cert,fixed,verify,r,data

def replay(h,q,cert,ns,logical,a,b,c,base,prior,z):
    old=json.loads(base.read("baseline_report.json"))
    old_idx={(v["case"],v["mode"]):v for v in old["runs"]}
    approved=json.loads(prior.read("candidate_report.json"))
    indexed={(v["case"],v["mode"]):v for v in approved["runs"]}
    rows=[];controls=[];resources=[]
    def execute(name,mode,t,g,e,r,body):
        key="outputs/"+name+"/"+mode+".json"
        oldbytes=base.read(key);need(sha(oldbytes)==old_idx[name,mode]["output_sha256"],"Baseline output authority")
        oldout=json.loads(oldbytes)
        start=time.perf_counter()
        out,info=h["evaluate"](q,ns,logical,t,g,e,r,body,oldout)
        payload=enc(out);seconds=time.perf_counter()-start
        row={"case":name,"mode":mode,"output_sha256":sha(payload),**info}
        need(enc(row)==enc(indexed[name,mode]) and payload==prior.read(key),"Installed regression drift "+key)
        z.writestr(key,payload);rows.append(row)
        if name=="command" and mode=="native":
            controls.extend(h["extra_controls"](q,ns,t,g,e,r))
        say(f"PASS | {name} | {mode} | objects={info['attached_section_object_refs']}/{info['expected_section_object_refs']} | spans=COMPLETE | claims={len(info['claim_candidates'])} | S05=ACCEPTED")
        if name.startswith("uucd_") and mode=="original_vocabulary":
            # Measure qualification path separately from build-only allocation.
            tracemalloc.start()
            try:
                result=q["chain"](ns,t,g,e,r);serialized=enc(result)
                _,peak=tracemalloc.get_traced_memory()
            finally:tracemalloc.stop()
            need(serialized==payload,"Measured output drift")
            comp=gzip.compress(payload,compresslevel=6,mtime=0)
            need(gzip.decompress(comp)==payload,"Lossless resource roundtrip")
            resources.append({"document_id":name,"qualification_and_serialization_seconds":seconds,"json_bytes":len(payload),"gzip_bytes":len(comp),"traced_build_and_serialization_peak_bytes":peak,"lossless_roundtrip":True})
            say(f"RESOURCE | {name} | JSON={len(payload)/1048576:.2f} MiB | gzip={len(comp)/1048576:.2f} MiB | traced_peak={peak/1048576:.2f} MiB")
    for v in cert["runs"]:
        name,mode=v["case"],v["mode"];key=name+"/"+mode+".json"
        tb=c.read("outputs/"+key);need(sha(tb)==v["output_sha256"],"S03 output authority")
        execute(name,mode,json.loads(tb),json.loads(b.read(key)),json.loads(a.read(key))["output"],json.loads(a.read(name+"/reader.json")),a.read(name+"/body.txt").decode("utf-8"))
    for v in cert["native_fixtures"]:
        name=v["case"];x=json.loads(c.read("native/"+name+".json"))
        execute(name,"native",x["output"],x["graph"],x["entity"],x["reader"],x["body"])
    need(enc(rows)==enc(approved["runs"]) and enc(controls)==enc(approved["controls"]) and len(resources)==4,"Complete R1 regression")
    return rows,controls,resources

def child(out,backup,mhash):
    h,q,cert,fixed,verify,approved,data=prepare(True)
    m=json.loads(pin(backup/"backup_manifest.json",mhash))
    need(m=={"project_root":str(ROOT),"target":TARGET,"original_sha256":OLD,"candidate_sha256":NEW,"approved_evidence_sha256":APPROVED_HASH},"Backup manifest authority")
    pin(backup/Path(TARGET).name,OLD)
    installed=pin(ROOT/TARGET,NEW);need(installed==data,"Installed source bytes")
    ns=h["module"](installed,ROOT/TARGET);logical=runpy.run_path(str(ROOT/h["LOGICAL"]))
    say("PASS | fresh interpreter loaded exact installed S04 and pinned S05")
    with zipfile.ZipFile(HOME/q["S01_ZIP"]) as a,zipfile.ZipFile(HOME/q["S02_ZIP"]) as b,zipfile.ZipFile(HOME/q["S03_ZIP"]) as c,zipfile.ZipFile(HOME/h["BASE_ZIP"]) as base,zipfile.ZipFile(HOME/APPROVED) as prior,zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        need(all(x.testzip() is None for x in (a,b,c,base,prior)),"Replay archive integrity")
        need(base.read("source/section_evidence_intelligence_v1.py")==pin(backup/Path(TARGET).name,OLD),"Backup original source authority")
        rows,controls,resources=replay(h,q,cert,ns,logical,a,b,c,base,prior,z)
    verify()
    with zipfile.ZipFile(out) as z,zipfile.ZipFile(HOME/APPROVED) as prior:
        need(z.testzip() is None and set(z.namelist())=={n for n in prior.namelist() if n.startswith("outputs/")} and all(z.read(n)==prior.read(n) for n in z.namelist()),"Installed archive exact match")
    new_file(backup/"installed_result.json",enc({"runs":rows,"controls":controls,"resources":resources,"errors":[],"evidence_sha256":sha(out.read_bytes()),"candidate_sha256":NEW}))
    say("PASS | exact 40 installed outputs, ten controls and S05 intake")
    return 0

def main():
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f");target=ROOT/TARGET
    need(target.is_file() and target.resolve()==target and not target.is_symlink(),"Unsafe target path")
    backup=HOME/("S04_R2_BACKUP_"+stamp);out=HOME/("S04_R2_INSTALLED_REGRESSION_EVIDENCE_"+stamp+".zip");report=HOME/("S04_R2_PERMANENT_INTEGRATION_CERTIFICATION_"+stamp+".json")
    lock=HOME/".LinkCraftor_S04_R2_install.lock";new_file(lock,str(ROOT).encode())
    changed=False;rollback=False;err=None
    try:
        h,q,cert,fixed,verify,approved,data=prepare(False)
        original=pin(target,OLD);compile(data,str(target),"exec")
        backup.mkdir(exist_ok=False);new_file(backup/target.name,original);pin(backup/target.name,OLD)
        m=enc({"project_root":str(ROOT),"target":TARGET,"original_sha256":OLD,"candidate_sha256":NEW,"approved_evidence_sha256":APPROVED_HASH})
        new_file(backup/"backup_manifest.json",m);pin(backup/"backup_manifest.json",sha(m))
        say("PASS | verified R1 authority, sources, vocabulary, models and recovery backup: "+str(backup))
        pin(target,OLD);changed=True;replace(target,data);pin(target,NEW)
        say("PASS | installed exact accepted S04 candidate")
        cache=backup/"isolated_pycache";cache.mkdir()
        env=os.environ.copy();env["PYTHONPYCACHEPREFIX"]=str(cache)
        proc=subprocess.run([sys.executable,"-B","-u",str(Path(__file__).resolve()),"--qualify-installed",str(out),str(backup),sha(m)],cwd=str(ROOT),env=env)
        need(proc.returncode==0 and out.is_file(),"Fresh installed qualification failed")
        result=json.loads((backup/"installed_result.json").read_bytes())
        need(result["candidate_sha256"]==NEW and not result["errors"] and result["evidence_sha256"]==sha(out.read_bytes()) and enc(result["runs"])==enc(approved["runs"]) and enc(result["controls"])==enc(approved["controls"]) and len(result["resources"])==4,"Installed result authority")
        with zipfile.ZipFile(out) as z,zipfile.ZipFile(HOME/APPROVED) as prior:
            need(z.testzip() is None and set(z.namelist())=={n for n in prior.namelist() if n.startswith("outputs/")} and all(z.read(n)==prior.read(n) for n in z.namelist()),"Installed archive drift")
        fixed[target]=NEW;verify();pin(backup/target.name,OLD)
        new_file(report,enc({**result,"status":"S04_PERMANENT_INTEGRATION_CERTIFICATION_PASSED","installed_fingerprints":{**cert["installed_fingerprints"],TARGET:NEW,h["LOGICAL"]:h["LOGICAL_HASH"]},"installed":True,"original_sha256":OLD,"s03_authority_sha256":q["S03_HASH"],"r1_evidence_sha256":APPROVED_HASH,"upstream_exclusions":approved["upstream_exclusions"],"protected_inputs_preserved":True,"reader_certification_preserved":True,"s01_certification_preserved":True,"s02_certification_preserved":True,"s03_certification_preserved":True,"s05_source_preserved":True,"application_patches":1,"rollback_completed":False,"backup_directory":str(backup),"installed_evidence":str(out),"production_activation":"NO-GO","scope":approved["scope"],"resource_scope":"Four actual article replays; traced Python allocations, not process RSS; compression measured only, no persistence activation."}))
    except BaseException as ex:
        err=repr(ex);traceback.print_exc()
        if changed:
            try:
                current=sha(target.read_bytes())
                if current==NEW:replace(target,pin(backup/target.name,OLD));pin(target,OLD);rollback=True
                elif current==OLD:rollback=True
                else:raise RuntimeError("Unexpected target change; preserve backup for manual review")
            except BaseException as rb:err+="; ROLLBACK REVIEW: "+repr(rb);traceback.print_exc()
        if not report.exists():new_file(report,enc({"status":"S04_R2_REVIEW_REQUIRED","errors":[err],"application_patch_attempted":changed,"rollback_completed":rollback,"backup_directory":str(backup),"production_activation":"NO-GO"}))
    finally:lock.unlink()
    if err is None:
        say("STATUS: S04_PERMANENT_INTEGRATION_CERTIFICATION_PASSED")
        say("RUNS: 40/40 | CONTROLS: 10/10 | EXCLUSIONS: 2 | RESOURCE MEASUREMENTS: 4/4")
        say("READER, S01, S02, S03 AND S05 SOURCE PRESERVED: YES | APPLICATION PATCHES: 1")
        say("EVIDENCE: "+str(out));say("EVIDENCE SHA256: "+sha(out.read_bytes()))
    else:say("STATUS: S04_R2_REVIEW_REQUIRED");say("ROLLBACK COMPLETED: "+str(rollback))
    say("REPORT: "+str(report));say("REPORT SHA256: "+sha(report.read_bytes()));say("PRODUCTION ACTIVATION: NO-GO")
    return 0 if err is None else 1

if __name__=="__main__":
    if len(sys.argv)==5 and sys.argv[1]=="--qualify-installed":
        out=Path(sys.argv[2]).resolve();backup=Path(sys.argv[3]).resolve()
        need(out.parent==HOME and out.name.startswith("S04_R2_INSTALLED_REGRESSION_EVIDENCE_") and out.suffix==".zip" and backup.parent==HOME and backup.name.startswith("S04_R2_BACKUP_"),"Unexpected qualification paths")
        sys.exit(child(out,backup,sys.argv[4]))
    need(len(sys.argv)==1,"Unexpected invocation");sys.exit(main())

"""Install exactly accepted S05 R6 and S06 R4 compatibility candidate; no activation."""
import hashlib,json,os,sys,runpy,zipfile,tempfile,subprocess,traceback
import importlib.metadata as metadata
from pathlib import Path
from datetime import datetime
from contextlib import ExitStack

ROOT=Path.cwd().resolve()
HOME=Path.home().resolve()
B="backend/server/semantic_intelligence/"
S05=B+"logical_intelligence_v1.py"
S06=B+"relational_intelligence_v1.py"
OLD={S05:"3d7e3d14ebbe98ebd1ea1600924e05483cf7c9148dc4c6bc92b60fecf622d695",S06:"920735205f087ba99a644f48c4d0a8a95b916846eb5ff237b71707764ead3f2d"}
NEW={S05:"dfab56b70e32e9b991b6b4f9b9ccb1826f0a83d970d098112d702e4d107116fc",S06:"07fdd1470297c39836a7675ffa9a2d733843ba14e38e72483410e9609639ad82"}
R6="S05_R6_NICHE_NEUTRAL_OPTIMIZED_CANDIDATE_EVIDENCE_20261224_142617_463164.zip"
R6_HASH="8cd591d4fdf777194024ab40f481e9aabe81bea652791ca689a55ba19ab6f99b"
H6="LC_S05_R6_NICHE_NEUTRAL_OPTIMIZED_CANDIDATE_QUALIFICATION.py"
H4="LC_S05_R4_ZERO_CLAIM_COMPATIBILITY_QUALIFICATION.py"
H5="LC_S05_CAPABILITY_BASELINE_QUALIFICATION.py"
H1="LC_S05_R1_EVIDENCE_INTEGRITY_CANDIDATE_QUALIFICATION.py"
AUTH="S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_20261224_014557_581869.json"
AUTH_HASH="ce07a42bb3c9ef326fcbfb8adfee204ffefb4e7e4948fcfcb691dd50635f1a60"
S01="S01_ENTITY_CONCEPT_SOURCE_EVIDENCE_20261221_000046_761134.zip"
S01_HASH="e31ea2c8e474482fca55c742c53669cebfd40b9e9de65e8527efeb20804e90d9"
HELPERS={H6:"72e2f772a4b1e0f8693be14ad5006fe38ec9d0d267920ce9a69496528dd1d62d",H4:"5bdf9f93fb8a815b3424ae150c1ee3ffadab1426d3022a08b29b669cd319d0f9",H5:"febf00440d44bb0a2aa32de25c1649ece77e079ef28eabda93c918d48d957231",H1:"61cb125643fbad92ee84891af8fb544f5ec11f6971c5d1157713c21e04d3fe86","LC_S01_R2_PERMANENT_INTEGRATION_CERTIFICATION.py":"2b0f256811b75a6ba765c89a98c82ecaee7a818457d4603f91503ecf059fc32d","LC_S04_CAPABILITY_BASELINE_QUALIFICATION.py":"ab44a0d7c6c91c2587b16cdf521077a0231656989ef08e7fc868c329426ecb15"}
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def write(p,b):
    with p.open("xb") as f:
        f.write(b);f.flush();os.fsync(f.fileno())
def replace(p,b,expected):
    pin(p,expected)
    fd,tmp=tempfile.mkstemp(prefix=".s05_r7_",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
        os.chmod(tmp,p.stat().st_mode)
        pin(p,expected)
        os.replace(tmp,p)
        pin(p,sha(b))
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def prepare(installed):
    auth=json.loads(pin(HOME/AUTH,AUTH_HASH))
    need(auth["status"]=="S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_PASSED" and auth["installed"] is True and auth["protected_inputs_preserved"] is True and not auth["errors"],"S04 authority")
    sources=dict(auth["installed_fingerprints"])
    need(sources[S05]==OLD[S05] and len(sources)==9,"Original source inventory")
    sources.update(NEW if installed else OLD)
    fixed={ROOT/k:v for k,v in sources.items()}
    fixed.update({ROOT/k:v for k,v in HELPERS.items()})
    fixed.update({HOME/AUTH:AUTH_HASH,HOME/S01:S01_HASH,HOME/R6:R6_HASH})
    for p,h in fixed.items():pin(p,h)
    h6=runpy.run_path(str(ROOT/H6));h4=runpy.run_path(str(ROOT/H4))
    for h,keys in ((h6,("R3","R4","R5")),(h4,("R2","S03"))):
        for k in keys:fixed[HOME/h[k]]=h[k+"_HASH"]
    with zipfile.ZipFile(HOME/S01) as z:inv=json.loads(z.read("inventory.json"))
    vocab=ROOT/"backend/server/data/semantic_vocab"
    v={k.split("/",1)[1]:d["sha256"] for k,d in inv["inventory"].items() if k.startswith("vocabulary/")}
    def verify():
        for p,h in fixed.items():pin(p,h)
        need({p.name for p in vocab.glob("*.json")}==set(v),"Vocabulary inventory drift")
        for k,h in v.items():pin(vocab/k,h)
        for k,s in inv["models"].items():
            d=metadata.distribution(k)
            need(d.version==s["version"],"Model version drift "+k)
            for rel,h in s["files"].items():pin(Path(d.locate_file(rel)),h)
    verify()
    return sources,verify,h6,h4

def audit(z6):
    r=json.loads(z6.read("report.json"))
    need(r["status"]=="S05_R6_NICHE_NEUTRAL_OPTIMIZED_CANDIDATE_PASSED" and all(r[k] is True for k in ("speed_gate","memory_nonregression_gate","full_pair_audit_preserved","protected_inputs_preserved")) and r["application_patches"]==0 and r["production_activation"]=="NO-GO","R6 authority")
    need(r["s05_candidate_sha256"]==NEW[S05] and r["s06_candidate_sha256"]==NEW[S06],"Candidate report hashes")
    need(len(r["replays"])==64 and sum(x["exact_prior_output"] for x in r["replays"])==60 and len(r["stress_benchmarks"])==4 and len(r["parity"])==2 and len(r["controls"])==28 and all(x["rejected"] for x in r["controls"]),"R6 inventory")
    candidates={S05:z6.read("s05_candidate.py"),S06:z6.read("s06_candidate.py")}
    need(all(sha(v)==NEW[k] for k,v in candidates.items()),"Candidate file hashes")
    members={"report.json","s05_candidate.py","s06_candidate.py"}
    for row in r["replays"]+r["parity"]+r["stress_benchmarks"]:
        name="outputs/"+row["case"]
        need(name not in members,"Duplicate case")
        members.add(name)
        digest=row.get("output_sha256") or row["optimized_full"]["output_sha256"]
        need(sha(z6.read(name))==digest,"R6 output fingerprint "+name)
    need(len(z6.namelist())==len(members) and set(z6.namelist())==members and z6.testzip() is None,"R6 ZIP inventory")
    return r,candidates

def qualify(z6,z3,z4,z5,z2,z03,h6,h4,h5,h1,ns5,ns6,original6):
    r,_=audit(z6)
    r4=json.loads(z4.read("candidate_report.json"))
    need(r4["status"]=="S05_R4_ZERO_CLAIM_COMPATIBILITY_CANDIDATE_PASSED" and r4["s06_full_semantic_certification"] is False,"R4 authority")
    stages=h5["STAGES"]; rows=[];records={};benchmarks=[]
    refdata=h6["candidate"](z3.read("candidate.py"),False)
    need(sha(refdata)==h6["REFERENCE_HASH"],"Reference hash")
    ref=h6["load_candidate"](refdata,S05)
    for row in r["replays"]+r["parity"]+r["stress_benchmarks"]:
        name=row["case"]; stress=name.startswith("stress/"); parity=name.startswith("parity/")
        obj=json.loads((z5 if stress or parity else z3).read(name))
        src=obj["source"]; before=enc(src)
        accepted=z6.read("outputs/"+name)
        result,_=h6["timed_chain"](ns5,stages,src)
        need(enc(result)==accepted and enc(src)==before,"Installed output or upstream mutation: "+name)
        inspection=h5["inspect"](src,result,ns6)
        need(all(inspection[k] for k in ("native_certified","exact_claim_inventory","article_identity_preserved","s06_intake_accepted")) and not inspection["claim_identity_or_text_mismatch_ids"] and not inspection["claim_absolute_span_missing_or_changed_ids"],"Evidence or handoff failure "+name)
        rows.append({"case":name,"claims":result["logical_claim_unit_count"],"output_sha256":sha(accepted),"s06_intake_accepted":True})
        records["outputs/"+name]=enc(result)
        print("PASS | exact installed S05 output and S06 intake |",name,flush=True)
        if stress:
            stats=h6["benchmark"](ref,ns5,stages,src,accepted)
            stats.update(case=name,claims=result["logical_claim_unit_count"])
            benchmarks.append(stats)
            print(f"BENCHMARK | {name} | reduction={stats['stage_reduction_fraction']*100:.2f}%",flush=True)
    need(len(rows)==70,"Replay coverage")
    dense=[m for m in benchmarks if m["claims"]>=100]
    need(len(dense)==2 and all(m["stage_reduction_fraction"]>=.15 for m in dense),"Speed gate")
    need(all(m["optimized_full"]["traced_peak_bytes"]<=1.10*m["reference_full"]["traced_peak_bytes"] for m in benchmarks),"Memory gate")
    source=json.loads(z3.read("r1_replay/engineering/original_vocabulary.json"))["source"]
    zero=json.loads(z3.read("r1_replay/command/native.json"))["source"]
    controls=h5["controls"](ns5,source)+h1["extra_controls"](h5,ns5,source,zero)
    need(controls==r["controls"] and len(controls)==28,"Installed S05 controls differ")
    # R4 full native replay uses the exact R3 inputs. Verify that every
    # native full-chain input is also the exact freshly installed S05 output.
    q=h4["qualify"]; g=q.__globals__; oldload=g["load"]
    def loaded(raw):
        if sha(raw)==NEW[S06]:return ns6
        need(sha(raw)==OLD[S06],"Unexpected original S06")
        return oldload(raw)
    g["load"]=loaded
    try:intake,full,relcontrols,zero_records=q(original6,z4.read("s06_candidate.py"),(z3,z2,z03))
    finally:g["load"]=oldload
    need(intake==r4["intake_replays"] and full==r4["native_full_chains"] and relcontrols==r4["controls"],"S06 R4 regression")
    need(len(intake)==64 and len(full)==30 and len(relcontrols)==39 and len(zero_records)==2,"S06 coverage")
    for x in full:
        name=x["case"]
        need(records["outputs/"+name]==enc(json.loads(z3.read(name))["output"]),"Native S05-to-S06 chain input mismatch "+name)
    for k,v in zero_records.items():need(v==z4.read(k),"Zero claim output drift");records[k]=v
    summary={"status":"S05_R7_INSTALLED_REGRESSION_PASSED","runs":rows,"stress_benchmarks":benchmarks,"controls":controls,"s06_intake_replays":intake,"s06_native_full_chains":full,"s06_controls":relcontrols,"speed_gate":True,"memory_nonregression_gate":True,"full_pair_audit_preserved":True,"s06_full_semantic_certification":False,"production_activation":"NO-GO"}
    records["regression.json"]=enc(summary)
    return summary,records

def child(backup,manifest_hash,out):
    sources,verify,h6,h4=prepare(True)
    m=json.loads(pin(backup/"manifest.json",manifest_hash))
    need(m["root"]==str(ROOT) and m["original"]==OLD and m["candidate"]==NEW,"Backup manifest authority")
    for k,h in OLD.items():pin(backup/k,h)
    ns5=runpy.run_path(str(ROOT/S05));ns6=runpy.run_path(str(ROOT/S06))
    print("PASS | fresh interpreter loaded exact installed S05 and S06",flush=True)
    with ExitStack() as stack:
        z6,z3,z4,z5,z2,z03=[stack.enter_context(zipfile.ZipFile(HOME/n)) for n in (R6,h6["R3"],h6["R4"],h6["R5"],h4["R2"],h4["S03"])]
        summary,records=qualify(z6,z3,z4,z5,z2,z03,h6,h4,runpy.run_path(str(ROOT/H5)),runpy.run_path(str(ROOT/H1)),ns5,ns6,pin(backup/S06,OLD[S06]))
    verify()
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for k,v in records.items():z.writestr(k,v)
    with zipfile.ZipFile(out) as z:
        need(z.testzip() is None and set(z.namelist())==set(records),"Installed archive integrity")
        for k,v in records.items():need(z.read(k)==v,"Installed archive readback "+k)
    verify()
    return 0

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    if len(sys.argv)==5 and sys.argv[1]=="--qualify-installed":
        return child(Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
    need(len(sys.argv)==1,"Unexpected options")
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup=HOME/("S05_R7_BACKUP_"+stamp)
    evidence=HOME/("S05_R7_INSTALLED_REGRESSION_EVIDENCE_"+stamp+".zip")
    report=HOME/("S05_R7_PERMANENT_INTEGRATION_CERTIFICATION_"+stamp+".json")
    lock=HOME/".LinkCraftor_S05_R7_install.lock"
    owned=False;transaction=False;rollback=False;errors=[];rollback_errors=[];installed=False;summary={};sources={}
    try:
        write(lock,enc({"root":str(ROOT),"pid":os.getpid(),"backup":str(backup)}));owned=True
        sources,verify,h6,h4=prepare(False)
        with zipfile.ZipFile(HOME/R6) as z:r,candidates=audit(z)
        backup.mkdir()
        for k,h in OLD.items():
            p=backup/k;p.parent.mkdir(parents=True,exist_ok=True);write(p,pin(ROOT/k,h));pin(p,h)
        manifest=enc({"root":str(ROOT),"original":OLD,"candidate":NEW,"candidate_evidence_sha256":R6_HASH,"protected_original_sources":sources})
        write(backup/"manifest.json",manifest);pin(backup/"manifest.json",sha(manifest))
        verify()
        print("PASS | exact R6 authority and recovery backup:",backup,flush=True)
        transaction=True
        for k,b in candidates.items():replace(ROOT/k,b,OLD[k])
        installed_sources,verify_new,_,_=prepare(True)
        print("PASS | installed exact accepted S05 and targeted S06 candidates",flush=True)
        env=dict(os.environ,PYTHONPYCACHEPREFIX=str(backup/"fresh_pycache"))
        proc=subprocess.run([sys.executable,"-B","-u",str(Path(__file__).resolve()),"--qualify-installed",str(backup),sha(manifest),str(evidence)],cwd=ROOT,env=env)
        need(proc.returncode==0,"Fresh installed regression failed")
        with zipfile.ZipFile(evidence) as z:
            need(z.testzip() is None,"Installed evidence integrity")
            summary=json.loads(z.read("regression.json"))
            need(summary["status"]=="S05_R7_INSTALLED_REGRESSION_PASSED" and len(summary["runs"])==70 and len(summary["s06_native_full_chains"])==30 and len(summary["controls"])==28 and len(summary["s06_controls"])==39,"Installed regression authority")
            for row in summary["runs"]:need(sha(z.read("outputs/"+row["case"]))==row["output_sha256"],"Installed output fingerprint")
        verify_new()
        for k,h in OLD.items():pin(backup/k,h)
        installed=True;sources=installed_sources
    except BaseException as exc:
        errors.append(repr(exc));traceback.print_exc()
        if transaction:
            for k,h in OLD.items():
                try:
                    b=pin(backup/k,h)
                    actual=sha((ROOT/k).read_bytes())
                    if actual==NEW[k]:replace(ROOT/k,b,NEW[k])
                    else:need(actual==h,"Unknown concurrent source change; refusing overwrite "+k)
                except BaseException as err:rollback_errors.append(repr(err));traceback.print_exc()
            try:
                prepare(False)
                rollback=not rollback_errors
            except BaseException as err:rollback_errors.append(repr(err))
    finally:
        if owned:
            try:lock.unlink()
            except OSError as exc:errors.append("Lock cleanup: "+repr(exc))
    status="S05_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" if installed and not errors else "S05_R7_REVIEW_REQUIRED"
    result=dict(summary,status=status,installed=installed,installed_fingerprints=sources if installed else {},protected_inputs_preserved=installed,original_fingerprints=OLD,candidate_fingerprints=NEW,backup=str(backup),rollback_completed=rollback,rollback_errors=rollback_errors,errors=errors,application_patches=2 if installed else None,s06_zero_claim_compatibility_certified=installed,s06_full_semantic_certification=False,production_activation="NO-GO",r6_evidence_sha256=R6_HASH,evidence=str(evidence) if evidence.exists() else None,evidence_sha256=sha(evidence.read_bytes()) if evidence.exists() else None)
    write(report,enc(result))
    print("STATUS:",status)
    if installed:print("S05: 64/64 REPLAY | 4/4 STRESS | 2/2 PARITY | 28/28 CONTROLS\nS06: 70/70 INTAKES | 30/30 NATIVE CHAINS | 39/39 CONTROLS | ZERO-CLAIM COMPATIBILITY ONLY")
    print("ROLLBACK COMPLETED:",rollback,"| ERRORS:",len(errors),"| ROLLBACK ERRORS:",len(rollback_errors))
    print("REPORT:",report,"\nREPORT SHA256:",sha(report.read_bytes()))
    if evidence.exists():print("EVIDENCE:",evidence,"\nEVIDENCE SHA256:",result["evidence_sha256"])
    print("PRODUCTION ACTIVATION: NO-GO")
    return 0 if status.endswith("_PASSED") else 1

if __name__=="__main__":sys.exit(main())

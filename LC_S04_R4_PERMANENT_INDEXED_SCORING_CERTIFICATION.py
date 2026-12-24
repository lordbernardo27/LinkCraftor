"""Install exact S04 indexed scorer after R3 approval. Fresh replay and resource gate; rollback on failure."""
import hashlib,json,os,runpy,subprocess,sys,traceback,zipfile
from datetime import datetime
from pathlib import Path
ROOT=Path.cwd().resolve();HOME=Path.home().resolve()
R3="LC_S04_R3_INDEXED_SCORING_QUALIFICATION.py"
R3_HASH="086f694cf2cf64cb4ea8f2a5f5ccb65704ab5b6f9d4940e5358c33289e267b09"
R3_ZIP="S04_R3_INDEXED_SCORING_CANDIDATE_EVIDENCE_20261224_014057_365856.zip"
R3_ZIP_HASH="c3ec97b75b92beaf9cf0811aed96a2e6a8027df3142df1534c54b137b8701fc3"
TARGET="backend/server/semantic_intelligence/section_evidence_intelligence_v1.py"
OLD="8462f3e2dfebb6624f574a40daa937038d39dfb8d98187965bfd4af7f5d83c71"
NEW="e09793d6fcde36aa8d6bec336e22be3752979431256eba0d0352d82b39ab34e5"
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file "+str(p));b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch "+str(p));return b
def say(s):print(s,flush=True)
def write(p,b):
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
def load_r3():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    pin(ROOT/R3,R3_HASH);return runpy.run_path(str(ROOT/R3))
def gate(measures):
    need(len(measures)==4 and len({m["document_id"] for m in measures})==4 and all(m["exact_output"] is True and m["old_median_seconds"]>0 and m["indexed_median_seconds"]>0 for m in measures),"Benchmark inventory")
    old=sum(m["old_median_seconds"] for m in measures);new=sum(m["indexed_median_seconds"] for m in measures)
    reduction=1-new/old
    return reduction,reduction>=.20 and all(m["indexed_median_seconds"]<=m["old_median_seconds"]*1.10 and m["indexed_traced_peak_bytes"]<=m["old_traced_peak_bytes"]+2*1048576 for m in measures)
def approval(r3,report):
    pin(HOME/R3_ZIP,R3_ZIP_HASH)
    with zipfile.ZipFile(HOME/R3_ZIP) as z,zipfile.ZipFile(HOME/r3["EVIDENCE"]) as prior:
        need(z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==42,"R3 archive integrity")
        r=json.loads(z.read("candidate_report.json"));data=z.read("candidate.py")
        need(r["status"]=="S04_R3_INDEXED_SCORING_CANDIDATE_PASSED" and not r["errors"] and r["protected_inputs_preserved"] is True and r["application_patches"]==0 and r["production_activation"]=="NO-GO","R3 approval")
        need(r["original_sha256"]==OLD and r["candidate_sha256"]==NEW==sha(data) and data==r3["candidate"]() and r["r2_authority_sha256"]==r3["REPORT_HASH"] and r["r2_evidence_sha256"]==r3["EVIDENCE_HASH"],"R3 source lineage")
        need(enc(r["runs"])==enc(report["runs"]) and enc(r["controls"])==enc(report["controls"]) and len(r["runs"])==40 and len(r["controls"])==10 and all(x["rejected"] for x in r["controls"]),"R3 exact replay authority")
        names={"outputs/"+x["case"]+"/"+x["mode"]+".json" for x in r["runs"]}
        need(set(z.namelist())==names|{"candidate.py","candidate_report.json"} and set(prior.namelist())==names,"R3 output inventory")
        for row in r["runs"]:
            n="outputs/"+row["case"]+"/"+row["mode"]+".json";b=z.read(n)
            need(sha(b)==row["output_sha256"] and b==prior.read(n),"R3 output drift "+n)
        reduction,passed=gate(r["benchmarks"]);need(passed and abs(reduction-r["aggregate_scoring_reduction_fraction"])<1e-12,"R3 measured acceptance gate")
        need(r["acceptance_gate"]=={"minimum_aggregate_reduction":.20,"max_individual_slowdown_fraction":.10,"max_added_traced_peak_bytes":2*1048576},"R3 gate authority")
    return r,data
def check_archive(out):
    with zipfile.ZipFile(out) as z,zipfile.ZipFile(HOME/R3_ZIP) as a:
        need(z.testzip() is None and set(z.namelist())=={n for n in a.namelist() if n.startswith("outputs/")} and all(z.read(n)==a.read(n) for n in z.namelist()),"Installed output archive drift")
def child(out,backup,mhash):
    r3=load_r3();m=json.loads(pin(backup/"backup_manifest.json",mhash))
    need(m["project_root"]==str(ROOT) and m["target"]==TARGET and m["original_sha256"]==OLD and m["candidate_sha256"]==NEW and m["r3_evidence_sha256"]==R3_ZIP_HASH,"Backup manifest authority")
    fixed={Path(p):v for p,v in m["protected_fingerprints"].items()}
    need(fixed[ROOT/TARGET]==NEW and fixed[ROOT/R3]==R3_HASH and fixed[HOME/R3_ZIP]==R3_ZIP_HASH,"Installed authority")
    def verify():
        for p,v in fixed.items():pin(p,v)
        need({p.name for p in (ROOT/"backend/server/data/semantic_vocab").glob("*.json")}==set(m["vocabulary_files"]),"Vocabulary inventory changed")
    verify()
    pin(ROOT/r3["R2"],r3["R2_HASH"]);r2=runpy.run_path(str(ROOT/r3["R2"]))
    pin(ROOT/r2["R1"],r2["R1_HASH"]);h=runpy.run_path(str(ROOT/r2["R1"]))
    pin(ROOT/h["BASE"],h["BASE_HASH"]);q=runpy.run_path(str(ROOT/h["BASE"]))
    cert=json.loads(pin(HOME/q["S03_REPORT"],q["S03_HASH"]))
    report=json.loads(pin(HOME/r3["REPORT"],r3["REPORT_HASH"]))
    approved,data=approval(r3,report)
    installed=pin(ROOT/TARGET,NEW);need(installed==data,"Exact installed candidate bytes")
    old=pin(backup/Path(TARGET).name,OLD)
    original=h["module"](old,backup/Path(TARGET).name);ns=h["module"](installed,ROOT/TARGET);logical=runpy.run_path(str(ROOT/h["LOGICAL"]))
    say("PASS | fresh interpreter loaded exact installed indexed S04 and original backup")
    with zipfile.ZipFile(HOME/q["S01_ZIP"]) as a,zipfile.ZipFile(HOME/q["S02_ZIP"]) as b,zipfile.ZipFile(HOME/q["S03_ZIP"]) as c,zipfile.ZipFile(HOME/h["BASE_ZIP"]) as base,zipfile.ZipFile(HOME/r2["APPROVED"]) as prior,zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        need(all(x.testzip() is None for x in (a,b,c,base,prior)),"Input archive integrity")
        rows,controls,resources=r2["replay"](h,q,cert,ns,logical,a,b,c,base,prior,z)
        measures=r3["benchmark"](original,ns,cert,a,b,c)
    check_archive(out);verify()
    reduction,passed=gate(measures)
    need(enc(rows)==enc(approved["runs"]) and enc(controls)==enc(approved["controls"]),"Installed results differ from R3")
    result={"runs":rows,"controls":controls,"resources":resources,"benchmarks":measures,"aggregate_scoring_reduction_fraction":reduction,"resource_gate_passed":passed,"candidate_sha256":NEW,"evidence_sha256":sha(out.read_bytes()),"errors":[]}
    write(backup/"installed_result.json",enc(result))
    need(passed,"Installed scoring did not reproduce required resource gate")
    say("PASS | all 40 exact outputs, 10 controls, S05 intake and resource gate")
    return 0
def main():
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f");target=ROOT/TARGET
    need(target.is_file() and target.resolve()==target and not target.is_symlink(),"Unsafe target path")
    backup=HOME/("S04_R4_BACKUP_"+stamp);out=HOME/("S04_R4_INSTALLED_REGRESSION_EVIDENCE_"+stamp+".zip");report_path=HOME/("S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_"+stamp+".json")
    lock=HOME/".LinkCraftor_S04_R4_install.lock";write(lock,str(ROOT).encode())
    changed=False;rollback=False;err=None;r2=None
    try:
        r3=load_r3();r2,h,q,cert,fixed,verify,report,old=r3["prepare"]()
        approved,data=approval(r3,report)
        fixed.update({ROOT/R3:R3_HASH,HOME/R3_ZIP:R3_ZIP_HASH,Path(__file__).resolve():sha(Path(__file__).read_bytes())});verify()
        need(pin(target,OLD)==old,"Exact R2 original bytes")
        compile(data,str(target),"exec")
        backup.mkdir(exist_ok=False);write(backup/target.name,old);pin(backup/target.name,OLD)
        m=enc({"project_root":str(ROOT),"target":TARGET,"original_sha256":OLD,"candidate_sha256":NEW,"r3_evidence_sha256":R3_ZIP_HASH,"protected_fingerprints":{str(p):v for p,v in {**fixed,target:NEW}.items()},"vocabulary_files":sorted(p.name for p in (ROOT/"backend/server/data/semantic_vocab").glob("*.json"))})
        write(backup/"backup_manifest.json",m);pin(backup/"backup_manifest.json",sha(m))
        say("PASS | R3 authority, protected inputs and exact recovery backup: "+str(backup))
        pin(target,OLD);changed=True;r2["replace"](target,data);pin(target,NEW)
        say("PASS | installed exact accepted indexed scorer")
        cache=backup/"isolated_pycache";cache.mkdir();env=os.environ.copy();env["PYTHONPYCACHEPREFIX"]=str(cache)
        proc=subprocess.run([sys.executable,"-B","-u",str(Path(__file__).resolve()),"--qualify-installed",str(out),str(backup),sha(m)],cwd=str(ROOT),env=env)
        need(proc.returncode==0 and out.is_file(),"Fresh installed qualification failed")
        result=json.loads((backup/"installed_result.json").read_bytes())
        reduction,passed=gate(result["benchmarks"])
        need(result["candidate_sha256"]==NEW and result["evidence_sha256"]==sha(out.read_bytes()) and result["resource_gate_passed"] is True and passed and abs(reduction-result["aggregate_scoring_reduction_fraction"])<1e-12 and not result["errors"] and enc(result["runs"])==enc(approved["runs"]) and enc(result["controls"])==enc(approved["controls"]),"Installed result authority")
        check_archive(out);fixed[target]=NEW;verify();pin(backup/target.name,OLD)
        final={**result,"status":"S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_PASSED","original_sha256":OLD,"r2_authority_sha256":r3["REPORT_HASH"],"r3_evidence_sha256":R3_ZIP_HASH,"installed_fingerprints":{**report["installed_fingerprints"],TARGET:NEW},"upstream_exclusions":report["upstream_exclusions"],"installed":True,"protected_inputs_preserved":True,"reader_certification_preserved":True,"s01_certification_preserved":True,"s02_certification_preserved":True,"s03_certification_preserved":True,"s05_source_preserved":True,"application_patches":1,"rollback_completed":False,"backup_directory":str(backup),"installed_evidence":str(out),"production_activation":"NO-GO","scope":approved["scope"],"capability_scope":report["scope"],"persistence_activated":False}
        write(report_path,enc(final))
    except BaseException as ex:
        err=repr(ex);traceback.print_exc()
        if changed:
            try:
                current=sha(target.read_bytes())
                if current==NEW:r2["replace"](target,pin(backup/target.name,OLD));pin(target,OLD);rollback=True
                elif current==OLD:rollback=True
                else:raise RuntimeError("Unexpected source change; preserve backup for review")
            except BaseException as rb:err+="; ROLLBACK REVIEW: "+repr(rb);traceback.print_exc()
        if not report_path.exists():write(report_path,enc({"status":"S04_R4_REVIEW_REQUIRED","errors":[err],"application_patch_attempted":changed,"rollback_completed":rollback,"backup_directory":str(backup),"production_activation":"NO-GO"}))
    finally:lock.unlink()
    if err is None:
        say("STATUS: S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_PASSED")
        say(f"REPLAY: 40/40 | CONTROLS: 10/10 | BENCHMARKS: 4/4 | SCORING REDUCTION: {reduction*100:.2f}%")
        say("READER, S01, S02, S03 AND S05 SOURCE PRESERVED: YES | APPLICATION PATCHES: 1")
        say("EVIDENCE: "+str(out));say("EVIDENCE SHA256: "+sha(out.read_bytes()))
    else:say("STATUS: S04_R4_REVIEW_REQUIRED");say("ROLLBACK COMPLETED: "+str(rollback))
    say("REPORT: "+str(report_path));say("REPORT SHA256: "+sha(report_path.read_bytes()));say("PRODUCTION ACTIVATION: NO-GO")
    return 0 if err is None else 1
if __name__=="__main__":
    if len(sys.argv)==5 and sys.argv[1]=="--qualify-installed":
        out=Path(sys.argv[2]).resolve();backup=Path(sys.argv[3]).resolve()
        need(out.parent==HOME and out.name.startswith("S04_R4_INSTALLED_REGRESSION_EVIDENCE_") and out.suffix==".zip" and backup.parent==HOME and backup.name.startswith("S04_R4_BACKUP_"),"Unexpected qualification paths")
        sys.exit(child(out,backup,sys.argv[4]))
    need(len(sys.argv)==1,"Unexpected invocation");sys.exit(main())

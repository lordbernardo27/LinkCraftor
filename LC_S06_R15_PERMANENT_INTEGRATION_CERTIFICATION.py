"""Install only the exact R9 reader and R7 relational candidates; fail closed."""
import hashlib,json,os,sys,runpy,zipfile,tempfile,subprocess,traceback
from pathlib import Path
from datetime import datetime

ROOT=Path.cwd().resolve(); HOME=Path.home().resolve()
B="backend/server/semantic_intelligence/"
PROD=B+"article_linguistic_evidence_v2.py"; S06=B+"relational_intelligence_v1.py"
OLD={PROD:"1639fd719aad790b9ed8afaab3abb3627ebb7b690d69918b0e839feeeedf6047",S06:"07fdd1470297c39836a7675ffa9a2d733843ba14e38e72483410e9609639ad82"}
NEW={PROD:"8ab1af2a6af3071c67154aadcc7d13eff30109bd326ef90da3132c03efa47634",S06:"5fecd167cf68eb717c80c004d13f83ac1b60c48e1519ed01d3a3ea0b5ac4f209"}
R14="S06_R14_RESOURCE_EFFICIENCY_EVIDENCE_20261225_232532_199406.zip"
R14_HASH="ea315e799260cd3e6276e6cf9baabf65df2c2582a587aa0987876f1d200e16bd"
H14="LC_S06_R14_RESOURCE_EFFICIENCY_QUALIFICATION.py"
H14_HASH="56b4ae5d53d129371430ed810681f6f5af3e3d3f677abd1ae86ae30c8848cf0a"
S05="LC_S05_R7_PERMANENT_INTEGRATION_CERTIFICATION.py"
S05_HASH="666d8a42a8c33a7bc4acec631f14574b567819d703697ab5c957566bc513acb7"
S05_REPORT="S05_R7_PERMANENT_INTEGRATION_CERTIFICATION_20261224_144127_197183.json"
S05_REPORT_HASH="49c13f8e49970e80f7d9848e704b3ce07c0165d707867f9cbe9358dc1adad0ea"
R9="S06_R9_CROSS_PARAGRAPH_READER_CANDIDATE_EVIDENCE_20261225_155744_276956.zip"
R9_HASH="3bc80b37c304fe54ae14d98fc367a45ba4674de8dc9f06c47ab32a21f8694889"
R7="S06_R7_COORDINATION_SCOPE_CANDIDATE_EVIDENCE_20261225_152837_736053.zip"
R7_HASH="0acf04a31f1f953f58a197dc723166ec6771d92443058a1c47d3fbbe01637e13"
R8="S06_R8_UPSTREAM_CONTEXT_AUTHORITY_EVIDENCE_20261225_153908_133634.zip"
R8_HASH="5e53fd0a32df5b389084600db20c301e0bb16521f8c51be0b929e7ca7a3cee02"
MANIFEST="F7_QUALIFIED_CORPUS_EXECUTION_MANIFEST_20261215_222701_573161.json"
MANIFEST_HASH="3a1519b864b18a1bcfcb436294b02bb3dd14f8283bd17a23e96355bc30b60b37"

def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch "+str(p));return b
def say(s):print(s,flush=True)
def write(p,b):
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
def replace(p,b,expected):
    pin(p,expected)
    fd,tmp=tempfile.mkstemp(prefix=".s06_r15_",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
        os.chmod(tmp,p.stat().st_mode);pin(p,expected);os.replace(tmp,p);pin(p,sha(b))
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def exact_archive(z,hashes, extras):
    need(z.testzip() is None and len(z.namelist())==len(hashes)+len(extras) and set(z.namelist())==set(hashes)|set(extras),"Archive inventory")
    for n,h in hashes.items():need(sha(z.read(n))==h,"Member digest "+n)
def resource_authority():
    pin(HOME/R14,R14_HASH)
    with zipfile.ZipFile(HOME/R14) as z:
        r=json.loads(z.read("report.json"));exact_archive(z,r["member_sha256"],{"report.json"})
        need(r["status"]=="S06_R14_RESOURCE_EFFICIENCY_BASELINE_RECORDED" and not r["errors"] and r["protected_inputs_preserved"] is True
             and r["candidate_installed"] is False and r["application_patches"]==0 and r["production_activation"]=="NO-GO"
             and r["reader_candidate_sha256"]==NEW[PROD] and r["relational_candidate_sha256"]==NEW[S06],"R14 authority")
        need(len(r["real_replays"])==8 and len({x["case"] for x in r["real_replays"]})==8 and all(x["exact_R13"] for x in r["real_replays"]),"R14 real articles")
        need([x["logical_claims"] for x in r["stress_measurements"]]==[25,50,100,200] and all(x["candidate_count"]==x["logical_claims"] for x in r["stress_measurements"]),"R14 stress")
        need(all(x["repeat_exact"] and x["roundtrip_exact"] and x["s07_intake_accepted"] for x in r["real_replays"]+r["stress_measurements"]),"R14 regression flags")
        for row in r["stress_measurements"]:
            x=json.loads(z.read("stress/"+row["case"]+".json"))
            need(x["measurement"]==row and sha(enc(x["output"]))==row["output_sha256"],"R14 stress output")
    return r
def sources(installed):
    pin(ROOT/S05,S05_HASH);s=runpy.run_path(str(ROOT/S05))
    expected=json.loads(pin(HOME/S05_REPORT,S05_REPORT_HASH))["installed_fingerprints"]
    if installed:s["prepare"].__globals__["NEW"].update(NEW)
    inv,verify,_,_=s["prepare"](True)
    need(inv==dict(expected,**(NEW if installed else {})),"Protected installed source inventory")
    return inv,verify
def corpus_check():
    m=json.loads(pin(HOME/MANIFEST,MANIFEST_HASH))["qualified_documents"]
    need(len(m)==2312 and len({(v["workspace_id"],v["document_id"]) for v in m})==2312,"Corpus manifest")
    for row in m:
        for name,h in (("record_path","record_sha256"),("body_ref","body_file_sha256")):
            p=(ROOT/row[name]).resolve();need(p.is_relative_to(ROOT),"Corpus path");pin(p,row[h])
def candidates():
    for p,h in ((HOME/R9,R9_HASH),(HOME/R7,R7_HASH),(ROOT/H14,H14_HASH),(ROOT/S05,S05_HASH)):pin(p,h)
    resource_authority()
    with zipfile.ZipFile(HOME/R9) as a,zipfile.ZipFile(HOME/R7) as b:
        raw={PROD:a.read("reader_candidate.py"),S06:b.read("candidate.py")}
        for k,v in raw.items():need(sha(v)==NEW[k],"Candidate hash "+k);compile(v,k,"exec")
    return raw
def rewrite(text,old,new):
    need(text.count(old)==1,"R14 exact harness anchor drift: "+old[:100])
    return text.replace(old,new,1)

def installed_resource_child(out):
    # Reuse the exact accepted R14 regression harness with only its source
    # authority, candidate loading, and output destination adapted to installed
    # bytes. The native intelligence algorithms and test inputs are unchanged.
    text=pin(ROOT/H14,H14_HASH).decode()
    text=rewrite(text,'    s05=runpy.run_path(str(ROOT/S05))',
        '    s05=runpy.run_path(str(ROOT/S05))\n    s05["prepare"].__globals__["NEW"].update(R15_NEW)')
    text=rewrite(text,'installed==s05cert["installed_fingerprints"] and installed[PROD]==OLD_HASH',
        'installed==dict(s05cert["installed_fingerprints"],**R15_NEW) and installed[PROD]==R15_NEW[PROD]')
    text=rewrite(text,'    rel=h4["load"](relraw)',
        '    need(pin(ROOT/s05["S06"],R15_NEW[s05["S06"]])==relraw,"Installed relational bytes")\n    rel=runpy.run_path(str(ROOT/s05["S06"]))')
    text=rewrite(text,'    c={"__name__":"s06_r13_isolated_reader_candidate","__file__":str(ROOT/PROD)}\n    exec(compile(raw,str(ROOT/PROD),"exec"),c)',
        '    need(pin(ROOT/PROD,R15_NEW[PROD])==raw and Path(prod.__file__).resolve()==(ROOT/PROD).resolve(),"Installed reader bytes")\n    c=vars(prod)')
    text=rewrite(text,'    result=HOME/("S06_R14_RESOURCE_EFFICIENCY_EVIDENCE_"+stamp+".zip")','    result=R15_OUT')
    # Re-run actual physical reader against four canonical articles and verify
    # fresh linguistic evidence equals full-corpus R10 and prior R13 authority.
    hook='''        fresh_readers={}
        for did,m in docs_by_id.items():
            captured=[]
            original=reader.read_semantic_ready_article_v1
            def capture(*args,**kwargs):
                v=original(*args,**kwargs);captured.append(v);return v
            try:
                reader.read_semantic_ready_article_v1=capture
                qualified=ns["qualify"](q,prod,reader,entity,repo,m)
            finally:reader.read_semantic_ready_article_v1=original
            need(len(captured)==1 and qualified["evidence_sha256"]==rr[(m["workspace_id"],did)]["evidence_sha256"],"Fresh installed reader authority")
            fresh_readers[did]=captured[0]
            say("PASS | fresh installed canonical reader | "+did)
        R15_NATIVE(fixed,rel,prod,entity,measure,save,raw,relraw)
'''
    text=rewrite(text,'        for row in r13["runs"]:',hook+'        for row in r13["runs"]:')
    text=rewrite(text,'                actual=json.loads(old.read("cases/"+did+"/reader.json"))',
        '                actual=fresh_readers[did]')
    text=rewrite(text,'m,final=measure(actual,body,mode,expected,row);m.update(case=label,exact_R13=True)',
        'm,final=measure(actual,body,mode,expected);m.update(case=label,exact_R13=True)')
    text=rewrite(text,'S06_R14_RESOURCE_EFFICIENCY_BASELINE_RECORDED','S06_R15_INSTALLED_REGRESSION_PASSED')
    text=rewrite(text,'status.endswith("BASELINE_RECORDED")','status=="S06_R15_INSTALLED_REGRESSION_PASSED"')
    text=rewrite(text,'"application_patches":0,"candidate_installed":False','"application_patches":0,"candidate_installed":True')
    # Final output hashes (not volatile timing) must equal R14.
    text=rewrite(text,'        verify_all()\n        status=', '        R15_COMPARE(cases,stress)\n        verify_all()\n        status=')
    # Stress uses prod directly, not an in-memory substitute.
    text=rewrite(text,'                try:\n                    prod.build_article_linguistic_evidence_v2=c["build_article_linguistic_evidence_v2"]\n                    actual=s01["synthetic"](struct,prod,"s06_r14_"+label,"Equipment operation",body)\n                finally:prod.build_article_linguistic_evidence_v2=original_producer',
        '                actual=s01["synthetic"](struct,prod,"s06_r14_"+label,"Equipment operation",body)')
    ns={"__name__":"s06_r15_installed_harness","__file__":str(ROOT/H14),"R15_NEW":NEW,"R15_OUT":out,
        "R15_NATIVE":native_regressions,"R15_COMPARE":compare_resources}
    exec(compile(text,str(ROOT/H14),"exec"),ns)
    return ns["main"]()

def compare_resources(cases,stress):
    r=resource_authority()
    for group,old in ((cases,r["real_replays"]),(stress,r["stress_measurements"])):
        expected={x["case"]:x for x in old};need(len(group)==len(expected),"Installed resource replay count")
        for x in group:
            y=expected[x["case"]]
            for k in ("output_sha256","logical_claims","candidate_count","representative_count","json_bytes","gzip_bytes"):
                need(x[k]==y[k],"Installed resource output differs "+x["case"]+" "+k)
    say("PASS | all 12 installed resource output fingerprints match R14")

def native_regressions(fixed,rel,prod,entity,measure,save,raw,relraw):
    import copy
    from contextlib import ExitStack
    def helper(name,h):
        p=ROOT/name;fixed[p]=h;pin(p,h);return runpy.run_path(str(p))
    def evidence(name,h):
        p=HOME/name;fixed[p]=h;pin(p,h);return p
    h7=helper("LC_S06_R7_COORDINATION_SCOPE_QUALIFICATION.py","e3132d50a146b732bb73e90985a2b41d0c4b58a9a203623b8e230cc7bf6bd8ab")
    h6=helper(h7["H6"],h7["H6_HASH"]);h5=helper(h7["H5"],h7["H5_HASH"])
    h3=helper(h6["H3"],h6["H3_HASH"]);h4probe=helper(h6["H4SCRIPT"],h6["H4SCRIPT_HASH"])
    h2=helper(h3["HELPER"],h3["HELPER_HASH"]);h1=helper(h2["R1"],h2["R1_HASH"])
    s07=helper(h1["S07"],h1["S07_HASH"])
    h4=helper("LC_S05_R4_ZERO_CLAIM_COMPATIBILITY_QUALIFICATION.py","5bdf9f93fb8a815b3424ae150c1ee3ffadab1426d3022a08b29b669cd319d0f9")
    oldload=h4["load"]
    h4["load"]=lambda b:rel if sha(b)==NEW[S06] else oldload(b)
    fn=h3["qualify"];fn.__globals__["candidate"]=lambda _:relraw;fn.__globals__["R3_HASH"]=sha(relraw)
    r6file=evidence(h7["R6"],h7["R6_HASH"])
    r4file=evidence(h6["R4"],h6["R4_HASH"])
    r8file=evidence(R8,R8_HASH)
    rows_native=[];controls=[]
    with ExitStack() as stack:
        z7=stack.enter_context(zipfile.ZipFile(evidence(R7,R7_HASH)))
        z9=stack.enter_context(zipfile.ZipFile(evidence(R9,R9_HASH)))
        z8=stack.enter_context(zipfile.ZipFile(r8file))
        z6=stack.enter_context(zipfile.ZipFile(r6file))
        z4=stack.enter_context(zipfile.ZipFile(r4file))
        zz={k:stack.enter_context(zipfile.ZipFile(evidence(n,h))) for k,(n,h) in h3["ARCHIVES"].items()}
        a7=json.loads(z7.read("report.json"));a9=json.loads(z9.read("report.json"));a8=json.loads(z8.read("report.json"))
        exact_archive(z8,a8["fixture_evidence_hashes"],{"report.json"})
        exact_archive(z9,a9["fixture_evidence_hashes"],{"report.json","reader_candidate.py"})
        need(z9.read("reader_candidate.py")==raw and z7.read("candidate.py")==relraw,"Exact accepted candidate evidence")
        old3={x["case"]:x["output_sha256"] for x in a7["r3_regressions"]["cases"]}
        prior,_=fn(zz,h2,h1,h4,s07)
        need(len(prior["cases"])==124 and all(old3[x["case"]]==x["output_sha256"] for x in prior["cases"]) and prior["controls"]==a7["r3_regressions"]["controls"] and len(prior["controls"])==19,"R7 legacy and grounded regression")
        rows4=h5["replay_r4"](z4,h4probe,h1,s07,rel)
        rows6=h7["replay6"](z6,h6,h1,s07,rel)
        for rows,key,count in ((rows4,"r4_runs",60),(rows6,"r6_runs",42)):
            expected={(x["case"],x["mode"]):x["output_sha256"] for x in a7[key]}
            need(len(rows)==count and all(expected[(x["case"],x["mode"])]==x["output_sha256"] for x in rows),"R7 regression "+key)
        say("PASS | installed R7 exact: 226/226 | controls: 19/19")
        native=prod.native._load_linguistic_model()
        def fresh(original):
            result=copy.deepcopy(original)
            title=result["article_linguistic_evidence"]["reading_units"][0]["text"]
            model=result["semantic_reading_model"];before=enc(model)
            result["article_linguistic_evidence"]=prod.build_article_linguistic_evidence_v2(title=title,semantic_reading_model=model)
            need(enc(model)==before,"Reader model mutation")
            return result,title
        for row in a9["rows"]:
            group,name=row["group"],row["case"]
            if group=="REAL_READER":
                x=json.loads(zz["s01"].read(name))
                actual,_=fresh(x);need(actual==x,"R9 actual reader replay "+name)
                continue
            if group=="R8":
                x=json.loads(z8.read("fixtures/"+name+".json"))
                accepted=json.loads(z9.read("r8/"+name+".json"))
                actual,title=fresh(x["reader"])
                need(actual==accepted["reader"],"R9 reader exact "+name)
                audits=actual["article_linguistic_evidence"].get("contextual_dependency_recoveries",[])
                need(len(audits)==row["recoveries"],"Contextual recovery count")
                if audits:
                    for kind in ("wrong_hash","missing_context_unit","changed_projected_token"):
                        bad=copy.deepcopy(actual["article_linguistic_evidence"]);au=bad["contextual_dependency_recoveries"][0]
                        if kind=="wrong_hash":au["context_sha256"]="0"*64
                        elif kind=="missing_context_unit":au["context_unit_ids"].pop()
                        else:au["projected_tokens"][0]["text"]="INVALID"
                        try:prod.validate_article_linguistic_evidence_v2(title=title,semantic_reading_model=actual["semantic_reading_model"],evidence=bad)
                        except ValueError:controls.append({"case":name,"name":kind,"rejected":True})
                        else:raise RuntimeError("Context tamper accepted "+kind)
                    units=actual["article_linguistic_evidence"]["reading_units"]
                    docs=list(native.pipe([u["text"] for u in units],batch_size=8,n_process=1))
                    idx=next(j for j,u in enumerate(units) if u["unit_id"]==audits[0]["unit_id"])
                    for kind in ("different_section","heading","nonadjacent"):
                        altered=copy.deepcopy(units)
                        if kind=="different_section":altered[idx-1]["section_id"]="NEGATIVE_CONTROL"
                        elif kind=="heading":altered[idx-1]["region"]="HEADING"
                        else:altered[idx-1]["native_block_index"]-=1
                        result,found=prod.recover_contextual_dependency_docs_v1(native,altered,docs)
                        need(not found and all(a is b for a,b in zip(result,docs)),"Context boundary "+kind)
                        controls.append({"case":name,"name":kind,"rejected":True})
                for run in row["runs"]:
                    mode=run["mode"];expected=enc(accepted[mode]["output"])
                    need(sha(expected)==run["output_sha256"],"R9 output authority")
                    m,_=measure(actual,x["body"],mode,expected)
                    rows_native.append({"group":group,"case":name,"mode":mode,"status":run["status"],"output_sha256":m["output_sha256"]})
            elif group=="R6":
                accepted=json.loads(z9.read("r6/"+name+".json"))
                for run in row["runs"]:
                    mode=run["mode"];x=json.loads(z6.read("fixtures/"+name+"/"+mode+".json"))
                    actual,_=fresh(x["reader"]);need(actual==x["reader"],"R6 reader changed")
                    expected=enc(accepted[mode]);need(sha(expected)==run["output_sha256"],"R9 R6 output authority")
                    m,_=measure(actual,x["body"],mode,expected)
                    rows_native.append({"group":group,"case":name,"mode":mode,"status":run["status"],"output_sha256":m["output_sha256"]})
            else:raise RuntimeError("Unexpected R9 group")
            say("PASS | installed contextual native replay | "+group+" "+name)
        need(len(rows_native)==74 and sum(x["status"]=="RECOVERED" for x in rows_native)==4 and sum(x["status"]=="UPSTREAM_ABSTENTION" for x in rows_native)==4,"R9 coverage")
        need(controls==a9["controls"] and len(controls)==12,"R9 control inventory")
        save("installed_semantic_regression.json",{"r7_cases":prior["cases"],"r7_r4":rows4,"r7_r6":rows6,"r7_controls":prior["controls"],
             "r9_native_runs":rows_native,"r9_controls":controls,"r9_real_reader_cases":4,"isolated_ambiguity_limit_preserved":True})
    say("PASS | installed reader contextual runs: 74/74 | controls: 12/12")

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project Python -B required")
    need(not HOME.is_relative_to(ROOT),"Evidence home must be outside project")
    if len(sys.argv)==5 and sys.argv[1]=="--installed-child":
        backup=Path(sys.argv[2]);manifest=json.loads(pin(backup/"manifest.json",sys.argv[3]))
        need(manifest["root"]==str(ROOT) and manifest["original"]==OLD and manifest["candidate"]==NEW and manifest["r14_sha256"]==R14_HASH,"Backup authority")
        for k,h in OLD.items():pin(backup/k,h)
        return installed_resource_child(Path(sys.argv[4]))
    need(len(sys.argv)==1,"Unexpected arguments")
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup=HOME/("S06_R15_BACKUP_"+stamp);out=HOME/("S06_R15_INSTALLED_REGRESSION_EVIDENCE_"+stamp+".zip")
    report=HOME/("S06_R15_PERMANENT_INTEGRATION_CERTIFICATION_"+stamp+".json")
    lock=HOME/".LinkCraftor_S06_R15_install.lock"
    owned=False;transaction=False;installed=False;rollback=False;errors=[];rollback_errors=[];inv={};summary={}
    try:
        write(lock,enc({"root":str(ROOT),"pid":os.getpid(),"backup":str(backup)}));owned=True
        raw=candidates();prior,verify_old=sources(False);corpus_check()
        backup.mkdir()
        for k,h in OLD.items():
            p=backup/k;p.parent.mkdir(parents=True,exist_ok=True);write(p,pin(ROOT/k,h));pin(p,h)
        manifest=enc({"root":str(ROOT),"original":OLD,"candidate":NEW,"r14_sha256":R14_HASH,"protected_original_sources":prior})
        write(backup/"manifest.json",manifest);pin(backup/"manifest.json",sha(manifest))
        verify_old();say("PASS | exact candidate authority, corpus and recovery backup: "+str(backup))
        transaction=True
        for k,v in raw.items():replace(ROOT/k,v,OLD[k])
        inv,verify_new=sources(True)
        say("PASS | exact qualified reader and S06 installed")
        env=dict(os.environ,PYTHONPYCACHEPREFIX=str(backup/"fresh_pycache"))
        p=subprocess.run([sys.executable,"-B","-u",str(Path(__file__).resolve()),"--installed-child",str(backup),sha(manifest),str(out)],cwd=ROOT,env=env)
        need(p.returncode==0,"Fresh installed regression failed")
        with zipfile.ZipFile(out) as z:
            summary=json.loads(z.read("report.json"));exact_archive(z,summary["member_sha256"],{"report.json"})
            need(summary["status"]=="S06_R15_INSTALLED_REGRESSION_PASSED" and summary["candidate_installed"] is True and not summary["errors"],"Installed resource authority")
            compare_resources(summary["real_replays"],summary["stress_measurements"])
            a=json.loads(z.read("installed_semantic_regression.json"))
            need(len(a["r7_cases"])==124 and len(a["r7_r4"])==60 and len(a["r7_r6"])==42 and len(a["r7_controls"])==19
                 and len(a["r9_native_runs"])==74 and len(a["r9_controls"])==12 and a["isolated_ambiguity_limit_preserved"] is True,"Installed semantic regression authority")
        verify_new();corpus_check()
        for k,h in OLD.items():pin(backup/k,h)
        installed=True
    except BaseException as exc:
        errors.append(repr(exc));traceback.print_exc()
        if transaction:
            for k,h in OLD.items():
                try:
                    b=pin(backup/k,h);current=sha((ROOT/k).read_bytes())
                    if current==NEW[k]:replace(ROOT/k,b,NEW[k])
                    else:need(current==h,"Unknown concurrent source change; refusing overwrite "+k)
                except BaseException as ex:rollback_errors.append(repr(ex));traceback.print_exc()
            try:
                sources(False);corpus_check();rollback=not rollback_errors
            except BaseException as ex:rollback_errors.append(repr(ex));traceback.print_exc()
    finally:
        if owned:
            try:lock.unlink()
            except OSError as ex:errors.append("Lock cleanup: "+repr(ex))
    status="S06_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" if installed and not errors else "S06_R15_TARGETED_REVIEW_REQUIRED"
    result={"status":status,"installed":installed,"installed_fingerprints":inv if installed else {},"protected_inputs_preserved":installed,
            "original_fingerprints":OLD,"candidate_fingerprints":NEW,"backup":str(backup),"rollback_completed":rollback,
            "errors":errors,"rollback_errors":rollback_errors,"application_patches":2 if installed else None,
            "r14_sha256":R14_HASH,"r7_exact_replays":226 if installed else None,"r9_native_replays":74 if installed else None,
            "controls":31 if installed else None,"resource_replays":12 if installed else None,"fresh_canonical_reader_cases":4 if installed else None,
            "full_corpus_candidate_proof_reconciled":installed,"isolated_ambiguity_limit_preserved":True,
            "evidence":str(out) if out.exists() else None,"evidence_sha256":sha(out.read_bytes()) if out.exists() else None,"production_activation":"NO-GO"}
    write(report,enc(result));say("STATUS: "+status)
    if installed:say("R7: 226/226 | R9: 74/74 | CONTROLS: 31/31 | R14: 12/12 | FRESH REAL READER: 4/4")
    say("ROLLBACK COMPLETED: "+str(rollback)+" | ERRORS: "+str(len(errors))+" | ROLLBACK ERRORS: "+str(len(rollback_errors)))
    say("REPORT: "+str(report));say("REPORT SHA256: "+sha(report.read_bytes()))
    if out.exists():say("EVIDENCE: "+str(out));say("EVIDENCE SHA256: "+sha(out.read_bytes()))
    say("PRODUCTION ACTIVATION: NO-GO")
    return 0 if status.endswith("_PASSED") else 2
if __name__=="__main__":sys.exit(main())

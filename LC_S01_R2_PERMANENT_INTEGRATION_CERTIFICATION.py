"""S01 R2: guarded permanent installation and exact installed-output regression."""
import os, tempfile, subprocess, shutil, io, copy, hashlib, json, runpy, sys, time, traceback, zipfile, importlib, importlib.metadata as metadata
from pathlib import Path
from datetime import datetime
from collections import Counter

ROOT=Path.cwd().resolve(); HOME=Path.home()
ARCHIVE="S01_ENTITY_CONCEPT_SOURCE_EVIDENCE_20261221_000046_761134.zip"
ARCHIVE_HASH="e31ea2c8e474482fca55c742c53669cebfd40b9e9de65e8527efeb20804e90d9"
F76="LC_F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION.py"
F76_HASH="717c1864dd64bb4e924194850fe96a0fc3da29c96623f772c4ffaf0d499537bb"
REPORT="F7_6_R1_STRUCTURAL_AUTHORITY_CERTIFICATION_20261220_204945_629407.json"
REPORT_HASH="53a3e6cc06ca9eb769f889096fae06044410347795ae61f38df3d71015f18c16"
PHRASE="backend/server/semantic_intelligence/phrase_neighborhood_intelligence_v1.py"
PHRASE_HASH="da4333834e5bb51b11f1c3a100ef2fe13e5b1ce6e2236b33ba2a59bdb5aac467"
VOCAB=ROOT/"backend/server/data/semantic_vocab"

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def say(s): print(s,flush=True)
def enc(x): return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x): return sha(enc(x))
def pinned(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b

# Hand-written, independent examples of exact expected article-local concepts.
# These are test observations, never persisted or submitted as real documents.
FIXTURES=[
("technology","Processor architecture","Apple designs processors. Apple develops integrated circuits. Integrated circuits improve computing performance.",["apple","integrated circuit"]),
("agriculture","Orchard management","Apple trees produce fruit. Apple trees require suitable soil. Orchard irrigation supports apple trees.",["apple tree","orchard irrigation"]),
("engineering","Renewable power","Solar panels convert sunlight into electricity. Solar panels supply battery storage. Battery storage balances electricity demand.",["solar panel","battery storage"]),
("finance","Company finance","Retained earnings support business expansion. Retained earnings finance new equipment. Profit margins vary across businesses.",["retained earning","profit margin"]),
("law","Contract terms","A licensing agreement defines usage rights. The licensing agreement includes termination provisions. Usage rights vary by contract.",["licensing agreement","usage right"]),
("automotive","Engine cooling","A radiator transfers heat. The radiator cools the engine coolant. Engine coolant circulates through the radiator.",["radiator","engine coolant"]),
("education","Learning assessment","Formative assessment identifies learning gaps. Formative assessment informs teaching. Learning gaps guide classroom interventions.",["formative assessment","learning gap"]),
("commerce","Inventory operations","Inventory turnover measures stock movement. Inventory turnover affects warehouse planning. Warehouse planning requires accurate stock records.",["inventory turnover","warehouse planning"]),
("travel","Rail transport","A railway station serves passengers. The railway station provides ticket services. Ticket services support rail travel.",["railway station","ticket service"]),
("science","Materials research","Graphene conducts electricity. Graphene has a hexagonal lattice. A hexagonal lattice determines material properties.",["graphene","hexagonal lattice"]),
("mixed_sense","Two meanings of Apple","Apple develops processors. Apple designs laptops. An apple is a fruit. Farmers harvest an apple. The company sells computers.",["apple"]),
("single_mention","Infrequent concepts","A tidal turbine converts ocean currents into electricity.",["tidal turbine","ocean current"]),
("insufficient","An update","It is here. Yes. No.",[]),
("source_offset","Energy storage","Energy storage\n  - Battery storage supports solar panels.\n  - Battery storage supports electricity supply.",["battery storage"]),
]

def synthetic(struct,prod,name,title,body):
    did="synthetic_s01_"+name
    lines=body.splitlines()
    if name=="source_offset":
        structure={"heading_map":[{"char_position":0,"heading":"Energy storage","level":1}]}
    else:
        blocks=[{"block_id":f"block_{i:06}","block_index":i,"block_type":"p","tag":"p","text":line,"text_sha256":sha(line.encode()),"word_count":len(line.split())} for i,line in enumerate(lines)]
        structure={"block_count":len(blocks),"blocks":blocks,"heading_count":0,"content_word_count":sum(b["word_count"] for b in blocks)}
    model=struct.read_semantic_article_v1(body,article_id=did,title=title,canonical_structure=structure)
    need(model["structure_source"]=="canonical_uucd" and model["validation"]["valid"],"Synthetic structure")
    ev=prod.build_article_linguistic_evidence_v2(title=title,semantic_reading_model=model)
    # Only a test handoff envelope, not an actual repository verification.
    return {"schema_version":"semantic_intelligence_runtime_reader_result_v1","status":"SEMANTIC_RUNTIME_READING_COMPLETE",
            "next_stage":"entity_and_concept_intelligence","workspace_id":"SYNTHETIC_TEST_ONLY","source_type":"website","source_id":did,
            "document_id":did,"body_ref":"TEST_ONLY_NOT_PERSISTED","content_hash":sha(body.encode()),
            "semantic_readiness":{"eligible":True,"readiness_status":"READY"},"body_verification":{"verification_status":"VERIFIED"},
            "semantic_reading_model":model,"article_linguistic_evidence":ev,
            "semantic_understanding_completed":False,"entity_concept_intelligence_performed":False,
            "final_domain_topic_reconciliation":{"status":"FINAL_INTERPRETATION_DEFERRED","topic_reconciled":False,"primary_topic_confirmed":False,"final_primary_topic":None,"interpretation_status":"DEFERRED_TO_INTELLIGENCE_LAYERS","semantic_understanding_completed":False}}

def evaluate(entity,phrase,actual,body,expected,mode):
    before=digest(actual)
    t=time.perf_counter()
    output=entity.run_entity_concept_intelligence_v1(actual)
    need(digest(actual)==before,"S01 altered reader input")
    objects=output["semantic_objects"]; full=output["complete_semantic_objects"]
    labels={x["canonical_text"] for x in objects}
    need(set(expected)<=labels,"Missing expected labels: "+str(set(expected)-labels))
    need(len(labels)==len(objects)==output["semantic_object_count"],"Duplicate selected identity")
    need(len(full)==output["eligible_object_count"] and len(full)-len(objects)==output["truncated_object_count"] and objects==full[:len(objects)],"Complete inventory reconciliation")
    need(len({tuple(x["semantic_identity_key"]) for x in full})==len(full),"Duplicate full identity")
    spans=0
    for obj in full:
        seen=set()
        need(obj["mention_count"]==len(obj["evidence"]) and obj["evidence"],"Mention count")
        for e in obj["evidence"]:
            a,b=e["article_start_char"],e["article_end_char"]
            need(type(a) is int and type(b) is int and 0<=a<b<=len(body) and body[a:b]==e["mention_text"],"Exact body span")
            need(e["source_kind"]=="CANONICAL_BODY" and e["reader_evidence_methods"],"Missing reader provenance")
            key=(e["block_id"],a,b)
            need(key not in seen,"Duplicate occurrence");seen.add(key);spans+=1
    need(output["document_id"]==actual["document_id"] and output["content_hash"]==actual["content_hash"],"Article binding")
    need(not any(v for k,v in output["processing_boundaries"].items() if k!="article_local_only"),"Intelligence boundary")
    name=actual["document_id"]
    if name.endswith("_mixed_sense"):
        matches=[x for x in full if x["normalized_identity"]=="apple"]
        need({x["semantic_kind"] for x in matches}=={"entity","concept"} and len(matches)==2,"Mixed sense separation")
    if name.endswith("_single_mention"):
        need(all(any(x["canonical_text"]==k and x["mention_count"]==1 for x in full) for k in expected),"Single mention evidence")
    if name.endswith("_insufficient"):
        need(not full and output["status"]=="ENTITY_CONCEPT_INTELLIGENCE_INSUFFICIENT_EVIDENCE" and output["next_stage"] is None,"Insufficient evidence behavior")
        try: phrase.validate_phrase_neighborhood_intake_v1(output)
        except phrase.PhraseNeighborhoodIntelligenceError: pass
        else: raise RuntimeError("Insufficient output accepted downstream")
        intake=None
    else:
        need(output["status"]=="ENTITY_CONCEPT_INTELLIGENCE_COMPLETE","Complete status")
        intake=phrase.run_phrase_neighborhood_intelligence_v1(output)
    need(digest(actual)==before,"Reader input changed after S02")
    return {"mode":mode,"elapsed_seconds":round(time.perf_counter()-t,3),"reparse_calls":0,"expected_exact_canonical_labels":expected,
            "expected_labels_present":expected,"expected_labels_missing":[],"object_count":len(objects),"eligible_object_count":len(full),
            "canonical_labels":sorted(labels),"article_span_count":spans,"incorrect_body_spans":[],"phrase_intake":intake,"error":None,"output":output}

CANDIDATE_HASH='75589389d631bb0d04ca69537d9a66141e379271a259b3318033ef6aa1227041'
BASELINE_ZIP="S01_CAPABILITY_BASELINE_EVIDENCE_20261222_100111_427869.zip"
BASELINE_HASH="efbb3ba094abdadf719b0cefa04f7093d54f503c4b4fcbf9528d600573df6c83"

R1_ZIP="S01_R1_CANDIDATE_EVIDENCE_20261222_110126_815598.zip"
R1_HASH="e2a297ea25277a717e0bc0fe29db37d51d8df09805c43c3f1f208549c4e96356"
R1_SCRIPT="LC_S01_R1_CANDIDATE_QUALIFICATION.py"
R1_SCRIPT_HASH="d6334d5785037e878d8e31cea4ea2ae35c7ed9ab09a82c17bf33ff9fe3f27257"
TARGET="backend/server/semantic_intelligence/entity_concept_intelligence_v1.py"
OLD_HASH="6c6c84213b5739914e91838cf7cdf1566077d7a1b8e8f1d9dd0b4795957d985c"

def accepted():
    pinned(ROOT/R1_SCRIPT,R1_SCRIPT_HASH)
    with zipfile.ZipFile(io.BytesIO(pinned(HOME/R1_ZIP,R1_HASH))) as z:
        need(z.testzip() is None,"R1 archive integrity")
        r=json.loads(z.read("candidate_report.json"))
        candidate=z.read("candidate.py")
        need(sha(candidate)==CANDIDATE_HASH==r["candidate_sha256"],"Candidate authority")
        need(r["status"]=="S01_R1_CANDIDATE_QUALIFICATION_PASSED" and r["actual_cases"]==4
             and r["synthetic_cases"]==14 and not r["fixture_errors"] and r["protected_inputs_preserved"] is True
             and r["installed"] is False and r["application_patches"]==0 and r["production_activation"]=="NO-GO","R1 report authority")
        names=set()
        for row in r["cases"]:
            name=row["name"];need(name not in names,"Duplicate case");names.add(name)
            need({v["mode"] for v in row["runs"]}=={"original_vocabulary","no_vocabulary"} and len(row["runs"])==2,"R1 modes")
            for v in row["runs"]:
                d=json.loads(z.read(name+"/"+v["mode"]+".json"))
                need(not d["error"] and not d["expected_labels_missing"] and not d["incorrect_body_spans"] and d["reparse_calls"]==0,"R1 run results")
        need(len(names)==18,"R1 total case inventory")
    compile(candidate,TARGET,"exec")
    return candidate

def prepare(installed):
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact virtual environment with -B required")
    candidate=accepted()
    archive=pinned(HOME/ARCHIVE,ARCHIVE_HASH)
    import io
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        need(z.testzip() is None,"Evidence archive integrity")
        inv=json.loads(z.read("inventory.json"))
        need(inv["status"]=="S01_SOURCE_PREPARATION_COMPLETE","Evidence authority")
        for name,row in inv["inventory"].items():
            need(sha(z.read(name))==row["sha256"],"Archive inventory mismatch")
    r=json.loads(pinned(HOME/REPORT,REPORT_HASH))
    need(r["status"]=="F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION_PASSED" and r["passed_documents"]==2312 and r["protected_inputs_preserved"] and not r["errors"],"Reader certification authority")
    ns=runpy.run_path(str(ROOT/F76)) if sha((ROOT/F76).read_bytes())==F76_HASH else None
    need(ns is not None,"F7.6 script authority")
    pinned(ROOT/ns["F75"],ns["F75_HASH"]);q=runpy.run_path(str(ROOT/ns["F75"]))
    d3,d4=q["helpers"]()
    fixed,_,docs=q["protection"](d3)
    for rel,h in r["installed_fingerprints"].items():fixed[ROOT/rel]=h
    need(q["E"]==TARGET and r["installed_fingerprints"][TARGET]==OLD_HASH,"Original S01 authority")
    fixed[ROOT/TARGET]=CANDIDATE_HASH if installed else OLD_HASH
    fixed[ROOT/PHRASE]=PHRASE_HASH;fixed[HOME/REPORT]=REPORT_HASH
    fixed[ROOT/R1_SCRIPT]=R1_SCRIPT_HASH;fixed[HOME/R1_ZIP]=R1_HASH
    fixed[HOME/ARCHIVE]=ARCHIVE_HASH;fixed[HOME/BASELINE_ZIP]=BASELINE_HASH
    fixed[ROOT/F76]=F76_HASH;fixed[ROOT/ns["F75"]]=ns["F75_HASH"]
    scope=ns["load"](HOME/q["SCOPE"])
    for key in ("observed_native_source_fingerprints","installed_isolation_fingerprints","preserved_reader_fingerprints"):
        for rel,h in scope[key].items():fixed.setdefault(ROOT/rel,h)
    vocab_expected={name.split("/",1)[1]:row["sha256"] for name,row in inv["inventory"].items() if name.startswith("vocabulary/")}
    need({p.name for p in VOCAB.glob("*.json")}==set(vocab_expected),"Vocabulary inventory changed")
    for name,h in vocab_expected.items():fixed[VOCAB/name]=h
    for p,h in fixed.items():ns["pinned"](p,h)
    def verify_models():
        for name,spec in inv["models"].items():
            dist=metadata.distribution(name);need(dist.version==spec["version"],"Model version drift "+name)
            for rel,h in spec["files"].items():ns["pinned"](Path(dist.locate_file(rel)),h)
    verify_models();say("PASS | reader authority, approved S01 source state, vocabulary and model files")
    return candidate,ns,q,d3,fixed,docs,vocab_expected,verify_models,r

def qualify(out):
    candidate,ns,q,d3,fixed,docs,vocab_expected,verify_models,r=prepare(True)
    ns["readonly_guard"]()
    get=q["imports"](d3)
    struct,prod,reader,entity,phrase=map(get,(q["S"],q["P"],q["R"],q["E"],PHRASE))
    repo=importlib.import_module(d3["REPOSITORY"])
    baseline=zipfile.ZipFile(io.BytesIO(pinned(HOME/BASELINE_ZIP,BASELINE_HASH)))
    need(baseline.testzip() is None,"Baseline ZIP integrity")
    need(Path(entity.__file__).resolve()==(ROOT/TARGET).resolve(),"Wrong installed module")
    pinned(Path(entity.__file__),CANDIDATE_HASH)
    approved=zipfile.ZipFile(io.BytesIO(pinned(HOME/R1_ZIP,R1_HASH)))
    say("PASS | fresh import of exact installed S01 candidate")
    original_vocab=entity.SEMANTIC_VOCAB_ROOT
    absent=HOME/("S01_EMPTY_TEST_VOCAB_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    need(not absent.exists(),"Unexpected synthetic vocabulary path")
    tests=[]; artifacts={};errors=[]
    ids=["uucd_003d655e24c9661af7ae8a0135ca02af","uucd_044d32b751e56bdc0ac7591e1026730a","uucd_58b4f6bd2be315ca28d8264b17ab316c","uucd_689181e54a8578448834ef740b998a35"]
    def run_case(name,kind,actual,body,expected):
        row={"name":name,"kind":kind,"document_id":actual["document_id"],"expected_labels":expected,"runs":[]}
        archived=json.loads(baseline.read(name+"/reader.json"))
        need(body.encode()==baseline.read(name+"/body.txt"),"Baseline body mismatch")
        for field in ("document_id","content_hash","article_linguistic_evidence"):
            need(actual[field]==archived[field],"Fresh reader differs from exact baseline: "+name+" "+field)
        artifacts[name+"/reader.json"]=enc(actual)
        artifacts[name+"/body.txt"]=body.encode()
        for mode in ("original_vocabulary","no_vocabulary"):
            entity.SEMANTIC_VOCAB_ROOT=original_vocab if mode=="original_vocabulary" else absent
            try:
                value=evaluate(entity,phrase,actual,body,expected,mode)
                prior=json.loads(approved.read(name+"/"+mode+".json"))
                need(enc({k:v for k,v in value.items() if k!="elapsed_seconds"})==enc({k:v for k,v in prior.items() if k!="elapsed_seconds"}),"Installed output differs from accepted R1: "+name+" "+mode)
                artifacts[name+"/"+mode+".json"]=enc(value)
                row["runs"].append({k:(len(v) if k=="incorrect_body_spans" else v) for k,v in value.items() if k not in ("output","phrase_intake","canonical_labels")})
                say(f"PASS | {name} | {mode} | selected={value['object_count']} | full={value['eligible_object_count']} | missing={len(value['expected_labels_missing'])} | reparse={value['reparse_calls']} | bad_spans={len(value['incorrect_body_spans'])} | error={bool(value['error'])}")
            finally:entity.SEMANTIC_VOCAB_ROOT=original_vocab
        outputs=[json.loads(artifacts[name+"/"+m+".json"])["output"] for m in ("original_vocabulary","no_vocabulary")]
        def identity_evidence(o):
            return {tuple(x["semantic_identity_key"]):sorted((e["article_start_char"],e["article_end_char"]) for e in x["evidence"]) for x in o["complete_semantic_objects"]}
        need(identity_evidence(outputs[0])==identity_evidence(outputs[1]),"Vocabulary changed concept inventory")
        if name=="technology":
            for field in ("qualified_expression_evidence","grammatical_relationship_evidence"):
                damaged=copy.deepcopy(actual);damaged["article_linguistic_evidence"][field]=[]
                try: entity.run_entity_concept_intelligence_v1(damaged)
                except entity.EntityConceptIntelligenceError: pass
                else: raise RuntimeError("Accepted missing "+field)
            damaged=copy.deepcopy(actual);damaged["document_id"]="wrong_document"
            try: entity.run_entity_concept_intelligence_v1(damaged)
            except entity.EntityConceptIntelligenceError: pass
            else: raise RuntimeError("Accepted incorrect document identity")
        tests.append(row)
    for did in ids:
        m=docs[("ws_whattoexpect_com",did)]
        rp=ROOT/m["record_path"];bp=ROOT/m["body_ref"]
        record=json.loads(pinned(rp,m["record_sha256"]))
        body=pinned(bp,m["body_file_sha256"]).decode("utf-8")
        need(sha(body.encode())==m["content_hash"],"Body identity")
        fixed[rp]=m["record_sha256"];fixed[bp]=m["body_file_sha256"]
        actual=reader.read_semantic_ready_article_v1(record,project_root=ROOT)
        run_case(did,"NATIVE_ACTUAL",actual,body,[])
    for name,title,body,expected in FIXTURES:
        try:run_case(name,"SYNTHETIC_ISOLATED_NOT_CANONICAL_STORE",synthetic(struct,prod,name,title,body),body,expected)
        except Exception as ex:
            errors.append({"case":name,"type":type(ex).__name__,"message":str(ex),"traceback":traceback.format_exc()})
            say("REVIEW | "+name+" | "+str(ex))
    for p,h in fixed.items():ns["pinned"](p,h)
    verify_models()
    pinned(HOME/BASELINE_ZIP,BASELINE_HASH)
    need(entity.SEMANTIC_VOCAB_ROOT==original_vocab and not absent.exists(),"Vocabulary isolation changed")
    need({p.name for p in VOCAB.glob("*.json")}==set(vocab_expected),"Vocabulary inventory changed")
    need(not errors and len(tests)==18,"Installed fixture errors or incomplete cases")
    summary={"status":"S01_INSTALLED_REGRESSION_PASSED","cases":tests,"fixture_errors":[],
             "actual_cases":4,"synthetic_cases":14,"runs":36,"protected_inputs_preserved":True,
             "production_activation":"NO-GO","application_patches":1,
             "candidate_sha256":CANDIDATE_HASH,"installed":True,
             "accepted_candidate_report":R1_ZIP,"accepted_candidate_report_sha256":R1_HASH,
             "installed_fingerprints":{**r["installed_fingerprints"],TARGET:CANDIDATE_HASH},
             "phrase_consumer_fingerprint":PHRASE_HASH}
    artifacts["installed_regression_report.json"]=enc(summary)
    artifacts["candidate.py"]=candidate
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for k,v in artifacts.items():z.writestr(k,v)
    with zipfile.ZipFile(out) as z:
        need(z.testzip() is None and set(z.namelist())==set(artifacts),"Evidence archive integrity")
        for k,v in artifacts.items():need(z.read(k)==v,"Evidence readback")
    say("PASS | all 36 installed runs match the approved R1 outputs exactly (excluding timing)")
    return 0

def atomic_replace(path,data):
    fd,tmp=tempfile.mkstemp(prefix=".s01_",suffix=".tmp",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        shutil.copymode(path,tmp)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def write_new(path,data):
    with path.open("xb") as f:
        f.write(data);f.flush();os.fsync(f.fileno())

def main():
    target=ROOT/TARGET
    need(target.resolve()==target and target.is_file() and not target.is_symlink(),"Unsafe target path")
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup=HOME/("S01_R2_BACKUP_"+stamp)
    out=HOME/("S01_R2_INSTALLED_REGRESSION_EVIDENCE_"+stamp+".zip")
    report_path=HOME/("S01_R2_PERMANENT_INTEGRATION_CERTIFICATION_"+stamp+".json")
    lock=HOME/".LinkCraftor_S01_R2_install.lock"
    write_new(lock,str(ROOT).encode())
    changed=False;rollback=False;err=None;old=None;result=None
    try:
        candidate,ns,q,d3,fixed,docs,vocab_expected,verify_models,r=prepare(False)
        old=pinned(target,OLD_HASH)
        backup.mkdir(exist_ok=False)
        write_new(backup/"entity_concept_intelligence_v1.py",old)
        pinned(backup/"entity_concept_intelligence_v1.py",OLD_HASH)
        write_new(backup/"backup_manifest.json",enc({"project_root":str(ROOT),"target":TARGET,"original_sha256":OLD_HASH,"candidate_sha256":CANDIDATE_HASH,"candidate_evidence_sha256":R1_HASH}))
        say("PASS | verified recovery backup: "+str(backup))
        pinned(target,OLD_HASH)
        # Mark attempt before the replacement; exception handling checks actual bytes.
        changed=True
        atomic_replace(target,candidate)
        pinned(target,CANDIDATE_HASH)
        say("PASS | installed exact accepted S01 candidate")
        env=os.environ.copy()
        # Isolate the fresh interpreter from any pre-existing project bytecode.
        cache=backup/"isolated_pycache";cache.mkdir()
        env["PYTHONPYCACHEPREFIX"]=str(cache)
        completed=subprocess.run([sys.executable,"-B","-u",str(Path(__file__).resolve()),"--qualify-installed",str(out)],cwd=str(ROOT),env=env)
        need(completed.returncode==0 and out.is_file(),"Installed regression subprocess failed")
        with zipfile.ZipFile(out) as z:
            need(z.testzip() is None,"Installed evidence archive integrity")
            result=json.loads(z.read("installed_regression_report.json"))
            need(result["status"]=="S01_INSTALLED_REGRESSION_PASSED" and result["runs"]==36 and not result["fixture_errors"] and sha(z.read("candidate.py"))==CANDIDATE_HASH,"Installed evidence authority")
        fixed[target]=CANDIDATE_HASH
        for p,h in fixed.items():ns["pinned"](p,h)
        verify_models()
        need({p.name for p in VOCAB.glob("*.json")}==set(vocab_expected),"Vocabulary inventory changed")
        pinned(backup/"entity_concept_intelligence_v1.py",OLD_HASH)
        final={**result,"status":"S01_PERMANENT_INTEGRATION_CERTIFICATION_PASSED","intelligence_certified":True,
               "certification_scope":"18 cases / 36 runs; source-preserving installed regression, not universal accuracy or full corpus intelligence certification",
               "reader_certification_preserved":True,"backup_directory":str(backup),"rollback_completed":False,
               "installed_evidence":str(out),"installed_evidence_sha256":sha(out.read_bytes()),"errors":[]}
        write_new(report_path,enc(final))
    except BaseException as ex:
        err=repr(ex);traceback.print_exc()
        if changed:
            try:
                current=sha(target.read_bytes())
                if current==CANDIDATE_HASH:
                    recovery=pinned(backup/"entity_concept_intelligence_v1.py",OLD_HASH)
                    atomic_replace(target,recovery);pinned(target,OLD_HASH);rollback=True
                elif current==OLD_HASH: rollback=True
                else: raise RuntimeError("Unexpected third-party target change; do not overwrite. Restore only from verified backup after inspection.")
            except BaseException as rb:
                err+="; ROLLBACK REVIEW: "+repr(rb);traceback.print_exc()
        failure={"status":"S01_PERMANENT_INTEGRATION_REVIEW_REQUIRED","errors":[err],"rollback_completed":rollback,
                 "backup_directory":str(backup),"application_patch_attempted":changed,"production_activation":"NO-GO"}
        if not report_path.exists():write_new(report_path,enc(failure))
    finally:
        lock.unlink()
    if err is None:
        say("\nSTATUS: S01_PERMANENT_INTEGRATION_CERTIFICATION_PASSED")
        say("INSTALLED RUNS: 36/36 | ACTUAL: 4 | SYNTHETIC: 14")
        say("READER CERTIFICATION PRESERVED: YES | APPLICATION PATCHES: 1")
        say("EVIDENCE: "+str(out));say("EVIDENCE SHA256: "+sha(out.read_bytes()))
    else:
        say("\nSTATUS: S01_PERMANENT_INTEGRATION_REVIEW_REQUIRED")
        say("ROLLBACK COMPLETED: "+str(rollback))
    say("REPORT: "+str(report_path));say("REPORT SHA256: "+sha(report_path.read_bytes()))
    say("PRODUCTION ACTIVATION: NO-GO")
    return 0 if err is None else 1

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--qualify-installed":
        output=Path(sys.argv[2]).resolve()
        need(output.parent==HOME and output.name.startswith("S01_R2_INSTALLED_REGRESSION_EVIDENCE_") and output.suffix==".zip","Unexpected output destination")
        sys.exit(qualify(output))
    need(len(sys.argv)==1,"Unexpected invocation")
    sys.exit(main())

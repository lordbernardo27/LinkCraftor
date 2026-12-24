"""S01 baseline diagnostics only; real native and explicitly isolated synthetic fixtures."""
import copy, hashlib, json, runpy, sys, time, traceback, zipfile, importlib, importlib.metadata as metadata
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
    original_loader=entity._get_spacy_model
    model=original_loader()
    calls=[0]
    class Counted:
        def __call__(self,text):
            calls[0]+=1
            return model(text)
    entity._get_spacy_model=lambda:Counted()
    t=time.perf_counter()
    output=None; intake=None; error=None
    try:
        output=entity.run_entity_concept_intelligence_v1(actual)
        intake=phrase.validate_phrase_neighborhood_intake_v1(output)
    except Exception as ex:
        error={"type":type(ex).__name__,"message":str(ex),"traceback":traceback.format_exc()}
    finally:
        entity._get_spacy_model=original_loader
    need(digest(actual)==before,"S01 altered reader input")
    objects=output["semantic_objects"] if output else []
    mismatches=[]; observed=Counter(); spans=0; duplicate_mentions=0
    for obj in objects:
        key=obj["canonical_text"];observed[key]+=1
        seen=set()
        for e in obj["evidence"]:
            a,b=e.get("article_start_char"),e.get("article_end_char")
            span=(e.get("block_id"),a,b)
            if span in seen: duplicate_mentions+=1
            seen.add(span)
            spans+=1
            if not (type(a) is int and type(b) is int and 0<=a<b<=len(body) and body[a:b]==e.get("mention_text")):
                mismatches.append({"object":key,"mention":e,"actual_body_slice":body[a:b] if type(a) is int and type(b) is int else None})
    return {"mode":mode,"elapsed_seconds":round(time.perf_counter()-t,3),"reparse_calls":calls[0],"expected_exact_canonical_labels":expected,
            "expected_labels_present":[k for k in expected if k in observed],"expected_labels_missing":[k for k in expected if k not in observed],
            "object_count":len(objects),"canonical_labels":list(observed),"article_span_count":spans,"incorrect_body_spans":mismatches,
            "multiple_signals_at_same_span":duplicate_mentions,"phrase_intake":intake,"error":error,"output":output}

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact virtual environment with -B required")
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
    fixed[ROOT/PHRASE]=PHRASE_HASH;fixed[HOME/REPORT]=REPORT_HASH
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
    verify_models();say("PASS | original sources, vocabulary, model files and certification authority")
    ns["readonly_guard"]()
    get=q["imports"](d3)
    struct,prod,reader,entity,phrase=map(get,(q["S"],q["P"],q["R"],q["E"],PHRASE))
    repo=importlib.import_module(d3["REPOSITORY"])
    original_vocab=entity.SEMANTIC_VOCAB_ROOT
    absent=HOME/("S01_EMPTY_TEST_VOCAB_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    need(not absent.exists(),"Unexpected synthetic vocabulary path")
    tests=[]; artifacts={};errors=[]
    ids=["uucd_003d655e24c9661af7ae8a0135ca02af","uucd_044d32b751e56bdc0ac7591e1026730a","uucd_58b4f6bd2be315ca28d8264b17ab316c","uucd_689181e54a8578448834ef740b998a35"]
    def run_case(name,kind,actual,body,expected):
        row={"name":name,"kind":kind,"document_id":actual["document_id"],"expected_labels":expected,"runs":[]}
        artifacts[name+"/reader.json"]=enc(actual)
        artifacts[name+"/body.txt"]=body.encode()
        for mode in ("original_vocabulary","no_vocabulary"):
            entity.SEMANTIC_VOCAB_ROOT=original_vocab if mode=="original_vocabulary" else absent
            try:
                value=evaluate(entity,phrase,actual,body,expected,mode)
                artifacts[name+"/"+mode+".json"]=enc(value)
                row["runs"].append({k:(len(v) if k=="incorrect_body_spans" else v) for k,v in value.items() if k not in ("output","phrase_intake","canonical_labels")})
                say(f"OBSERVED | {name} | {mode} | objects={value['object_count']} | missing={len(value['expected_labels_missing'])} | reparse={value['reparse_calls']} | bad_spans={len(value['incorrect_body_spans'])} | error={bool(value['error'])}")
            finally:entity.SEMANTIC_VOCAB_ROOT=original_vocab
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
    need(entity.SEMANTIC_VOCAB_ROOT==original_vocab and not absent.exists(),"Vocabulary isolation changed")
    need({p.name for p in VOCAB.glob("*.json")}==set(vocab_expected),"Vocabulary inventory changed")
    summary={"status":"S01_CAPABILITY_BASELINE_RECORDED" if not errors else "S01_BASELINE_REVIEW_REQUIRED","cases":tests,"fixture_errors":errors,
             "actual_cases":sum(x["kind"]=="NATIVE_ACTUAL" for x in tests),"synthetic_cases":sum(x["kind"]!="NATIVE_ACTUAL" for x in tests),
             "intelligence_certified":False,"protected_inputs_preserved":True,"production_activation":"NO-GO","application_patches":0}
    artifacts["baseline_report.json"]=enc(summary)
    out=HOME/("S01_CAPABILITY_BASELINE_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for k,v in artifacts.items():z.writestr(k,v)
    with zipfile.ZipFile(out) as z:
        need(z.testzip() is None and set(z.namelist())==set(artifacts),"Evidence archive integrity")
        for k,v in artifacts.items():need(z.read(k)==v,"Evidence readback")
    say("\nSTATUS: "+summary["status"])
    say(f"ACTUAL ARTICLES: {summary['actual_cases']} | SYNTHETIC FIXTURES: {summary['synthetic_cases']} | FIXTURE ERRORS: {len(errors)}")
    say("REPORT: "+str(out));say("REPORT SHA256: "+sha(out.read_bytes()))
    say("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    return 0 if not errors else 1
if __name__=="__main__":sys.exit(main())

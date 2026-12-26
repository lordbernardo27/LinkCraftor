"""Read-only S06 semantic capability probes plus exact S07 intake qualification."""
import hashlib,json,runpy,sys,zipfile,traceback,re,copy
from pathlib import Path
from datetime import datetime
ROOT=Path.cwd().resolve(); HOME=Path.home().resolve()
B="backend/server/semantic_intelligence/"
BASE="S06_CAPABILITY_BASELINE_EVIDENCE_20261224_154812_783666.zip"
BASE_HASH="77de76db9cbbf85ed4058bd41a6f58f403f392ce775e9b756ea20b60e9728926"
R7="S05_R7_PERMANENT_INTEGRATION_CERTIFICATION_20261224_144127_197183.json"
R7_HASH="49c13f8e49970e80f7d9848e704b3ce07c0165d707867f9cbe9358dc1adad0ea"
HELPER="LC_S05_R7_PERMANENT_INTEGRATION_CERTIFICATION.py"
HELPER_HASH="666d8a42a8c33a7bc4acec631f14574b567819d703697ab5c957566bc513acb7"
S07=B+"causal_intelligence_v1.py"
S07_HASH="7c7615e9695e5aba9551cdde82d507aaeadde8d62abd75d769e9f7079490aecb"
C3="F7_4C3_INTELLIGENCE_INPUT_REQUIREMENTS_20261218_162446_123564.json"
C3_HASH="bb747127620119561d32a30b199af7a05c116fc5386c1467fdf70ef7db117e69"
# Expected endpoints and lexical predicates declared before execution.
# For novel verbs no new canonical ontology label is imposed yet.
# Scope-sensitive records must not be mistaken for unconditional positive assertions.
FIXTURES=[
 ("produce","Energy generation","Solar panels produce electricity.",[("solar panels","produce","electricity","PRODUCES")],"positive"),
 ("measure","Weather monitoring","A thermometer measures temperature.",[("thermometer","measures","temperature","MEASURES")],"positive"),
 ("use","Agricultural equipment","Farmers use tractors.",[("farmers","use","tractors","USES")],"positive"),
 ("include","Software architecture","The software includes a scheduler.",[("software","includes","scheduler","INCLUDES")],"positive"),
 ("contain","Material composition","The alloy contains copper.",[("alloy","contains","copper","CONTAINS")],"positive"),
 ("require","Irrigation equipment","The irrigation pump requires electricity.",[("irrigation pump","requires","electricity","REQUIRES")],"positive"),
 ("depend","Network services","The server depends on electricity.",[("server","depends on","electricity","DEPENDS_ON")],"positive"),
 ("classify","Transport terms","A bicycle is a vehicle.",[("bicycle","is","vehicle","IS_A")],"positive"),
 ("association","Environmental monitoring","Humidity is associated with rainfall.",[("humidity","associated with","rainfall","ASSOCIATED_WITH")],"positive"),
 ("design","Technology design","Engineers design processors.",[("engineers","design","processors",None)],"positive"),
 ("store","Energy storage","Batteries store energy.",[("batteries","store","energy",None)],"positive"),
 ("convert","Power equipment","Inverters convert electricity.",[("inverters","convert","electricity",None)],"positive"),
 ("conduct","Materials research","Graphene conducts electricity.",[("graphene","conducts","electricity",None)],"positive"),
 ("finance","Business operations","Retained earnings finance expansion.",[("retained earnings","finance","expansion",None)],"positive"),
 ("teach","Education methods","Teachers teach mathematics.",[("teachers","teach","mathematics",None)],"positive"),
 ("transport","Rail services","Trains transport passengers.",[("trains","transport","passengers",None)],"positive"),
 ("active","Agricultural production","Orchard trees produce fruit.",[("orchard trees","produce","fruit","PRODUCES")],"positive"),
 ("passive","Agricultural production","Fruit is produced by orchard trees.",[("orchard trees","produced","fruit","PRODUCES")],"positive"),
 ("coordination","Energy equipment","Solar panels produce electricity and heat.",[("solar panels","produce","electricity",None),("solar panels","produce","heat",None)],"positive"),
 ("repeat","Energy equipment","Solar panels produce electricity. Solar panels produce electricity.",[("solar panels","produce","electricity","PRODUCES")],"duplicate"),
 ("negated","Power equipment","The generator does not produce electricity.",[],"negated"),
 ("modal","Power equipment","The generator may produce electricity.",[],"modal"),
 ("conditional","Power equipment","If fuel is available, the generator produces electricity.",[],"conditional"),
 ("question","Power equipment","Does the generator produce electricity?",[],"nonassertion"),
 ("command","Power equipment","Use the generator.",[],"nonassertion"),
 ("mention","Language terminology","The word produce appears in the glossary.",[],"nonassertion"),
 ("proximity","Inventory report","The warehouse has a generator. Electricity costs vary.",[],"proximity"),
 ("causal_boundary","Weather observations","Humidity affects evaporation.",[("humidity","affects","evaporation","AFFECTS")],"causal_sensitive"),
 ("parity_child","Learning materials","Children use books.",[("children","use","books","USES")],"positive"),
 ("parity_robot","Industrial equipment","Robots use sensors.",[("robots","use","sensors","USES")],"positive"),
]
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def norm(s):
    s=re.sub(r"[^\w]+"," ",str(s).casefold()).strip()
    return re.sub(r"^(?:a|an|the)\s+","",s)
def observed(logical,output,body,expected,kind):
    source={u["logical_claim_unit_id"]:u for u in logical["logical_claim_units"]}
    units=output["relational_claim_units"]; candidates=output["relational_candidates"]
    validated=[x for x in candidates if x.get("relation_validated") is True and x.get("is_representative_relation") is True]
    checks=[]
    for sub,pred,obj,canonical in expected:
        matches=[c["relational_candidate_id"] for c in validated if norm(c.get("subject_text"))==norm(sub) and norm(c.get("object_text"))==norm(obj) and norm(c.get("matched_text"))==norm(pred) and (canonical is None or c.get("canonical_relation")==canonical)]
        checks.append({"expected":{"subject":sub,"predicate":pred,"object":obj,"canonical_relation":canonical},"matched_candidate_ids":matches,"passed":bool(matches)})
    if kind=="duplicate":
        checks.append({"expected":"one consolidated representative","passed":len(output["consolidated_relations"])==1})
    if kind in {"nonassertion","proximity"}:
        checks.append({"expected":"no validated affirmative relation manufactured from nonassertion or mere proximity","passed":not validated})
    if kind=="causal_sensitive":
        checks.append({"expected":"causal reasoning explicitly deferred","passed":bool(validated) and all(c.get("causal_sensitive_relation") is True and c.get("causal_interpretation_deferred") is True and c.get("causal_reasoning_performed") is False for c in validated)})
    # Scope policy is a review question rather than a pre-judged failure if a
    # qualified relation is returned. Retain every record for source-level review.
    scope_review=kind in {"negated","modal","conditional"}
    span_findings=[]
    identity_findings=[]
    for u in units:
        k=u["upstream_logical_claim_unit_id"]; orig=source.get(k,{})
        if any(u.get(f)!=orig.get(f) for f in ("text","article_id","section_id","sentence_id","statement_evidence_id")):identity_findings.append(k)
        a,b=u.get("article_start_char"),u.get("article_end_char")
        if type(a) is not int or type(b) is not int or (a,b)!=(orig.get("article_start_char"),orig.get("article_end_char")) or not 0<=a<b<=len(body) or body[a:b]!=u["text"]:span_findings.append(k)
    ids=[u["upstream_logical_claim_unit_id"] for u in units]
    return {"checks":checks,"semantic_matches":sum(x["passed"] for x in checks),"semantic_checks":len(checks),"scope_review_required":scope_review,"claim_spans_missing_or_changed":span_findings,"claim_identity_findings":identity_findings,"claim_inventory_preserved":set(ids)==set(source) and len(ids)==len(set(ids)),"logical_claims":len(source),"relational_claims":len(units),"candidates":len(candidates),"validated_representatives":len(validated),"consolidated":len(output["consolidated_relations"]),"native_certified":output["relational_certification_summary"]["certification_passed"] is True}
def intake(ns,output):
    before=enc(output)
    try: receipt=ns["validate_causal_intelligence_intake_v1"](output); result={"accepted":True,"receipt":receipt}
    except ns["CausalIntelligenceError"] as exc:result={"accepted":False,"error":str(exc)}
    need(enc(output)==before,"S07 mutated S06 input")
    return result
def baseline_replay(z,ns):
    r=json.loads(z.read("report.json"))
    need(r["status"]=="S06_CAPABILITY_BASELINE_RECORDED" and r["protected_inputs_preserved"] is True and len(r["results"])==64 and all(x["status"]=="OBSERVED" for x in r["results"]),"Baseline report authority")
    want=r["fixture_evidence_hashes"]
    need(len(want)==64 and len(z.namelist())==65 and set(z.namelist())==set(want)|{"report.json"} and z.testzip() is None,"Baseline archive inventory")
    for n,h in want.items():need(sha(z.read(n))==h,"Baseline member fingerprint "+n)
    rows=[]
    for x in r["results"]:
        out=json.loads(z.read("cases/"+x["case"]))["output"]
        result=intake(ns,out)
        rows.append({"case":x["case"],"output_sha256":sha(enc(out)),"consolidated":len(out["consolidated_relations"]),"intake":result})
    return r,rows
def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={HOME/BASE:BASE_HASH,HOME/R7:R7_HASH,ROOT/HELPER:HELPER_HASH,ROOT/S07:S07_HASH,HOME/C3:C3_HASH}
    def verify_fixed():
        for p,h in fixed.items():pin(p,h)
    verify_fixed()
    h7=runpy.run_path(str(ROOT/HELPER))
    sources,verify,h6,h4=h7["prepare"](True)
    authority=json.loads(pin(HOME/R7,R7_HASH))
    need(authority["status"]=="S05_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and sources==authority["installed_fingerprints"] and authority["protected_inputs_preserved"] is True,"R7 authority")
    c3=json.loads(pin(HOME/C3,C3_HASH))
    match=[x for x in c3["complete_intelligence_source_evidence"] if x["path"]==S07]
    need(len(match)==1 and match[0]["sha256"]==S07_HASH and sha(match[0]["complete_source"].encode())==S07_HASH,"S07 source authority")
    s07=runpy.run_path(str(ROOT/S07))
    with zipfile.ZipFile(HOME/BASE) as z:baseline,handoffs=baseline_replay(z,s07)
    need(baseline["installed_fingerprints"]==sources,"Baseline source inventory")
    print("PASS | baseline hashes, installed sources, model files and S07 source",flush=True)
    print("S07 BASELINE HANDOFF:",sum(x["intake"]["accepted"] for x in handoffs),"/64",flush=True)
    s01=runpy.run_path(str(ROOT/"LC_S01_R2_PERMANENT_INTEGRATION_CERTIFICATION.py"))
    fixed[ROOT/s01["F76"]]=s01["F76_HASH"];pin(ROOT/s01["F76"],s01["F76_HASH"])
    f76=runpy.run_path(str(ROOT/s01["F76"]))
    fixed[ROOT/f76["F75"]]=f76["F75_HASH"];pin(ROOT/f76["F75"],f76["F75_HASH"])
    q=runpy.run_path(str(ROOT/f76["F75"]))
    fixed[ROOT/q["D3"]]="3bdaf4b17fcf9ac265866e255a39bbf9142e8121381738d9b5899f55e763d236"
    fixed[ROOT/q["D4"]]="1afa8bf7dcdc2d1cf13dbca8a88174556b4cf1cd30c6a3c0283347342cfba2e8"
    d3,_=q["helpers"]();f76["readonly_guard"]();get=q["imports"](d3)
    struct,prod,entity,phrase=map(get,(q["S"],q["P"],q["E"],B+"phrase_neighborhood_intelligence_v1.py"))
    for mod in (struct,prod,entity,phrase):
        p=Path(mod.__file__).resolve();pin(p,sources[p.relative_to(ROOT).as_posix()])
    topic=runpy.run_path(str(ROOT/(B+"topic_intent_intelligence_v1.py")))
    sections=runpy.run_path(str(ROOT/(B+"section_evidence_intelligence_v1.py")))
    logic=runpy.run_path(str(ROOT/h7["S05"]));rel=runpy.run_path(str(ROOT/h7["S06"]))
    section_helper=runpy.run_path(str(ROOT/"LC_S04_CAPABILITY_BASELINE_QUALIFICATION.py"))
    logical_helper=runpy.run_path(str(ROOT/h7["H5"]))
    original_vocab=entity.SEMANTIC_VOCAB_ROOT
    absent=HOME/("S06_R1_NONEXISTENT_VOCAB_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    need(not absent.exists(),"Absent vocabulary path exists")
    output=HOME/("S06_R1_SEMANTIC_CAPABILITY_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    rows=[];hashes={}
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for name,title,body,expected,kind in FIXTURES:
            reader=s01["synthetic"](struct,prod,"s06_r1_"+name,title,body)
            for mode in ("original_vocabulary","no_vocabulary"):
                row={"case":name,"mode":mode,"kind":kind}
                record={"title":title,"body":body,"expected":expected,"kind":kind,"reader":reader}
                stage="S01"
                entity.SEMANTIC_VOCAB_ROOT=original_vocab if mode=="original_vocabulary" else absent
                try:
                    e=entity.run_entity_concept_intelligence_v1(reader);record["entity"]=e
                    stage="S02";g=phrase.run_phrase_neighborhood_intelligence_v1(e);record["graph"]=g
                    stage="S03";t=topic["run_topic_intent_intelligence_v1"](g,reader);record["topic"]=t
                    stage="S04";sc=section_helper["chain"](sections,t,g,e,reader);record["section_evidence"]=sc
                    stage="S05";l,trace,error=logical_helper["chain"](logic,sc);record["logical_trace"]=trace
                    need(not error,"S05 native error "+str(error));record["logical"]=l
                    stage="S06";stages=h4["pipeline"](rel,l,e);final=stages[-1];record["relational_stages"]=stages;record["output"]=final
                    row.update(observed(l,final,body,expected,kind))
                    stage="S07 intake";handoff=intake(s07,final);record["s07_intake"]=handoff;row["s07_accepted"]=handoff["accepted"]
                    row["status"]="OBSERVED"
                except Exception as exc:
                    row.update(status="EXECUTION_REVIEW",stage=stage,error=repr(exc)); record["traceback"]=traceback.format_exc()
                finally:entity.SEMANTIC_VOCAB_ROOT=original_vocab
                rows.append(row);record["observation"]=row
                member=f"fixtures/{name}/{mode}.json";payload=enc(record);hashes[member]=sha(payload);z.writestr(member,payload)
                print(f"{row['status']} | {name} | {mode} | semantic={row.get('semantic_matches','N/A')}/{row.get('semantic_checks','N/A')} | spans={len(row.get('claim_spans_missing_or_changed',[]))} | S07={row.get('s07_accepted','N/A')}",flush=True)
        verify();verify_fixed()
        summary={"status":"S06_R1_SEMANTIC_CAPABILITY_BASELINE_RECORDED","baseline_sha256":BASE_HASH,"s07_sha256":S07_HASH,"results":rows,"baseline_s07_handoffs":handoffs,"fixture_evidence_hashes":hashes,"protected_inputs_preserved":True,"application_patches":0,"semantic_certification_granted":False,"production_activation":"NO-GO"}
        z.writestr("report.json",enc(summary))
    with zipfile.ZipFile(output) as z:
        need(z.testzip() is None and z.read("report.json")==enc(summary) and set(z.namelist())==set(hashes)|{"report.json"},"ZIP readback")
        for k,h in hashes.items():need(sha(z.read(k))==h,"ZIP member readback")
    verify();verify_fixed()
    print("STATUS:",summary["status"])
    print("ATTEMPTED:",len(rows),"/",2*len(FIXTURES),"| OBSERVED:",sum(x["status"]=="OBSERVED" for x in rows),"| EXECUTION REVIEWS:",sum(x["status"]!="OBSERVED" for x in rows))
    print("SEMANTIC CHECKS:",sum(x.get("semantic_matches",0) for x in rows),"/",sum(x.get("semantic_checks",0) for x in rows))
    print("S07 BASELINE HANDOFF:",sum(x["intake"]["accepted"] for x in handoffs),"/64 | FRESH HANDOFF:",sum(x.get("s07_accepted") is True for x in rows),"/",len(rows))
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",output,"\nEVIDENCE SHA256:",sha(output.read_bytes()))
    return 0
if __name__=="__main__":sys.exit(main())

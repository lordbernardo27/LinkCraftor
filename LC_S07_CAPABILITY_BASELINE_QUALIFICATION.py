"""S07 read-only full causal chain baseline; separately observe semantic and certification failures."""
import copy, gzip, hashlib, json, re, runpy, sys, time, traceback, tracemalloc, zipfile
from datetime import datetime
from pathlib import Path
ROOT=Path.cwd().resolve(); HOME=Path.home().resolve()
B="backend/server/semantic_intelligence/"
S07=B+"causal_intelligence_v1.py"; S08=B+"quantitative_intelligence_v1.py"
R15="S06_R15_PERMANENT_INTEGRATION_CERTIFICATION_20261225_234757_279552.json"
R13="S06_R13_NATIVE_CHAIN_AND_CALLER_AUTHORITY_EVIDENCE_20261225_223029_196962.zip"
R15ZIP="S06_R15_INSTALLED_REGRESSION_EVIDENCE_20261225_234757_279552.zip"
FIXED={
 ROOT/"LC_S06_R15_PERMANENT_INTEGRATION_CERTIFICATION.py":"d5d85c8cfcb08c36b3178283b93cb0df17bf5ec4bcb05344feb4972860d8b2f4",
 HOME/R15:"3127933464e40784cba81df6254defb926da8f8fa96305b20aff53511c4c21e8",
 HOME/R15ZIP:"d1ab4df3e6edb9a180904b12068cf67ec688368ca8f174dc999a869dfcc9d225",
 HOME/R13:"86406e4ce41e34ac2fbf7a630669a870a3ecea00e568f4b62852e1a083d93e75",
 ROOT/S07:"7c7615e9695e5aba9551cdde82d507aaeadde8d62abd75d769e9f7079490aecb",
 ROOT/S08:"24f6e2d76affbc548f845a7bc13b814a3fafabdc1e899231c6035bdea6b23f00",
 ROOT/"LC_F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION.py":"717c1864dd64bb4e924194850fe96a0fc3da29c96623f772c4ffaf0d499537bb",
 ROOT/"LC_S01_R1_CANDIDATE_QUALIFICATION.py":"d6334d5785037e878d8e31cea4ea2ae35c7ed9ab09a82c17bf33ff9fe3f27257",
 ROOT/"LC_S04_CAPABILITY_BASELINE_QUALIFICATION.py":"ab44a0d7c6c91c2587b16cdf521077a0231656989ef08e7fc868c329426ecb15",
 ROOT/"LC_S05_CAPABILITY_BASELINE_QUALIFICATION.py":"febf00440d44bb0a2aa32de25c1649ece77e079ef28eabda93c918d48d957231",
}
STAGES=("validate_causal_intelligence_intake_v1","build_causal_claim_units_v1","interpret_explicit_causal_signals_v1","extract_cause_effect_candidates_v1","ground_causal_candidates_v1","normalize_causal_relations_v1","resolve_cause_effect_orientation_v1","validate_same_sentence_causal_candidates_v1","validate_cross_sentence_causal_candidates_v1","assess_causal_confidence_evidence_v1","resolve_duplicate_redundant_causal_relations_v1","consolidate_article_causal_intelligence_v1","build_final_causal_intelligence_result_v1","certify_causal_intelligence_v1")
# Gold observations are declared before execution. No truth or transitive inference.
FIXTURES=[
 ("direct","Equipment","Friction causes heat.",[("friction","heat")],"direct"),
 ("leads_to","Operations","Equipment failure leads to delays.",[("equipment failure","delays")],"direct"),
 ("results_in","Education","Regular practice results in improved skills.",[("regular practice","improved skills")],"direct"),
 ("because_after","Transport","Flights are delayed because fog reduces visibility.",[("fog reduces visibility","flights are delayed")],"direct"),
 ("because_before","Agriculture","Because rainfall is scarce, crops grow slowly.",[("rainfall is scarce","crops grow slowly")],"direct"),
 ("due_to","Operations","Production stopped due to a power outage.",[("power outage","production stopped")],"direct"),
 ("passive","Engineering","Equipment damage is caused by excessive vibration.",[("excessive vibration","equipment damage")],"direct"),
 ("prevents","Engineering","Insulation prevents heat loss.",[("insulation","heat loss")],"direction"),
 ("contributes","Finance","High costs contribute to losses.",[("high costs","losses")],"direction"),
 ("affects","Agriculture","Temperature affects germination.",[],"sensitive"),
 ("association","Research","Humidity is associated with rainfall.",[],"noncausal"),
 ("temporal","Operations","The alarm sounded. The machine stopped.",[],"noncausal"),
 ("negation","Engineering","Vibration does not cause damage.",[],"qualified"),
 ("modal","Engineering","Vibration may cause damage.",[],"qualified"),
 ("conditional","Engineering","If the mounting is loose, vibration causes damage.",[],"qualified"),
 ("question","Engineering","Does vibration cause damage?",[],"noncausal"),
 ("mention","Language","The word causes appears in this glossary.",[],"noncausal"),
 ("instruction","Writing","Describe the cause of equipment failure.",[],"noncausal"),
 ("cross_sentence","Operations","The motor overheated. Therefore, production stopped.",[("the motor overheated","production stopped")],"direct"),
 ("chain","Operations","Friction causes heat. Heat causes expansion.",[("friction","heat"),("heat","expansion")],"direct"),
 ("repeat","Engineering","Friction causes heat. Friction causes heat.",[("friction","heat")],"repeat"),
 ("parity_child","Education","Fatigue causes errors in children.",[("fatigue","errors in children")],"direct"),
 ("parity_robot","Robotics","Fatigue causes errors in robots.",[("fatigue","errors in robots")],"direct"),
 ("unicode","Café operations","Café closures cause delays.",[("café closures","delays")],"direct"),
]
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch "+str(p));return b
def verify_fixed():
    for p,h in FIXED.items():pin(p,h)
def helper(name):return runpy.run_path(str(ROOT/name))
def norm(v):
    return re.sub(r"^(?:a|an|the)\s+","",re.sub(r"[^\w]+"," ",str(v).casefold()).strip())
def assess(final,rel,body,expected,kind):
    units=final["causal_claim_units"]; prior={u["relational_claim_unit_id"]:u for u in rel["relational_claim_units"]}
    ids=[u.get("upstream_relational_claim_unit_id") for u in units]
    span=[]; wrong=[]
    for u in units:
        k=u.get("upstream_relational_claim_unit_id"); p=prior.get(k,{})
        a,b=u.get("article_start_char"),u.get("article_end_char")
        if type(a) is not int or type(b) is not int or (a,b)!=(p.get("article_start_char"),p.get("article_end_char")) or not 0<=a<b<=len(body) or body[a:b]!=u.get("text"):span.append(k)
        if any(u.get(f)!=p.get(f) for f in ("article_id","section_id","sentence_id","text","statement_evidence_id")):wrong.append(k)
    rs=final["consolidated_causal_relations"]
    valid=[r for r in rs if r.get("final_causal_expression_validated") is True]
    strong=[r for r in valid if r.get("causal_relation_strength_class")=="STRONG_CAUSAL_FORM"]
    pairs={(norm(r.get("cause_text")),norm(r.get("effect_text"))) for r in valid}
    gold={(norm(a),norm(b)) for a,b in expected}
    checks=[]
    def ck(name,passed):checks.append({"check":name,"passed":bool(passed)})
    if kind in {"direct","direction","repeat"}:
        for a,b in sorted(gold):ck("expected oriented endpoints: "+a+" -> "+b,(a,b) in pairs)
        ck("no extra validated endpoint pairs",pairs<=gold)
        if kind=="repeat":ck("one consolidated relation",len(valid)==1)
    elif kind=="sensitive":
        ck("no promotion to strong causation",not strong)
        ck("sensitive expression retained",bool(valid))
    elif kind=="noncausal":ck("no validated causal assertion",not valid)
    elif kind=="qualified":
        # A qualified causal record is legitimate; it must explicitly carry its scope.
        # No guessing from the source sentence alone. Field observations retained separately.
        ck("no unqualified validated strong assertion",
           not any(not any(r.get(f) is True for f in ("negation_present","negated","modal_present","conditional_present","is_negated","is_modal","is_conditional")) for r in strong))
    return {"checks":checks,"semantic_matches":sum(x["passed"] for x in checks),"semantic_checks":len(checks),
            "source_claims":len(prior),"causal_claims":len(units),"claim_inventory_preserved":len(ids)==len(set(ids)) and set(ids)==set(prior),
            "claim_span_findings":span,"claim_identity_findings":wrong,"article_identity_preserved":final.get("article_identity")==rel.get("article_identity"),
            "relations":len(rs),"validated_relations":len(valid),"oriented_pairs":sorted(pairs),
            "strong_relations":len(strong),"lossless_json_gzip":None}
def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Use exact project interpreter and -B")
    need(not HOME.is_relative_to(ROOT),"Evidence home must be outside repository")
    verify_fixed()
    authority=json.loads((HOME/R15).read_bytes())
    need(authority["status"]=="S06_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and authority["installed"] is True and authority["protected_inputs_preserved"] is True and not authority["errors"] and authority["evidence_sha256"]==FIXED[HOME/R15ZIP],"S06 authority")
    previous=helper("LC_S06_R15_PERMANENT_INTEGRATION_CERTIFICATION.py")
    sources,verify=previous["sources"](True)
    need(sources==authority["installed_fingerprints"],"Installed source inventory")
    f76=helper("LC_F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION.py")
    FIXED[ROOT/f76["F75"]]=f76["F75_HASH"];pin(ROOT/f76["F75"],f76["F75_HASH"])
    f76["readonly_guard"]()
    q=helper(f76["F75"]);d3,_=q["helpers"]();get=q["imports"](d3)
    struct,prod,entity,phrase=map(get,(q["S"],q["P"],q["E"],B+"phrase_neighborhood_intelligence_v1.py"))
    for m in (struct,prod,entity,phrase):pin(Path(m.__file__).resolve(),sources[Path(m.__file__).resolve().relative_to(ROOT).as_posix()])
    topic=helper(B+"topic_intent_intelligence_v1.py"); sections=helper(B+"section_evidence_intelligence_v1.py")
    logic=helper(B+"logical_intelligence_v1.py");rel=helper(B+"relational_intelligence_v1.py")
    s07=helper(S07);s08=helper(S08)
    h1=helper("LC_S01_R1_CANDIDATE_QUALIFICATION.py");h4=helper("LC_S04_CAPABILITY_BASELINE_QUALIFICATION.py");h5=helper("LC_S05_CAPABILITY_BASELINE_QUALIFICATION.py")
    manifest_path=HOME/previous["MANIFEST"];FIXED[manifest_path]=previous["MANIFEST_HASH"]
    manifest=json.loads(pin(manifest_path,FIXED[manifest_path]))["qualified_documents"]
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    absent=HOME/("S07_NONEXISTENT_VOCAB_"+stamp);need(not absent.exists(),"Unexpected vocabulary path")
    original_vocab=entity.SEMANTIC_VOCAB_ROOT
    output=HOME/("S07_CAPABILITY_BASELINE_EVIDENCE_"+stamp+".zip")
    print("PASS | S06 permanent authority, installed S01-S08 sources and model/vocabulary files",flush=True)
    rows=[];members={};control_rows=[]
    with zipfile.ZipFile(HOME/R13) as prior,zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED) as z:
        def save(name,value):
            b=value if isinstance(value,bytes) else enc(value);need(name not in members,"Duplicate member");members[name]=sha(b);z.writestr(name,b)
        for source in (S07,S08):save("source/"+source,pin(ROOT/source,FIXED[ROOT/source]))
        ids=sorted({n.split("/")[1] for n in prior.namelist() if re.fullmatch(r"cases/uucd_[a-z0-9]+/reader\.json",n)})
        need(len(ids)==4,"R13 real article inventory")
        def run_case(name,mode,reader,body,title,expected,kind,previous_output=None):
            record={"reader":reader,"body":body,"title":title,"expected":expected,"kind":kind}
            row={"case":name,"mode":mode,"kind":kind,"stage":"S01","native_certified":False,"s08_accepted":False}
            entity.SEMANTIC_VOCAB_ROOT=original_vocab if mode=="original_vocabulary" else absent
            try:
                readhash=sha(enc(reader));e=entity.run_entity_concept_intelligence_v1(reader);eh=sha(enc(e));record["entity"]=e
                row["stage"]="S02";g=phrase.run_phrase_neighborhood_intelligence_v1(e)
                row["stage"]="S03";t=topic["run_topic_intent_intelligence_v1"](g,reader)
                row["stage"]="S04";sc=h4["chain"](sections,t,g,e,reader)
                row["stage"]="S05";l,trace,error=h5["chain"](logic,sc);need(not error,"S05 "+str(error));record["logical"]=l;lh=sha(enc(l))
                row["stage"]="S06";r=rel["run_reader_grounded_relational_intelligence_v1"](l,e,reader,body);record["relational"]=r;rh=sha(enc(r))
                if previous_output is not None:need(r==previous_output,"R13 exact S06 output changed")
                row["upstream_exact_R13"]=True if previous_output is not None else None
                need((sha(enc(reader)),sha(enc(e)),sha(enc(l)))==(readhash,eh,lh),"Upstream mutated")
                result=r;trace=[];record["causal_trace"]=trace;start=time.perf_counter()
                for step in STAGES:
                    row["stage"]=step
                    if step==STAGES[0]:
                        receipt=s07[step](r);record["intake"]=receipt;trace.append({"stage":step,"output_sha256":sha(enc(receipt))});continue
                    if step==STAGES[-1]:
                        record["precert_output"]=result
                        row.update(assess(result,r,body,expected,kind))
                        b=enc(result);gz=gzip.compress(b,compresslevel=6,mtime=0)
                        need(gzip.decompress(gz)==b,"JSON compression roundtrip")
                        row.update(json_bytes=len(b),gzip_bytes=len(gz),lossless_json_gzip=True,build_seconds=time.perf_counter()-start)
                    result=s07[step](result,e) if step==STAGES[4] else s07[step](result)
                    trace.append({"stage":step,"output_sha256":sha(enc(result)),"article_identity":result.get("article_identity")})
                record["certified_output"]=result;row["native_certified"]=True
                row["stage"]="S08 intake";record["s08_intake"]=s08["validate_quantitative_intelligence_intake_v1"](result);row["s08_accepted"]=True;row["status"]="OBSERVED"
            except Exception as exc:
                row["status"]="CERTIFICATION_REVIEW" if row["stage"]==STAGES[-1] else "EXECUTION_REVIEW"
                row["error"]=repr(exc);record["traceback"]=traceback.format_exc()
            finally:
                entity.SEMANTIC_VOCAB_ROOT=original_vocab
            if "relational" in record:
                need(sha(enc(record["relational"]))==rh and sha(enc(record["entity"]))==eh and sha(enc(record["logical"]))==lh and sha(enc(reader))==readhash,"S07 mutated protected inputs")
            if "precert_output" in record and not control_rows and record["relational"]["relational_claim_units"]:
                base=record["relational"]
                for kind_control in ("wrong_schema","wrong_status","missing_identity","empty_article_id","duplicate_claim","altered_claim_span","altered_claim_text"):
                    bad=copy.deepcopy(base)
                    if kind_control=="wrong_schema":bad["schema_version"]="INVALID"
                    elif kind_control=="wrong_status":bad["status"]="INVALID"
                    elif kind_control=="missing_identity":bad.pop("article_identity")
                    elif kind_control=="empty_article_id":bad["article_identity"]["article_id"]=""
                    elif kind_control=="duplicate_claim":bad["relational_claim_units"].append(copy.deepcopy(bad["relational_claim_units"][0]))
                    elif kind_control=="altered_claim_span":bad["relational_claim_units"][0]["article_start_char"]=-1
                    elif kind_control=="altered_claim_text":bad["relational_claim_units"][0]["text"]="TAMPERED SOURCE"
                    c={"control":kind_control}
                    try:s07[STAGES[0]](bad);c["rejected"]=False
                    except s07["CausalIntelligenceError"] as exc:c.update(rejected=True,error=str(exc))
                    except Exception as exc:c.update(rejected=None,error=repr(exc))
                    control_rows.append(c);print("CONTROL |",kind_control,"|",c["rejected"],flush=True)
            record["observation"]=row;rows.append(row);save("cases/"+name+"/"+mode+".json",record)
            print(row["status"],"|",name,mode,"| semantic",str(row.get("semantic_matches","N/A"))+"/"+str(row.get("semantic_checks","N/A")),"| cert",row["native_certified"],"| S08",row["s08_accepted"],"|",row.get("error",""),flush=True)
        for did in ids:
            matches=[m for m in manifest if m["document_id"]==did];need(len(matches)==1,"Real identity "+did);m=matches[0]
            p=(ROOT/m["body_ref"]).resolve();need(p.is_relative_to(ROOT),"Body path");FIXED[p]=m["body_file_sha256"];body=pin(p,FIXED[p]).decode("utf-8")
            need(sha(body.encode())==m["content_hash"],"Canonical body hash")
            reader=json.loads(prior.read("cases/"+did+"/reader.json"))
            for mode in ("original_vocabulary","no_vocabulary"):
                old=json.loads(prior.read("cases/"+did+"/"+mode+".json"))
                need(old["row"]["status"]=="EXACT" and sha(enc(old["output"]))==old["row"]["output_sha256"],"R13 row")
                run_case(did,mode,reader,body,None,[],"real",old["output"])
        for name,title,body,expected,kind in FIXTURES:
            reader=h1["synthetic"](struct,prod,"s07_"+name,title,body)
            for mode in ("original_vocabulary","no_vocabulary"):run_case(name,mode,reader,body,title,expected,kind)
        verify();verify_fixed();need(not absent.exists(),"Vocabulary boundary changed")
        need(len(rows)==8+2*len(FIXTURES),"Case inventory")
        report={"status":"S07_CAPABILITY_BASELINE_RECORDED","runs":rows,"controls":control_rows,"actual_runs":8,"fresh_cases":len(FIXTURES),"certified_runs":sum(r["native_certified"] for r in rows),"s08_accepted":sum(r["s08_accepted"] for r in rows),"installed_fingerprints":sources,"s07_sha256":FIXED[ROOT/S07],"s08_sha256":FIXED[ROOT/S08],"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO","member_sha256":dict(members)}
        z.writestr("report.json",enc(report))
    with zipfile.ZipFile(output) as z:
        need(z.testzip() is None and set(z.namelist())==set(members)|{"report.json"} and len(z.namelist())==len(members)+1,"Archive inventory")
        for n,h in members.items():need(sha(z.read(n))==h,"Archive member "+n)
        need(json.loads(z.read("report.json"))==report,"Report readback")
    print("STATUS:",report["status"],flush=True)
    print("ATTEMPTED:",len(rows),"| PRE-CERT OBSERVATIONS:",sum("semantic_checks" in r for r in rows),"| CERTIFIED:",report["certified_runs"],"| S08:",report["s08_accepted"],flush=True)
    print("CERTIFICATION REVIEWS:",sum(r["status"]=="CERTIFICATION_REVIEW" for r in rows),"| OTHER EXECUTION REVIEWS:",sum(r["status"]=="EXECUTION_REVIEW" for r in rows),flush=True)
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO",flush=True)
    print("EVIDENCE:",output,flush=True);print("EVIDENCE SHA256:",sha(output.read_bytes()),flush=True)
if __name__=="__main__":main()

"""Read-only S04 baseline on exact certified inputs: full existing D-M chain."""
import hashlib,json,zipfile,runpy,sys,traceback,copy
from pathlib import Path
from datetime import datetime
ROOT=Path.cwd().resolve()
HOME=Path.home()
S04="backend/server/semantic_intelligence/section_evidence_intelligence_v1.py"
S04_HASH="2070128186cfd3383075e008dc722991bdd77e5cf24574d52d313ac8ffff0946"
S03_REPORT="S03_R2_PERMANENT_INTEGRATION_CERTIFICATION_20261224_005739_193277.json"
S03_HASH="61c3c8b33afa4607fc2b1f661b716059ac6a83a4e9cf1cd409c84b0b7ad8c409"
S03_ZIP="S03_R2_INSTALLED_REGRESSION_EVIDENCE_20261224_005739_193277.zip"
S03_ZIP_HASH="4a30418361d626df1a0ffb0ba826713bc87b10b692e34a7b702a0d20d15d5197"
R3_REPORT="S03_R3_RESOURCE_EFFICIENCY_20261224_011141_436616.json"
R3_HASH="f6daf6db21d4d88b31ea3bd9d326eafad0a7708fbab025160f2df56fbfc85480"
S01_ZIP="S01_R2_INSTALLED_REGRESSION_EVIDENCE_20261222_111100_486501.zip"
S01_HASH="ca5a877510531bd9533d04e3d19b71fe7e5ee86049ca77b3b879fc446c7ff381"
S02_ZIP="S02_R2_INSTALLED_REGRESSION_EVIDENCE_20261222_220426_538071.zip"
S02_HASH="8ef4c92a2cda93c56cc2d78f2cc18941821fda463868c813f521ee65faa70f37"

def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def say(s):print(s,flush=True)

def chain(ns,t,g,e,r):
    out=ns["build_section_evidence_units_v1"](t,g,e,r)
    for name,other in [
        ("map_structural_evidence_v1",r),("attach_entity_concept_evidence_v1",e),
        ("attach_phrase_neighborhood_evidence_v1",g),("attach_topic_intent_evidence_v1",t),
        ("extract_statement_claim_evidence_v1",r),("score_evidence_strength_v1",None),
        ("measure_evidence_coverage_v1",None),("flag_contradiction_insufficient_evidence_v1",None),
        ("build_final_section_evidence_result_v1",None)]:
        out=ns[name](out,other) if other is not None else ns[name](out)
    return out

def inspect(out,t,g,e,r):
    units=out["section_evidence_units"];sid=[u["section_id"] for u in units]
    expected_order=[s["section_id"] for s in r["semantic_reading_model"]["sections"]]
    need(sid==expected_order==out["canonical_section_order"],"Section order drift")
    need(out["status"]=="SECTION_EVIDENCE_RESULT_COMPLETE" and out["document_id"]==r["document_id"] and out["content_hash"]==r["content_hash"],"Output identity drift")
    expected_obj=sum(len(set(o["section_ids"])&set(sid)) for o in e["complete_semantic_objects"])
    actual_obj=sum(len(u["entity_concept_evidence"]["semantic_objects"]) for u in units)
    expected_pairs={(x["neighborhood_id"],section) for x in g["complete_neighborhoods"] for section in x["shared_section_ids"]}
    actual_pairs={(x["neighborhood_id"],u["section_id"]) for u in units for x in u["phrase_neighborhood_evidence"]["neighborhoods"]}
    actual_links=sum(len(u["topic_intent_evidence"]["link_intents"]) for u in units)
    actual_anchors=sum(len(u["topic_intent_evidence"]["anchor_purposes"]) for u in units)
    missing_obj_id=sum("semantic_identity_key" not in o for u in units for o in u["entity_concept_evidence"]["semantic_objects"])
    missing_pair_identity=sum("left_semantic_identity_key" not in p or "right_semantic_identity_key" not in p for u in units for p in u["phrase_neighborhood_evidence"]["neighborhoods"])
    statement_rows=[x for u in units for x in u["claim_evidence"]["statements"]]
    missing_spans=sum(not isinstance(x.get("article_start_char"),int) or not isinstance(x.get("article_end_char"),int) for x in statement_rows)
    return {
        "section_count":len(units),"expected_section_object_refs":expected_obj,"attached_section_object_refs":actual_obj,
        "object_reference_difference":expected_obj-actual_obj,
        "expected_neighborhood_section_refs":len(expected_pairs),"attached_neighborhood_section_refs":len(actual_pairs),
        "missing_neighborhood_refs":len(expected_pairs-actual_pairs),"unexpected_neighborhood_refs":len(actual_pairs-expected_pairs),
        "expected_link_intents":len(t["link_intents"]),"attached_link_intents":actual_links,
        "expected_anchor_purposes":len(t["anchor_purposes"]),"attached_anchor_purposes":actual_anchors,
        "object_records_missing_semantic_identity_key":missing_obj_id,"neighborhood_records_missing_identity_keys":missing_pair_identity,
        "statement_records_missing_absolute_spans":missing_spans,
        "claim_candidates":[x["text"] for x in statement_rows if x.get("claim_candidate") is True],
        "summary":out["article_evidence_summary"],"boundaries":out["processing_boundaries"]
    }

def controls(ns,t,g,e,r):
    rows=[]
    def test(name,mutate):
        a,b,c,d=copy.deepcopy((t,g,e,r));mutate(a,b,c,d)
        try:chain(ns,a,b,c,d)
        except ns["SectionEvidenceIntelligenceError"] as ex:
            row={"case":name,"rejected":True,"error":str(ex)}
        except Exception as ex:
            row={"case":name,"rejected":False,"unexpected_exception":repr(ex)}
        else:row={"case":name,"rejected":False}
        rows.append(row);say("CONTROL | "+name+" | "+("REJECTED" if row["rejected"] else "REVIEW"))
    test("wrong_topic_article_id",lambda a,b,c,d:a.update(article_id="invalid"))
    test("wrong_topic_hash",lambda a,b,c,d:a.update(content_hash="invalid"))
    test("missing_complete_entity_inventory",lambda a,b,c,d:c.pop("complete_semantic_objects",None))
    test("missing_complete_neighborhood_inventory",lambda a,b,c,d:b.pop("complete_neighborhoods",None))
    test("missing_topic_link_intents",lambda a,b,c,d:a.update(link_intents=[]))
    test("missing_topic_anchor_purposes",lambda a,b,c,d:a.update(anchor_purposes=[]))
    return rows

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    report=json.loads(pin(HOME/S03_REPORT,S03_HASH))
    resource=json.loads(pin(HOME/R3_REPORT,R3_HASH))
    need(report["status"]=="S03_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and report["installed"] is True and report["protected_inputs_preserved"] is True and not report["errors"],"S03 authority")
    need(resource["status"]=="S03_R3_RESOURCE_BASELINE_RECORDED" and resource["actual_articles"]==4 and resource["protected_inputs_preserved"] is True and all(x["exact_output_preserved"] and x["lossless_roundtrip"] for x in resource["measurements"]),"S03 R3 authority")
    need(len(report["runs"])==34 and len(report["upstream_exclusions"])==2 and len(report["native_fixtures"])==6 and all(x["matches"] for x in report["native_fixtures"]),"S03 evidence counts")
    fixed={ROOT/p:h for p,h in report["installed_fingerprints"].items()}
    need(fixed[ROOT/S04]==S04_HASH,"Exact S04 authority")
    fixed.update({HOME/S03_REPORT:S03_HASH,HOME/R3_REPORT:R3_HASH,HOME/S03_ZIP:S03_ZIP_HASH,HOME/S01_ZIP:S01_HASH,HOME/S02_ZIP:S02_HASH})
    def verify():
        for p,h in fixed.items():pin(p,h)
    verify()
    ns=runpy.run_path(str(ROOT/S04))
    say("PASS | S03/R3 authority, installed sources, S01/S02/S03 evidence verified")
    rows=[];errors=[];checks=[]
    path=HOME/("S04_CAPABILITY_BASELINE_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with zipfile.ZipFile(HOME/S01_ZIP) as a,zipfile.ZipFile(HOME/S02_ZIP) as b,zipfile.ZipFile(HOME/S03_ZIP) as c,zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED) as z:
        need(all(x.testzip() is None for x in (a,b,c)),"Pinned evidence archive integrity")
        def execute(name,mode,t,g,e,r):
            key=name+"/"+mode+".json"
            before=sha(enc([t,g,e,r]))
            try:
                out=chain(ns,t,g,e,r)
                info=inspect(out,t,g,e,r)
                need(sha(enc([t,g,e,r]))==before,"Upstream evidence mutated")
                content=enc(out)
                z.writestr("outputs/"+key,content)
                rows.append({"case":name,"mode":mode,"output_sha256":sha(content),**info})
                say(f"OBSERVED | {name} | {mode} | objects={info['attached_section_object_refs']}/{info['expected_section_object_refs']} | neighborhoods={info['attached_neighborhood_section_refs']}/{info['expected_neighborhood_section_refs']} | claims={len(info['claim_candidates'])} | spanless={info['statement_records_missing_absolute_spans']}")
                if name=="command" and mode=="native":checks.extend(controls(ns,t,g,e,r))
            except Exception as ex:
                traceback.print_exc();errors.append({"case":name,"mode":mode,"error":repr(ex)})
                say("REVIEW | "+key+" | "+repr(ex))
        for row in report["runs"]:
            name,mode=row["case"],row["mode"];key=name+"/"+mode+".json"
            tbytes=c.read("outputs/"+key);need(sha(tbytes)==row["output_sha256"],"S03 output fingerprint "+key)
            execute(name,mode,json.loads(tbytes),json.loads(b.read(key)),json.loads(a.read(key))["output"],json.loads(a.read(name+"/reader.json")))
        for row in report["native_fixtures"]:
            name=row["case"];v=json.loads(c.read("native/"+name+".json"))
            need(v["output"]["article_content_intent"]["content_intent"]==row["observed"],"Native fixture lineage")
            execute(name,"native",v["output"],v["graph"],v["entity"],v["reader"])
        verify()
        result={"status":"S04_CAPABILITY_BASELINE_RECORDED","expected_runs":40,"completed_runs":len(rows),"upstream_exclusions":report["upstream_exclusions"],"runs":rows,"controls":checks,"errors":errors,"S04_source_sha256":S04_HASH,"S03_authority_sha256":S03_HASH,"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO","scope":"Diagnostic baseline only; review actual coverage, identity preservation, claim candidates and invalid inputs before qualification."}
        z.writestr("source/section_evidence_intelligence_v1.py",pin(ROOT/S04,S04_HASH))
        z.writestr("baseline_report.json",enc(result))
    with zipfile.ZipFile(path) as z:need(z.testzip() is None and z.read("baseline_report.json")==enc(result),"Evidence archive integrity")
    say("STATUS: "+result["status"])
    say(f"COMPLETED: {len(rows)}/40 | ERRORS: {len(errors)} | EXCLUSIONS: 2 | CONTROLS REJECTED: {sum(x['rejected'] for x in checks)}/{len(checks)}")
    say(f"EVIDENCE: {path}");say("EVIDENCE SHA256: "+sha(path.read_bytes()));say("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    return 0
if __name__=="__main__":sys.exit(main())

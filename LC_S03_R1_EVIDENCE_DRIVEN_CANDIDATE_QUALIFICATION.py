"""S03 isolated evidence-driven candidate qualification; does not install sources."""
import base64,copy,hashlib,io,json,runpy,sys,traceback,zipfile,zlib
from pathlib import Path
from datetime import datetime
ROOT=Path.cwd().resolve()
HOME=Path.home()
BASE="LC_S03_CAPABILITY_BASELINE_QUALIFICATION.py"
BASE_HASH="09eead6ad7ae1bb86680b9af6e4a4ae282ea2eaa36ece2ef29b70eb56f0ec836"
BASE_ZIP="S03_CAPABILITY_BASELINE_EVIDENCE_20261222_230845_122251.zip"
BASE_ZIP_HASH="0ddd2321fa276e4cc7eff2c82d3457a2a08147f05926e558e3f38c9e45e9eddf"
CANDIDATE_HASH="31590df73874b44bf9fc0840c90906aba801e43d5012a4904e2848be0dcf7d48"
CANDIDATE_B64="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"
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(path,h):
    need(path.is_file() and not path.is_symlink(),"Missing file: "+str(path))
    b=path.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(path));return b
def say(s):print(s,flush=True)
def candidate():
    data=zlib.decompress(base64.b64decode(CANDIDATE_B64,validate=True))
    need(sha(data)==CANDIDATE_HASH,"Candidate fingerprint")
    return data
def module(data,path):
    ns={"__name__":"s03_r1_isolated","__file__":str(path)}
    exec(compile(data,str(path),"exec"),ns)
    return ns
def ensure_result(out,g,r,e,s04,ns):
    a=out["article_content_intent"]
    need(not (all(v==0 for v in a["intent_scores"].values()) and a["content_intent"]!="general_information"),"Zero-evidence specific article intent")
    need(len(out["section_content_intents"])==len(r["semantic_reading_model"]["sections"]),"Section inventory")
    pairs={(x["neighborhood_id"],sid):x for x in g["neighborhoods"] for sid in x["shared_section_ids"]}
    links=out["link_intents"];anchors=out["anchor_purposes"]
    need(len(links)==len(pairs) and len({(x["neighborhood_id"],x["section_id"]) for x in links})==len(pairs),"Link-intent evidence coverage")
    expected={(nid,sid,tuple(x[side+"_semantic_identity_key"])) for (nid,sid),x in pairs.items() for side in ("left","right")}
    actual={(x["neighborhood_id"],x["section_id"],tuple(x["semantic_identity_key"])) for x in anchors}
    need(actual==expected and len(anchors)==len(expected),"Anchor identity loss/duplicate")
    for x in links:
        ref=pairs[(x["neighborhood_id"],x["section_id"])]
        need(all(x[side+"_semantic_identity_key"]==ref[side+"_semantic_identity_key"] for side in ("left","right")),"Link identity drift")
    profiles=out["intent_aggregation"]["article_anchor_profiles"]
    identities={tuple(p["semantic_identity_key"]) for p in profiles}
    need(identities=={x[2] for x in expected} and len(identities)==len(profiles),"Anchor profile identity merge")
    source={(p["unit_id"],p["unit_start_char"],p["unit_end_char"]):p for _,_,p in ns["_canonical_sentence_units"](r)}
    sentence_records=0
    for decision in [a,*out["section_content_intents"]]:
        for intent,ev in decision["decision_evidence"].items():
            for ref in ev["sentence_evidence"]:
                p=source[(ref["unit_id"],ref["unit_start_char"],ref["unit_end_char"])]
                need(all(ref[k]==v for k,v in p.items()),"Decision citation mismatch")
                if "section_id" in decision:need(ref["section_id"]==decision["section_id"],"Cross-section decision evidence")
                sentence_records+=1
    need(all(v is False for k,v in out["processing_boundaries"].items() if k not in ("article_local_only","content_intent_inferred","link_intent_inferred","anchor_purpose_inferred")),"Out-of-scope decision")
    s04["validate_section_evidence_intake_v1"](out,g,e,r)
    return sentence_records

def extra_controls(ns,g,r):
    run=ns["run_topic_intent_intelligence_v1"];rows=[]
    def check(name,change):
        x,y=copy.deepcopy(g),copy.deepcopy(r);change(x,y)
        try:run(x,y)
        except ns["TopicIntentIntelligenceError"] as ex:rows.append({"control":name,"rejected":True,"error":str(ex)})
        else:rows.append({"control":name,"rejected":False})
        say("CONTROL | "+name+" | "+("REJECTED" if rows[-1]["rejected"] else "ACCEPTED"))
    def both(x,key,value):
        x["neighborhoods"][0][key]=value;x["complete_neighborhoods"][0][key]=value
    check("invalid_confidence",lambda x,y:both(x,"neighborhood_confidence",2.0))
    check("altered_neighborhood_identity",lambda x,y:both(x,"neighborhood_id","forged"))
    check("missing_linguistic_body_unit",lambda x,y:y["article_linguistic_evidence"].update(linguistic_units=[u for u in y["article_linguistic_evidence"]["linguistic_units"] if u["region"]!="BODY"]))
    def bad_span(x,y):
        u=next(u for u in y["article_linguistic_evidence"]["linguistic_units"] if u["region"]=="BODY")
        u["sentences"][0]["surface_text"]="altered"
    check("altered_sentence_span",bad_span)
    return rows

def replay(ns,s04,codec,cert,old_report,a,b,baseline_zip,z,baseline):
    rows=[];excluded=[];controls=[];errors=[]
    indexed={(x["case"],x["mode"]):x for x in old_report["runs"]}
    for row in cert["runs"]:
        name,mode=row["case"],row["mode"];key=name+"/"+mode+".json"
        if row["status"]=="PASS_EXPECTED_NO_HANDOFF":
            excluded.append(key);continue
        try:
            old=indexed[(name,mode)]
            need(sha(baseline_zip.read("outputs/"+key))==old["output_sha256"],"Baseline output authority")
            g=json.loads(b.read(key));r=json.loads(a.read(name+"/reader.json"));e=json.loads(a.read(key))["output"]
            before=sha(enc([g,r,e]))
            restored=codec["decode_phrase_neighborhood_compact_v1"](codec["encode_phrase_neighborhood_compact_v1"](g))
            need(enc(restored)==enc(g),"S02 compact identity")
            out=ns["run_topic_intent_intelligence_v1"](restored,r)
            refs=ensure_result(out,g,r,e,s04,ns)
            need(enc(ns["run_topic_intent_intelligence_v1"](g,r))==enc(out),"Compact S03 replay drift")
            need(sha(enc([g,r,e]))==before,"Upstream mutation")
            new=out["article_content_intent"]
            rows.append({"case":name,"mode":mode,"old_intent":old["article_intent"],"new_intent":new["content_intent"],"ambiguity":new["ambiguity_status"],"sentence_evidence_records":refs,"link_intents":len(out["link_intents"]),"anchor_purposes":len(out["anchor_purposes"]),"identity_profiles":out["intent_aggregation"]["article_anchor_profile_count"],"s04_intake_accepted":True,"output_sha256":sha(enc(out))})
            z.writestr("outputs/"+key,enc(out))
            say(f"PASS | {name} | {mode} | {old['article_intent']} -> {new['content_intent']} | refs={refs} | S04=ACCEPTED")
            if name=="technology" and mode=="original_vocabulary":
                controls=baseline["controls"](ns,g,r)+extra_controls(ns,g,r)
        except Exception as ex:
            traceback.print_exc();errors.append({"case":name,"mode":mode,"error":repr(ex)})
    return rows,excluded,controls,errors

def native_tests(ns,s04,r5,fixed,z):
    # Use the same certified synthetic reader constructor as S01, with fresh
    # input texts. No fake sentence or dependency annotations are supplied.
    r2=runpy.run_path(str(ROOT/r5["R2"]))
    s01=runpy.run_path(str(ROOT/r2["S01_SCRIPT"]))
    f76=runpy.run_path(str(ROOT/s01["F76"]))
    q=runpy.run_path(str(ROOT/f76["F75"]))
    d3,_=q["helpers"]()
    f76["readonly_guard"]()
    get=q["imports"](d3)
    struct,prod,entity,phrase=map(get,(q["S"],q["P"],q["E"],r5["TARGET"]))
    for m in (struct,prod,entity,phrase):pin(Path(m.__file__),fixed[Path(m.__file__).resolve()])
    fixtures=[
       ("command","Workshop notes","Rotate the adjustment knob. Fasten the mounting bracket. Connect the signal cable.","process_or_instruction"),
       ("comparison","Material properties","Unlike copper, rubber resists electric current. Copper conducts electricity.","comparison_or_evaluation"),
       ("mention","Glossary notes","The word danger appears in the glossary. The word risk appears in the index.","general_information"),
       ("neutral","Materials research","Graphene conducts electricity. Graphene has a hexagonal lattice.","general_information"),
       ("measurement","Sensor readings","The sensor measures temperature. The meter records voltage.","measurement_or_monitoring"),
       ("risk","Equipment notes","Damaged cables may cause electrical hazards. Loose connections can create fire hazards.","risk_or_safety"),
    ]
    rows=[];errors=[]
    for name,title,body,wanted in fixtures:
        try:
            reader=s01["synthetic"](struct,prod,"s03_"+name,title,body)
            entity_out=entity.run_entity_concept_intelligence_v1(reader)
            g=phrase.run_phrase_neighborhood_intelligence_v1(entity_out)
            before=sha(enc([reader,entity_out,g]))
            out=ns["run_topic_intent_intelligence_v1"](g,reader)
            refs=ensure_result(out,g,reader,entity_out,s04,ns)
            need(sha(enc([reader,entity_out,g]))==before,"Native fixture mutated")
            observed=out["article_content_intent"]["content_intent"]
            matches=observed==wanted
            rows.append({"case":name,"expected":wanted,"observed":observed,"matches":matches,"sentence_records":refs})
            z.writestr("native/"+name+".json",enc({"body":body,"reader":reader,"entity":entity_out,"graph":g,"output":out}))
            say(f"{'PASS' if matches else 'REVIEW'} | NATIVE {name} | {wanted} -> {observed}")
        except Exception as ex:
            traceback.print_exc();errors.append({"case":name,"error":repr(ex)})
    return rows,errors

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    pin(ROOT/BASE,BASE_HASH);baseline=runpy.run_path(str(ROOT/BASE))
    pin(ROOT/baseline["R5"],baseline["R5_HASH"]);r5=runpy.run_path(str(ROOT/baseline["R5"]))
    report=json.loads(pin(HOME/baseline["R5_REPORT"],baseline["R5_REPORT_HASH"]))
    need(report["status"]=="S02_R5_PERMANENT_COMPACT_SERIALIZATION_CERTIFICATION_PASSED" and not report["errors"],"S02 authority")
    r2,r4,r3,r3_report,cert,_,_,fixed,verify=r5["prepare"](True)
    fixed.update({ROOT/BASE:BASE_HASH,HOME/BASE_ZIP:BASE_ZIP_HASH,ROOT/baseline["R5"]:baseline["R5_HASH"],HOME/baseline["R5_REPORT"]:baseline["R5_REPORT_HASH"],ROOT/baseline["S03"]:baseline["S03_HASH"],ROOT/baseline["S04"]:baseline["S04_HASH"]})
    verify()
    s03=pin(ROOT/baseline["S03"],baseline["S03_HASH"])
    data=candidate()
    ns=module(data,ROOT/baseline["S03"])
    s04=runpy.run_path(str(ROOT/baseline["S04"]));codec=runpy.run_path(str(ROOT/r5["TARGET"]))
    path=HOME/("S03_R1_CANDIDATE_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with zipfile.ZipFile(io.BytesIO(pin(HOME/BASE_ZIP,BASE_ZIP_HASH))) as base,zipfile.ZipFile(io.BytesIO(pin(HOME/r3["S01_ZIP"],r3["S01_ZIP_HASH"]))) as a,zipfile.ZipFile(io.BytesIO(pin(HOME/r3["S02_ZIP"],r3["S02_ZIP_HASH"]))) as b,zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED) as z:
        need(all(x.testzip() is None for x in (base,a,b)),"Authority archive integrity")
        old_report=json.loads(base.read("baseline_report.json"))
        need(old_report["status"]=="S03_CAPABILITY_BASELINE_RECORDED" and not old_report["errors"] and len(old_report["runs"])==34 and base.read("source/topic_intent_intelligence_v1.py")==s03,"Baseline authority")
        rows,excluded,controls,errors=replay(ns,s04,codec,cert,old_report,a,b,base,z,baseline)
        probes=baseline["probe"](ns)
        native,native_errors=native_tests(ns,s04,r5,fixed,z)
        verify()
        passed=len(rows)==34 and len(excluded)==2 and len(controls)==10 and all(x["rejected"] for x in controls) and len(probes)==10 and all(x["matches_expected"] for x in probes) and len(native)==6 and all(x["matches"] for x in native) and not errors and not native_errors
        result={"status":"S03_R1_CANDIDATE_QUALIFICATION_PASSED" if passed else "S03_R1_CANDIDATE_REVIEW_REQUIRED","runs":rows,"upstream_exclusions":excluded,"controls":controls,"probes":probes,"native_fixtures":native,"errors":errors+native_errors,"candidate_sha256":CANDIDATE_HASH,"original_sha256":baseline["S03_HASH"],"baseline_evidence_sha256":BASE_ZIP_HASH,"s02_r5_report_sha256":baseline["R5_REPORT_HASH"],"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO","scope":"Evidence-driven heuristics, not universal semantic accuracy; archived article replays test compatibility and evidence coverage, fresh synthetic articles test specified intent labels."}
        z.writestr("candidate.py",data);z.writestr("candidate_report.json",enc(result))
    with zipfile.ZipFile(path) as z:need(z.testzip() is None and z.read("candidate.py")==data and z.read("candidate_report.json")==enc(result),"Evidence readback")
    say("STATUS: "+result["status"])
    say(f"REPLAY: {len(rows)}/34 | EXCLUSIONS: {len(excluded)}/2 | CONTROLS: {sum(x['rejected'] for x in controls)}/10 | DIRECT PROBES: {sum(x['matches_expected'] for x in probes)}/10 | NATIVE FIXTURES: {sum(x['matches'] for x in native)}/6")
    say("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    say("EVIDENCE: "+str(path));say("EVIDENCE SHA256: "+sha(path.read_bytes()))
    return 0 if passed else 1
if __name__=="__main__":sys.exit(main())

"""Read-only S03 baseline: exact S01/S02 evidence replay, S04 intake, classifier and integrity probes."""
import copy, hashlib, io, json, runpy, sys, traceback, zipfile
from pathlib import Path
from datetime import datetime
ROOT=Path.cwd().resolve()
HOME=Path.home()
R5="LC_S02_R5_PERMANENT_COMPACT_SERIALIZATION_CERTIFICATION.py"
R5_HASH="181f004d98315aa81a03205112e728145eae5fef89db6e0899b2158c0299adb5"
R5_REPORT="S02_R5_PERMANENT_COMPACT_SERIALIZATION_CERTIFICATION_20261222_225741_352506.json"
R5_REPORT_HASH="dce923fa712aabc367c64c82623ea9ee414206f031f1675678238a124dc7997c"
S03="backend/server/semantic_intelligence/topic_intent_intelligence_v1.py"
S03_HASH="456f5802fab20aaca5e77cc8f91b1afa3ed054e264056e62fc7d535589cae51a"
S04="backend/server/semantic_intelligence/section_evidence_intelligence_v1.py"
S04_HASH="2070128186cfd3383075e008dc722991bdd77e5cf24574d52d313ac8ffff0946"
TARGET="backend/server/semantic_intelligence/phrase_neighborhood_intelligence_v1.py"
NEW="79200b62f60f50ab25907c5a55e22f98e94753daecc4786ab99dcd89e76f0947"
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def say(s):print(s,flush=True)
def probe(ns):
    infer=ns["_infer_content_intent_v1"]
    # Direct text-classifier probes, not fabricated canonical reader outputs.
    fixtures=[
      ("neutral","Processor architecture","The processor contains multiple cores.","general_information"),
      ("explicit_instruction","","Attach the bracket. Tighten the screws. Connect the cable.","process_or_instruction"),
      ("implicit_comparison","","Unlike copper, rubber resists electric current.","comparison_or_evaluation"),
      ("explicit_comparison","Comparison","The two materials differ in durability.","comparison_or_evaluation"),
      ("definition","What is a solar inverter?","A solar inverter converts direct current into alternating current.","definition_or_overview"),
      ("measurement","Measurement","The sensor records temperature every second.","measurement_or_monitoring"),
      ("incidental_risk","","The word danger appears in the glossary. The word risk appears in the index.","general_information"),
      ("not_instruction","","The manual contains the words step and instructions.","general_information"),
      ("empty","","","general_information"),
      ("summary","Summary","The preceding sections cover the same design.","summary_or_conclusion"),
    ]
    rows=[]
    for name,heading,body,expected in fixtures:
        out=infer(heading=heading,text=body)
        row={"case":name,"heading":heading,"text":body,"expected_intent":expected,"actual":out,"matches_expected":out["content_intent"]==expected}
        rows.append(row);say(f"PROBE | {name} | expected={expected} | observed={out['content_intent']} | {out['ambiguity_status']}")
    return rows

def controls(ns,g,r):
    run=ns["run_topic_intent_intelligence_v1"]
    rows=[]
    def check(name,mutate):
        x,y=copy.deepcopy(g),copy.deepcopy(r)
        mutate(x,y)
        try:
            out=run(x,y)
            row={"control":name,"rejected":False,"link_intents":len(out["link_intents"]),"anchor_purposes":len(out["anchor_purposes"])}
        except ns["TopicIntentIntelligenceError"] as ex:
            row={"control":name,"rejected":True,"error":str(ex)}
        rows.append(row);say("CONTROL | "+name+" | "+("REJECTED" if row["rejected"] else "ACCEPTED (REVIEW)"))
    check("wrong_article_identity",lambda x,y:x.update(article_id="wrong"))
    check("wrong_content_hash",lambda x,y:x.update(content_hash="wrong"))
    check("negative_neighborhood_count",lambda x,y:x.update(neighborhood_count=-1))
    check("missing_complete_inventory",lambda x,y:x.pop("complete_neighborhoods"))
    def invalid_section(x,y):
        x["neighborhoods"][0]["shared_section_ids"]=["unknown_section"]
        x["complete_neighborhoods"][0]["shared_section_ids"]=["unknown_section"]
    check("unknown_section_reference",invalid_section)
    def duplicate(x,y):
        x["neighborhoods"].append(copy.deepcopy(x["neighborhoods"][0]))
        x["complete_neighborhoods"].append(copy.deepcopy(x["complete_neighborhoods"][0]))
        x["neighborhood_count"]+=1;x["eligible_neighborhood_count"]+=1
    check("duplicate_neighborhood_record",duplicate)
    return rows

def exercise(ns,s04,codec,cert,a,b,z):
    run=ns["run_topic_intent_intelligence_v1"];validate=s04["validate_section_evidence_intake_v1"]
    rows=[];excluded=[];negative=[];errors=[]
    for case in cert["runs"]:
        name,mode=case["case"],case["mode"];key=name+"/"+mode+".json"
        if case["status"]=="PASS_EXPECTED_NO_HANDOFF":
            need(name=="insufficient" and key not in b.namelist(),"Unexpected upstream exclusion")
            excluded.append({"case":name,"mode":mode,"reason":"Certified S02 insufficient-evidence rejection; no S03 entry"});continue
        need(case["status"]=="PASS","Unexpected S02 run status")
        try:
            g=json.loads(b.read(key));r=json.loads(a.read(name+"/reader.json"));e=json.loads(a.read(key))["output"]
            before=sha(enc([g,r,e]))
            restored=codec["decode_phrase_neighborhood_compact_v1"](codec["encode_phrase_neighborhood_compact_v1"](g))
            need(enc(restored)==enc(g),"S02 compact canonical replay drift")
            out=run(restored,r)
            need(enc(run(g,r))==enc(out),"S03 compact/restored compatibility drift")
            intake=validate(out,g,e,r)
            need(sha(enc([g,r,e]))==before,"Upstream evidence mutation")
            ar=out["article_content_intent"]
            zero=all(v==0 for v in ar["intent_scores"].values())
            row={"case":name,"mode":mode,"article_intent":ar["content_intent"],"ambiguity":ar["ambiguity_status"],"confidence":ar["intent_confidence"],"all_intent_scores_zero":zero,
                "zero_evidence_specific_intent":zero and ar["content_intent"]!="general_information",
                "section_intents":len(out["section_content_intents"]),"link_intents":len(out["link_intents"]),"anchor_purposes":len(out["anchor_purposes"]),
                "anchor_identity_fields":sorted({k for p in out["anchor_purposes"] for k in p if "identity" in k}),
                "s04_intake_accepted":True,"output_sha256":sha(enc(out))}
            rows.append(row);z.writestr("outputs/"+key,enc(out));z.writestr("s04_intake/"+key,enc(intake))
            say(f"OBSERVED | {name} | {mode} | intent={ar['content_intent']} | zero_scores={zero} | S04=ACCEPTED")
            if name=="technology" and mode=="original_vocabulary":negative=controls(ns,g,r)
        except Exception as ex:
            errors.append({"case":name,"mode":mode,"error":repr(ex)});traceback.print_exc()
    need(len(rows)+len(errors)+len(excluded)==36,"Incomplete corpus evidence replay")
    return rows,excluded,negative,errors

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project virtual environment with -B required")
    report=json.loads(pin(HOME/R5_REPORT,R5_REPORT_HASH))
    need(report["status"]=="S02_R5_PERMANENT_COMPACT_SERIALIZATION_CERTIFICATION_PASSED" and report["installed"] is True and report["protected_inputs_preserved"] and report["reader_certification_preserved"] and report["s01_certification_preserved"] and report["s02_canonical_contract_preserved"] and not report["errors"] and report["canonical_replay_runs"]==36 and report["stress_runs"]==5 and report["controls"]==8 and report["installed_fingerprints"][TARGET]==NEW,"R5 authority")
    pin(ROOT/R5,R5_HASH);r5=runpy.run_path(str(ROOT/R5))
    r2,r4,r3,baseline,cert,data,approved,fixed,verify=r5["prepare"](True)
    fixed.update({ROOT/R5:R5_HASH,HOME/R5_REPORT:R5_REPORT_HASH,ROOT/S03:S03_HASH,ROOT/S04:S04_HASH})
    for p,h in fixed.items():pin(p,h)
    for p,h in report["installed_fingerprints"].items():pin(ROOT/p,h)
    s03=pin(ROOT/S03,S03_HASH);s04bytes=pin(ROOT/S04,S04_HASH)
    ns=runpy.run_path(str(ROOT/S03));s04=runpy.run_path(str(ROOT/S04));codec=runpy.run_path(str(ROOT/TARGET))
    say("PASS | installed reader, S01, S02 R5, exact S03 and S04 sources verified")
    path=HOME/("S03_CAPABILITY_BASELINE_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED) as z,zipfile.ZipFile(io.BytesIO(pin(HOME/r3["S01_ZIP"],r3["S01_ZIP_HASH"]))) as a,zipfile.ZipFile(io.BytesIO(pin(HOME/r3["S02_ZIP"],r3["S02_ZIP_HASH"]))) as b:
        need(a.testzip() is None and b.testzip() is None,"Input archive integrity")
        rows,excluded,negative,errors=exercise(ns,s04,codec,cert,a,b,z)
        probes=probe(ns)
        verify()
        for p,h in fixed.items():pin(p,h)
        result={"status":"S03_CAPABILITY_BASELINE_RECORDED" if not errors and len(negative)==6 else "S03_BASELINE_EXECUTION_REVIEW_REQUIRED","runs":rows,"upstream_exclusions":excluded,"integrity_controls":negative,"direct_classifier_probes":probes,"errors":errors,"s03_sha256":S03_HASH,"s04_sha256":S04_HASH,"s02_r5_report_sha256":R5_REPORT_HASH,"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO","qualification_scope":"Four actual articles and fourteen synthetic upstream fixtures, two vocabulary modes; direct classifier probes are separate and not canonical reader runs. Baseline only, not intelligence certification."}
        z.writestr("baseline_report.json",enc(result));z.writestr("source/topic_intent_intelligence_v1.py",s03);z.writestr("source/section_evidence_intelligence_v1.py",s04bytes)
    with zipfile.ZipFile(path) as z:
        need(z.testzip() is None and z.read("baseline_report.json")==enc(result),"Evidence archive verification")
        for row in rows:need(sha(z.read("outputs/"+row["case"]+"/"+row["mode"]+".json"))==row["output_sha256"],"Output readback")
    say("STATUS: "+result["status"]);say(f"S03 RUNS: {len(rows)}/34 | UPSTREAM NO-HANDOFF: {len(excluded)} | ERRORS: {len(errors)}")
    say(f"ZERO-EVIDENCE SPECIFIC INTENT: {sum(x['zero_evidence_specific_intent'] for x in rows)} | INTEGRITY CONTROLS REJECTED: {sum(x['rejected'] for x in negative)}/{len(negative)} | DIRECT PROBE MATCHES: {sum(x['matches_expected'] for x in probes)}/{len(probes)}")
    say("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    say("EVIDENCE: "+str(path));say("EVIDENCE SHA256: "+sha(path.read_bytes()))
    return 0 if result["status"]=="S03_CAPABILITY_BASELINE_RECORDED" else 1
if __name__=="__main__":sys.exit(main())

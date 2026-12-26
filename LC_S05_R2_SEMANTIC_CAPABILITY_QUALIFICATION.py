"""Fresh article-local semantic capability observations; no installation.
Synthetic reader envelopes use real structural and linguistic producers.
Expected semantic outcomes are declared independently of observed results.
"""
import hashlib, json, runpy, sys, zipfile, traceback, copy
import importlib.metadata as metadata
from pathlib import Path
from datetime import datetime

ROOT=Path.cwd().resolve()
HOME=Path.home().resolve()
B="backend/server/semantic_intelligence/"
R1="S05_R1_EVIDENCE_INTEGRITY_CANDIDATE_20261224_121639_647184.zip"
R1_HASH="9e56adb740a77d22ff1d22c0ed148bf2676b8486dfd23c90fa1fc5043b11cec4"
CANDIDATE="749ae4899a88bc49f5e864e5b7375109a3b32c914c21af51897c24dbd6966ca2"
S04_REPORT="S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_20261224_014557_581869.json"
S04_HASH="ce07a42bb3c9ef326fcbfb8adfee204ffefb4e7e4948fcfcb691dd50635f1a60"
S01_SOURCE="S01_ENTITY_CONCEPT_SOURCE_EVIDENCE_20261221_000046_761134.zip"
S01_HASH="e31ea2c8e474482fca55c742c53669cebfd40b9e9de65e8527efeb20804e90d9"
S01_HELPER="LC_S01_R2_PERMANENT_INTEGRATION_CERTIFICATION.py"
S04_HELPER="LC_S04_CAPABILITY_BASELINE_QUALIFICATION.py"
S05_HELPER="LC_S05_CAPABILITY_BASELINE_QUALIFICATION.py"
S06=B+"relational_intelligence_v1.py"
S06_HASH="920735205f087ba99a644f48c4d0a8a95b916846eb5ff237b71707764ead3f2d"

def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    data=p.read_bytes();need(sha(data)==h,"Fingerprint mismatch: "+str(p));return data
def say(msg):print(msg,flush=True)

# Each assertion specifies a mapping inventory and required roles/text or a
# negative expectation. No expected results are derived from S05 itself.
def has(key,fields):return {"inventory":key,"operator":"contains","fields":fields}
def empty(key):return {"inventory":key,"operator":"empty"}
def clause(key,left,a,right,b):
    return has(key,{left+".text":a,right+".text":b})
PRE="premise_conclusion_mappings"
COND="conditional_mappings"
QUAL="qualification_mappings"
EXC="exception_mappings"
INTRA="intra_claim_support_clarification_contrast_mappings"
CROSS="cross_claim_support_clarification_contrast_mappings"
TENSION="logical_tension_candidates"
CHAIN="logical_chains"
RELATIONS=(PRE,COND,QUAL,EXC,INTRA,CROSS,TENSION,CHAIN,"eligible_finalized_chain_edges")
FIXTURES=[
 ("reason_after","Equipment performance","The pump stopped because the power supply failed.",
  [clause(PRE,"premise","power supply failed","conclusion","pump stopped")],False),
 ("reason_before","Workshop testing","Because the power supply failed, the pump stopped.",
  [clause(PRE,"premise","power supply failed","conclusion","pump stopped")],False),
 ("condition_before","Network reliability","If the primary server fails, the backup server starts.",
  [clause(COND,"condition","primary server fails","consequent","backup server starts")],False),
 ("condition_after","Warehouse automation","The alarm sounds if the storage temperature rises.",
  [clause(COND,"condition","storage temperature rises","consequent","alarm sounds")],False),
 ("unless","Irrigation controls","The irrigation pump runs unless the reservoir is empty.",
  [dict(clause(COND,"condition","reservoir is empty","consequent","irrigation pump runs"),fields={"condition.text":"reservoir is empty","consequent.text":"irrigation pump runs","discourse_marker":"unless"})],False),
 ("possibility","Materials research","The coating may reduce corrosion.",
  [has(QUAL,{"qualification_kind":"EPISTEMIC_POSSIBILITY","qualified_scope":"coating may reduce corrosion"}),empty(PRE)],False),
 ("exception","Library access","All visitors need a ticket except staff members.",
  [has(EXC,{"exception_scope":"staff members"})],False),
 ("intra_contrast","Energy alternatives","Solar panels generate electricity during daylight, but batteries supply electricity at night.",
  [has(INTRA,{"relation_type":"INTRA_CLAIM_CONTRAST","left_clause.text":"solar panels generate electricity","right_clause.text":"batteries supply electricity"})],False),
 ("cross_contrast","Transport comparison","Electric trains produce no exhaust at the point of use. However, diesel trains emit exhaust.",
  [has(CROSS,{"relation_type":"CROSS_CLAIM_CONTRAST","source_claim_text":"electric trains produce no exhaust","target_claim_text":"diesel trains emit exhaust"})],False),
 ("cross_support","Crop observations","The greenhouse supports plant growth. For example, tomato plants grow inside the greenhouse.",
  [has(CROSS,{"relation_type":"CROSS_CLAIM_CLARIFICATION_EXAMPLE","source_claim_text":"greenhouse supports plant growth","target_claim_text":"tomato plants grow inside the greenhouse"})],False),
 ("cross_conclusion","Engineering report","The water tank is empty. Therefore, the pump cannot deliver water.",
  [clause(PRE,"premise","water tank is empty","conclusion","pump cannot deliver water")],False),
 ("nonadjacent","Production report","The warehouse has no spare batteries. The loading dock is painted blue. Therefore, the battery replacement cannot proceed.",
  [clause(PRE,"premise","warehouse has no spare batteries","conclusion","battery replacement cannot proceed")],False),
 ("chain","Railway operations","The signal is red. Therefore, the train must stop. Consequently, the platform arrival is delayed.",
  [has(CHAIN,{})],False),
 ("qualified_tension","Software performance","The update usually improves response time. However, the update sometimes increases response time.",
  [has(TENSION,{"source_text":"usually improves response time","target_text":"sometimes increases response time","contradiction_adjudicated":False})],False),
 ("neutral","Museum collection","The museum displays paintings. The museum owns a sculpture collection.",
  [empty(k) for k in RELATIONS],False),
 ("marker_mention","Grammar glossary","The term therefore appears in the glossary. The word because appears in the index.",
  [empty(k) for k in (PRE,COND,INTRA,CROSS,CHAIN)],False),
 ("negated_reason","Workshop inspection","The motor did not stop because the bearing failed.",
  # Ambiguous scope: do not certify a positive motor-stop conclusion.
  [{"inventory":PRE,"operator":"absent","fields":{"conclusion.text":"motor stopped"}}],False),
 ("commands","Assembly manual","Fasten the mounting bracket. Connect the signal cable. Rotate the adjustment knob.",
  [empty(k) for k in RELATIONS],True),
]

def field(row,path,units):
    if path in ("source_claim_text","target_claim_text"):
        side=path.split("_")[0]
        return units.get(row.get(side+"_logical_claim_unit_id"),{}).get("text")
    value=row
    for part in path.split("."):
        if not isinstance(value,dict):return None
        value=value.get(part)
    return value

def same(actual,expected):
    if isinstance(expected,str):return isinstance(actual,str) and expected.casefold() in actual.casefold()
    return type(actual) is type(expected) and actual==expected

def assess(output,expectations):
    units={x["logical_claim_unit_id"]:x for x in output["logical_claim_units"]}
    checks=[]
    for rule in expectations:
        rows=output.get(rule["inventory"])
        matches=[]
        valid=isinstance(rows,list)
        if valid:
            matches=[i for i,row in enumerate(rows) if all(same(field(row,k,units),v) for k,v in rule.get("fields",{}).items())]
        passed=valid and (not rows if rule["operator"]=="empty" else (not matches if rule["operator"]=="absent" else bool(matches)))
        checks.append({"expected":rule,"observed_count":len(rows) if valid else None,"matching_indices":matches,"passed":passed})
    return checks

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={HOME/R1:R1_HASH,HOME/S04_REPORT:S04_HASH,HOME/S01_SOURCE:S01_HASH,ROOT/S06:S06_HASH,
        ROOT/S01_HELPER:"2b0f256811b75a6ba765c89a98c82ecaee7a818457d4603f91503ecf059fc32d",
        ROOT/S04_HELPER:"ab44a0d7c6c91c2587b16cdf521077a0231656989ef08e7fc868c329426ecb15",
        ROOT/S05_HELPER:"febf00440d44bb0a2aa32de25c1649ece77e079ef28eabda93c918d48d957231"}
    auth=json.loads(pin(HOME/S04_REPORT,S04_HASH))
    need(auth["status"]=="S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_PASSED" and auth["installed"] is True and auth["protected_inputs_preserved"] is True and not auth["errors"],"S04 authority")
    fixed.update({ROOT/k:v for k,v in auth["installed_fingerprints"].items()})
    with zipfile.ZipFile(HOME/R1) as z:
        pin(HOME/R1,R1_HASH);need(z.testzip() is None,"R1 archive integrity")
        r=json.loads(z.read("candidate_report.json"));data=z.read("candidate.py")
        need(r["status"]=="S05_R1_EVIDENCE_INTEGRITY_CANDIDATE_PASSED" and r["candidate_sha256"]==sha(data)==CANDIDATE and r["original_sha256"]==fixed[ROOT/(B+"logical_intelligence_v1.py")] and r["protected_inputs_preserved"] is True and len(r["runs"])==40 and sum(x["spans_preserved"] for x in r["runs"])==366 and len(r["controls"])==28 and all(x["rejected"] for x in r["controls"]),"R1 authority")
        for row in r["runs"]:need(sha(z.read("outputs/"+row["case"]+"/"+row["mode"]+".json"))==row["output_sha256"],"R1 output authority")
    pin(HOME/S01_SOURCE,S01_HASH)
    with zipfile.ZipFile(HOME/S01_SOURCE) as z:inv=json.loads(z.read("inventory.json"))
    vocab=ROOT/"backend/server/data/semantic_vocab"
    vocab_expected={k.split("/",1)[1]:v["sha256"] for k,v in inv["inventory"].items() if k.startswith("vocabulary/")}
    def verify():
        need({p.name for p in vocab.glob("*.json")}==set(vocab_expected),"Vocabulary inventory drift")
        for p,h in fixed.items():pin(p,h)
        for n,h in vocab_expected.items():pin(vocab/n,h)
        for n,spec in inv["models"].items():
            d=metadata.distribution(n);need(d.version==spec["version"],"Model version drift "+n)
            for rel,h in spec["files"].items():pin(Path(d.locate_file(rel)),h)
    verify()
    s01=runpy.run_path(str(ROOT/S01_HELPER));fixed[ROOT/s01["F76"]]=s01["F76_HASH"]
    pin(ROOT/s01["F76"],s01["F76_HASH"]);f76=runpy.run_path(str(ROOT/s01["F76"]))
    fixed[ROOT/f76["F75"]]=f76["F75_HASH"];pin(ROOT/f76["F75"],f76["F75_HASH"])
    q=runpy.run_path(str(ROOT/f76["F75"]))
    fixed[ROOT/q["D3"]]="3bdaf4b17fcf9ac265866e255a39bbf9142e8121381738d9b5899f55e763d236"
    fixed[ROOT/q["D4"]]="1afa8bf7dcdc2d1cf13dbca8a88174556b4cf1cd30c6a3c0283347342cfba2e8"
    d3,_=q["helpers"]();f76["readonly_guard"]();get=q["imports"](d3)
    struct,prod,entity,phrase=map(get,(q["S"],q["P"],q["E"],B+"phrase_neighborhood_intelligence_v1.py"))
    for m in (struct,prod,entity,phrase):
        p=Path(m.__file__).resolve();pin(p,fixed[p])
    topic=runpy.run_path(str(ROOT/(B+"topic_intent_intelligence_v1.py")))
    sections=runpy.run_path(str(ROOT/(B+"section_evidence_intelligence_v1.py")))
    h4=runpy.run_path(str(ROOT/S04_HELPER));h5=runpy.run_path(str(ROOT/S05_HELPER))
    downstream=runpy.run_path(str(ROOT/S06))
    ns={"__name__":"s05_r1_isolated_candidate","__file__":str(ROOT/(B+"logical_intelligence_v1.py"))}
    exec(compile(data,ns["__file__"],"exec"),ns)
    say("PASS | Exact R1, installed Reader/S01-S04/S06, vocabulary and model authority")
    outpath=HOME/("S05_R2_SEMANTIC_CAPABILITY_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    results=[];errors=[];hashes={}
    with zipfile.ZipFile(outpath,"x",compression=zipfile.ZIP_DEFLATED) as archive:
        for name,title,body,expected,zero in FIXTURES:
            evidence={"case":name,"title":title,"body":body,"expected":expected,"expected_zero_claims":zero}
            row={"case":name};stage="reader"
            try:
                reader=s01["synthetic"](struct,prod,"s05_r2_"+name,title,body);evidence["reader"]=reader
                stage="S01";e=entity.run_entity_concept_intelligence_v1(reader);evidence["entity"]=e
                stage="S02";g=phrase.run_phrase_neighborhood_intelligence_v1(e);evidence["graph"]=g
                stage="S03";t=topic["run_topic_intent_intelligence_v1"](g,reader);evidence["topic"]=t
                stage="S04";source=h4["chain"](sections,t,g,e,reader);evidence["section_evidence"]=source
                before=sha(enc(source));claims=h5["source_claims"](source)
                row["source_claims"]=[c["text"] for c in claims]
                stage="S05";result,trace,error=h5["chain"](ns,source);evidence["stage_trace"]=trace
                need(sha(enc(source))==before,"S04 evidence mutated")
                if error:
                    row.update(status="S05_EXECUTION_FINDING",error=error)
                else:
                    evidence["output"]=result
                    inspection=h5["inspect"](source,result,downstream)
                    evidence["inspection"]=inspection
                    need(inspection["native_certified"] and inspection["exact_claim_inventory"] and not inspection["claim_identity_or_text_mismatch_ids"] and not inspection["claim_absolute_span_missing_or_changed_ids"] and inspection["article_identity_preserved"],"R1 evidence invariant failed")
                    need(all(body[c["article_start_char"]:c["article_end_char"]]==c["text"] for c in result["logical_claim_units"]),"Claim body offsets changed")
                    checks=assess(result,expected)
                    count_ok=(not claims) if zero else bool(claims)
                    row.update(checks=checks,claim_count=len(claims),s06_accepted=inspection["s06_intake_accepted"],s06_error=inspection["s06_intake_error"],summary=result["final_logical_summary"])
                    row["status"]="UPSTREAM_CLAIM_REVIEW" if not count_ok else ("SEMANTIC_MATCH" if all(x["passed"] for x in checks) else "SEMANTIC_REVIEW")
            except Exception as exc:
                row.update(status="EXECUTION_REVIEW",stage=stage,error=repr(exc))
                errors.append({"case":name,"stage":stage,"error":repr(exc)})
                evidence["traceback"]=traceback.format_exc()
            evidence["result"]=row;results.append(row)
            payload=enc(evidence);member="fixtures/"+name+".json";hashes[member]=sha(payload);archive.writestr(member,payload)
            say(f'{row["status"]} | {name} | claims={len(row.get("source_claims",[]))} | checks={sum(x["passed"] for x in row.get("checks",[]))}/{len(expected)} | S06={row.get("s06_accepted","N/A")}')
        verify()
        report={"status":"S05_R2_SEMANTIC_CAPABILITY_BASELINE_RECORDED","r1_sha256":R1_HASH,"candidate_sha256":CANDIDATE,"fixtures":results,"errors":errors,"fixture_evidence_hashes":hashes,"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO","semantic_certification_granted":False}
        archive.writestr("report.json",enc(report))
    with zipfile.ZipFile(outpath) as archive:
        need(archive.testzip() is None and archive.read("report.json")==enc(report),"Evidence readback")
        for name,fp in hashes.items():need(sha(archive.read(name))==fp,"Fixture readback")
    verify()
    say("STATUS: "+report["status"])
    say(f'FIXTURES: {len(results)}/{len(FIXTURES)} | SEMANTIC MATCH: {sum(x["status"]=="SEMANTIC_MATCH" for x in results)} | REVIEW: {sum(x["status"]!="SEMANTIC_MATCH" for x in results)}')
    say(f'S06 ACCEPTED: {sum(x.get("s06_accepted") is True for x in results)} | EXECUTION REVIEWS: {len(errors)}')
    say("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    say("EVIDENCE: "+str(outpath));say("EVIDENCE SHA256: "+sha(outpath.read_bytes()))
    return 0

if __name__=="__main__":sys.exit(main())

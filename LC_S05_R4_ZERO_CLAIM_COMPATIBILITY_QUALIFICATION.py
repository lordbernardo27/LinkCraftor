"""S05 R4 / S06 zero-claim compatibility qualification; no installation."""
import base64, gzip, hashlib, json, zipfile, copy, sys, runpy
from pathlib import Path
from datetime import datetime

ROOT=Path.cwd().resolve()
HOME=Path.home()
B="backend/server/semantic_intelligence/"
S06=B+"relational_intelligence_v1.py"
S06_HASH="920735205f087ba99a644f48c4d0a8a95b916846eb5ff237b71707764ead3f2d"
CANDIDATE_HASH="07fdd1470297c39836a7675ffa9a2d733843ba14e38e72483410e9609639ad82"
R3="S05_R3_SEMANTIC_CORRECTION_CANDIDATE_20261224_130633_884422.zip"
R3_HASH="ee83b53d6a2ac405446dc572f434ce9a009159c605af47b7c6d0a3610835549e"
R2="S05_R2_SEMANTIC_CAPABILITY_EVIDENCE_20261224_123843_331390.zip"
R2_HASH="f78a02e4109e3bc3bc4a5e48b09f0ed5764eee89cefa13c107b7f517f0c9041c"
S03="S03_R1_CANDIDATE_EVIDENCE_20261224_004655_196942.zip"
S03_HASH="3296a676b1f1b77f1b236003030d7a0fe9d98517dac49b2d6cdeb9dda94f4fde"
AUTH="S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_20261224_014557_581869.json"
AUTH_HASH="ce07a42bb3c9ef326fcbfb8adfee204ffefb4e7e4948fcfcb691dd50635f1a60"
S05_HASH="778f99dbf326f2e1ab14cdbfa400bc972bc80fd762b6da9cc34e5d4b8bcd8960"

def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(path,expected):
    b=path.read_bytes();need(sha(b)==expected,"Fingerprint mismatch: "+str(path));return b
def load(data):
    n={"__name__":"s06_isolated_candidate","__file__":S06}
    exec(compile(data,S06,"exec"),n);return n
STAGES=(
"validate_relational_intelligence_intake_v1","build_relational_claim_units_v1",
"interpret_relational_signals_v1","extract_subject_relation_object_candidates_v1",
"ground_relational_candidates_v1","normalize_relational_relations_v1",
"resolve_relational_directionality_v1","validate_same_sentence_relations_v1",
"validate_cross_sentence_relations_v1","assess_relational_confidence_evidence_v1",
"resolve_duplicate_redundant_relations_v1","consolidate_article_relational_intelligence_v1",
"build_final_relational_intelligence_result_v1","certify_relational_intelligence_v1")

def pipeline(ns,logical,entity):
    current=copy.deepcopy(logical); e=copy.deepcopy(entity); results=[]
    for stage in STAGES:
        output=ns[stage](current,e) if stage==STAGES[4] else ns[stage](current)
        results.append(output)
        if stage!=STAGES[0]:current=output
    return results

def qualify(original,candidate,archives):
    old,new=load(original),load(candidate)
    a,b,c=archives
    report=json.loads(a.read("candidate_report.json"))
    need(report["status"]=="S05_R3_SEMANTIC_CORRECTION_CANDIDATE_PASSED" and not report["errors"] and report["protected_inputs_preserved"],"R3 authority")
    need(sha(a.read("candidate.py"))==S05_HASH==report["candidate_sha256"],"S05 candidate fingerprint")
    need(len(report["results"])==64 and all(r["passed"] for r in report["results"]),"R3 results")
    need(len(report["controls"])==28 and all(r["rejected"] for r in report["controls"]),"R3 controls")
    for path,h in report["fixture_evidence_hashes"].items():need(sha(a.read(path))==h,"R3 member fingerprint "+path)
    output={}; rows=[]; full=[]; controls=[]; zeros=[]; positive=None
    for row in report["results"]:
        group,case=row["group"],row["case"]
        name=group+"/"+case+".json"
        obj=json.loads(a.read(name))["output"]
        need(sha(enc(obj))==row["output_sha256"],"R3 output fingerprint "+name)
        count=obj["logical_claim_unit_count"]
        need(count==row["claims"],"R3 count "+name)
        if count:
            need(enc(old[STAGES[0]](obj))==enc(new[STAGES[0]](obj)),"nonzero intake changed "+name)
        else:
            try:old[STAGES[0]](obj)
            except old["RelationalIntelligenceError"]:pass
            else:raise RuntimeError("Original blocker not reproduced")
            zeros.append(name)
        accepted=new[STAGES[0]](obj)
        need(accepted["logical_claim_unit_count"]==count,"intake count")
        rows.append({"case":name,"count":count,"accepted":True})
        print("PASS | intake |",name,"| claims=",count,flush=True)
        entity=None
        if group=="r2_replay":entity=json.loads(b.read("fixtures/"+case+".json"))["entity"]
        elif group=="fresh_native":entity=json.loads(a.read("native_inputs/"+case+".json"))["entity"]
        elif case.endswith("/native"):entity=json.loads(c.read("native/"+case.split("/")[0]+".json"))["entity"]
        if entity is None:continue
        snapshot=enc([obj,entity])
        stages=pipeline(new,obj,entity)
        need(enc([obj,entity])==snapshot,"input mutated")
        if count:
            baseline=pipeline(old,obj,entity)
            need(enc(stages)==enc(baseline),"nonzero native stage outputs changed "+name)
            if positive is None:positive=obj
        else:
            for stage in stages[1:]:
                need(stage["relational_claim_units"]==[],"invented claim")
                for key in ("relational_candidates","consolidated_relations","representative_relational_candidates"):
                    if key in stage:need(stage[key]==[],"invented relation")
            final=stages[-1]
            need(final["relational_certification_summary"]["certification_passed"] is True,"zero final not certified")
            need(final["article_identity"]["article_id"]==obj["article_id"],"identity")
            output["zero/"+name]=enc({"logical":obj,"stages":stages})
            zero_input=obj; zero_stages=stages; zero_entity=entity
        full.append({"case":name,"count":count,"exact_nonzero":bool(count),"stages":len(stages),"final_sha256":sha(enc(stages[-1]))})
        print("PASS | full native chain |",name,flush=True)
    need(len(rows)==64 and len(zeros)==2 and len(full)==30,"coverage")
    def reject(name,fn,data,mutate,extra=()):
        value=copy.deepcopy(data);mutate(value)
        try:fn(value,*extra)
        except new["RelationalIntelligenceError"] as ex:
            controls.append({"case":name,"rejected":True,"error":str(ex)})
            print("CONTROL |",name,"| REJECTED",flush=True)
        else:raise RuntimeError("Malformed evidence accepted: "+name)
    intake=new[STAGES[0]]
    for key in ("logical_claim_units","logical_claim_unit_count","logical_sections","canonical_section_order","consolidated_logical_sections","adjacent_relations","final_logical_summary"):
        reject("zero_missing_"+key,intake,zero_input,lambda x,k=key:x.pop(k))
    reject("zero_null_units",intake,zero_input,lambda x:x.update(logical_claim_units=None))
    reject("zero_boolean_count",intake,zero_input,lambda x:x.update(logical_claim_unit_count=False))
    reject("zero_false_count",intake,zero_input,lambda x:x.update(logical_claim_unit_count=1))
    reject("zero_dangling_relation",intake,zero_input,lambda x:x["adjacent_relations"].append({}))
    reject("zero_section_count",intake,zero_input,lambda x:x["logical_sections"][0].update(logical_claim_count=1))
    reject("zero_certification_failed_check",intake,zero_input,lambda x:x["logical_intelligence_certification"]["checks"][0].update(passed=False))
    reject("positive_removed_units",intake,positive,lambda x:x.pop("logical_claim_units"))
    reject("positive_false_empty",intake,positive,lambda x:x.update(logical_claim_units=[],logical_claim_unit_count=0))
    for i in range(2,len(STAGES)):
        fn=new[STAGES[i]]; prior=zero_stages[i-1]; extra=(zero_entity,) if i==4 else ()
        reject(STAGES[i]+":missing_units",fn,prior,lambda x:x.pop("relational_claim_units"),extra)
        key="relational_sections" if "relational_sections" in prior else "consolidated_relational_sections"
        reject(STAGES[i]+":missing_sections",fn,prior,lambda x,k=key:x.pop(k),extra)
    need(len(controls)==39,"control coverage")
    return rows,full,controls,output

def main():
    fixed={HOME/R3:R3_HASH,HOME/R2:R2_HASH,HOME/S03:S03_HASH,HOME/AUTH:AUTH_HASH,ROOT/S06:S06_HASH}
    auth=json.loads(pin(HOME/AUTH,AUTH_HASH))
    need(auth["status"]=="S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_PASSED" and auth["installed"] is True and auth["protected_inputs_preserved"] is True and not auth["errors"],"S04 authority")
    fixed.update({ROOT/k:v for k,v in auth["installed_fingerprints"].items()})
    def verify():
        for p,h in fixed.items():pin(p,h)
    verify()
    original=pin(ROOT/S06,S06_HASH)
    candidate=gzip.decompress(base64.b64decode(CANDIDATE_B64))
    need(sha(candidate)==CANDIDATE_HASH,"candidate fingerprint")
    print("PASS | exact R3, prior evidence, installed sources and isolated candidate",flush=True)
    with zipfile.ZipFile(HOME/R3) as a,zipfile.ZipFile(HOME/R2) as b,zipfile.ZipFile(HOME/S03) as c:
        rows,full,controls,output=qualify(original,candidate,(a,b,c))
    verify()
    report={"status":"S05_R4_ZERO_CLAIM_COMPATIBILITY_CANDIDATE_PASSED","s05_candidate_sha256":S05_HASH,"s06_original_sha256":S06_HASH,"s06_candidate_sha256":CANDIDATE_HASH,"r3_evidence_sha256":R3_HASH,"intake_replays":rows,"native_full_chains":full,"controls":controls,"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO","s06_full_semantic_certification":False}
    output.update({"s06_candidate.py":candidate,"candidate_report.json":enc(report)})
    path=HOME/("S05_R4_ZERO_CLAIM_COMPATIBILITY_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for k,v in output.items():z.writestr(k,v)
    with zipfile.ZipFile(path) as z:
        need(z.testzip() is None and set(z.namelist())==set(output),"archive inventory")
        for k,v in output.items():need(z.read(k)==v,"archive readback")
    verify()
    print("STATUS:",report["status"])
    print(f"INTAKE: {len(rows)}/64 | NATIVE FULL CHAINS: {len(full)}/30 | CONTROLS: {len(controls)}/39")
    print("ZERO-CLAIM CHAINS: 2/2 | NONZERO FULL CHAINS UNCHANGED: 28/28")
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",path);print("EVIDENCE SHA256:",sha(path.read_bytes()))
    return 0

CANDIDATE_B64=(
    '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'
)

if __name__=="__main__":sys.exit(main())

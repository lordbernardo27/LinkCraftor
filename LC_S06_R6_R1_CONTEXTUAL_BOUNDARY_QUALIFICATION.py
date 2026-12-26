"""S06 R6: fresh contextual boundary qualification against the accepted R5 candidate. No installation."""
import ast,gzip,hashlib,json,os,runpy,sys,time,traceback,zipfile
from pathlib import Path
from datetime import datetime
ROOT=Path.cwd().resolve(); HOME=Path.home().resolve()
R3="S06_R3_READER_GROUNDED_CANDIDATE_EVIDENCE_20261224_170213_598075.zip"
R3_HASH="f63e80228b1a612780eec34a0f4915cc2bf6cf0bf396fb41bf78167498812c61"
CANDIDATE_HASH="367b906fe17f1bee1c48a7f7578d1fea408029e36655322a936ed6b7cb339c8f"
H3="LC_S06_R3_READER_GROUNDED_CANDIDATE_QUALIFICATION.py"
H3_HASH="fdc00b220a888aaa9d74cf48e2995f651ee95b2a8e7f4bd90ff0194f92ca41f7"
R5="S06_R5_TARGETED_SEMANTIC_EVIDENCE_20261225_003058_343103.zip"
R5_HASH="6ccdbcf354e47c12f20ac84f692f7faa05c9a0310b585a1e3e864da977f2e148"
R5_CANDIDATE="f39af03d4e13966d8ac953d33c3665ae7b8cf1e739dc8f8e195ec7a4e303e1ee"
R4="S06_R4_FRESH_NATIVE_SEMANTIC_EVIDENCE_20261225_002024_517585.zip"
R4_HASH="76cda96961fbf10d6a8fd03c4db136f03b3fbdcdfd6faa3f0e2e4571c09b92f2"
H4SCRIPT="LC_S06_R4_FRESH_NATIVE_SEMANTIC_QUALIFICATION.py"
H4SCRIPT_HASH="5fd5f2ddd9199834566bfc4ebfd6779203c999b2bd88a62e357d32fb8c13da4e"


# Gold expectations declared before reading the candidate. These are synthetic
# statements, not assertions of external factual truth. None = lexical relation
# accepted without imposing a new ontology class.
# Expected triples are exhaustive for positive claims, after representative dedup.
P=(
 ("original_ambiguous","Agricultural trade","Cafés roast cocoa.",[("cafés","roast","cocoa",None)],(),False),
 ("ascii_ambiguous","Agricultural trade","Cafes roast cocoa.",[("cafes","roast","cocoa",None)],(),False),
 ("accent_clear","Food service","Cafés serve coffee.",[("cafés","serve","coffee",None)],(),False),
 ("context_clear","Agricultural trade","Cafés roast cocoa every morning.",[("cafés","roast","cocoa",None)],(),False),
 ("synonym_clear","Food service","Coffee shops roast cocoa.",[("coffee shops","roast","cocoa",None)],(),False),
 ("accent_subject","Engineering","Émile designs bridges.",[("émile","designs","bridges",None)],(),False),
 ("accent_object","Art conservation","Conservators clean façades.",[("conservators","clean","façades",None)],(),False),
 ("accent_fragment","Product label","Café roast cocoa blend.",[],(),False),
 ("fragment_with_det","Product label","The café roast cocoa blend.",[],(),False),
 ("clear_noun_fragment","Product label","Industrial water filters.",[],(),False),
 ("shared_and","Manufacturing","Workers cut timber and assemble cabinets.",[("workers","cut","timber",None),("workers","assemble","cabinets",None)],(),False),
 ("shared_or","Materials processing","Machines wash apples or sort pears.",[],(),False),
 ("shared_negative","Materials processing","Machines do not wash apples and sort pears.",[],("NEGATED",),False),
 ("shared_modal","Manufacturing","Workers may cut timber and assemble cabinets.",[],("MODAL",),False),
 ("independent_negative_first","Manufacturing","The pump does not produce pressure, but the compressor produces pressure.",[("compressor","produces","pressure","PRODUCES")],("NEGATED",),False),
 ("independent_negative_last","Manufacturing","The compressor produces pressure, but the pump does not produce pressure.",[("compressor","produces","pressure","PRODUCES")],("NEGATED",),False),
 ("independent_both","Technology","The scanner measures dimensions, but the camera records images.",[("scanner","measures","dimensions","MEASURES"),("camera","records","images",None)],(),False),
 ("cause_singular","Operations","A delay causes disruptions.",[("delay","causes","disruptions",None)],(),True),
 ("cause_negated","Operations","Delays do not cause disruptions.",[],("NEGATED",),False),
 ("cause_modal","Operations","Delays may cause disruptions.",[],("MODAL",),False),
 ("cause_noun","Engineering","The cause of the disruption.",[],(),False),
)
KNOWN_MISSES={"original_ambiguous","ascii_ambiguous"}

def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b

def authority(z):
    r=json.loads(z.read("report.json"));b=z.read("candidate.py")
    need(r["status"]=="S06_R3_READER_GROUNDED_CANDIDATE_PASSED" and r["candidate_sha256"]==CANDIDATE_HASH
         and sha(b)==CANDIDATE_HASH and r["semantic_matches"]==r["semantic_checks"]==60 and r["scope_checks"]==6
         and r["claim_spans"]==467 and len(r["controls"])==19 and r["protected_inputs_preserved"] is True
         and r["application_patches"]==0 and r["production_activation"]=="NO-GO","R3 authority")
    rows=r["cases"];members={"report.json","candidate.py"}
    need(len(rows)==124 and all(x["s07_accepted"] and x["legacy_output_preserved"] for x in rows),"R3 coverage")
    for row in rows:
        n="outputs/"+row["case"];need(n not in members and sha(z.read(n))==row["output_sha256"],"R3 output mismatch");members.add(n)
    need(len(z.namelist())==len(members) and set(z.namelist())==members and z.testzip() is None,"R3 archive integrity")
    return b,r

def r5_authority(z,r3):
    r=json.loads(z.read("report.json"));raw=z.read("candidate.py")
    need(r["status"]=="S06_R5_TARGETED_CORRECTION_CANDIDATE_PASSED_UPSTREAM_REVIEW_OPEN"
         and r["candidate_sha256"]==R5_CANDIDATE and sha(raw)==R5_CANDIDATE
         and r["r3_candidate_sha256"]==CANDIDATE_HASH and not r["r3_changed_outputs"]
         and r["protected_inputs_preserved"] is True and r["application_patches"]==0 and r["production_activation"]=="NO-GO","R5 authority")
    prior={x["case"]:x for x in r3["cases"]}
    rows=r["r3_regressions"]["cases"];need(len(rows)==len(prior)==124 and len(r["r3_regressions"]["controls"])==19,"R5 regression coverage")
    for x in rows:
        need(x["output_sha256"]==prior[x["case"]]["output_sha256"] and sha(z.read("outputs/"+x["case"]))==x["output_sha256"],"R5 R3 replay mismatch")
    rows=r["r4_runs"];need(len(rows)==60 and sum(x["status"]=="PASS" for x in rows)==58,"R5 R4 coverage")
    for x in rows:need(sha(z.read("r4_outputs/"+x["case"]+"/"+x["mode"]+".json"))==x["output_sha256"],"R5 R4 digest")
    need(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"R5 ZIP integrity")
    return raw,r

def inspect(h1,l,o,body,expected,qualifiers,causal):
    obs=h1["observed"](l,o,body,expected,"positive")
    validated=[c for c in o["relational_candidates"] if c.get("relation_validated") is True and c.get("is_representative_relation") is True]
    norm=h1["norm"]
    def matches(c,w):
        s,p,obj,canon=w
        return norm(c.get("subject_text"))==norm(s) and norm(c.get("matched_text"))==norm(p) and norm(c.get("object_text"))==norm(obj) and (canon is None or c.get("canonical_relation")==canon)
    checks=list(obs["checks"])
    extras=[c["relational_candidate_id"] for c in validated if not any(matches(c,w) for w in expected)]
    checks.append({"check":"no_unexpected_validated_relation","passed":not extras,"extra_ids":extras})
    candidate_extras=[c["relational_candidate_id"] for c in o["relational_candidates"] if not any(matches(c,w) for w in expected)]
    checks.append({"check":"no_unexpected_affirmative_candidate","passed":not candidate_extras,"extra_ids":candidate_extras})
    checks.append({"check":"exact_representative_count","passed":len(validated)==len(expected),"actual":len(validated),"expected":len(expected)})
    rejected=[q for u in o["relational_claim_units"] for q in u.get("relational_signal_rejections",[])]
    for q in qualifiers:
        found=[x for x in rejected if q in x.get("grammar_evidence",{}).get("qualifiers",[])]
        checks.append({"check":"qualifier_"+q,"passed":bool(found)})
    if causal:
        checks.append({"check":"causal_boundary","passed":bool(validated) and all(c.get("causal_sensitive_relation") is True and c.get("causal_interpretation_deferred") is True and c.get("causal_reasoning_performed") is False for c in validated)})
    invalid=[]
    for c in o["relational_candidates"]:
        g=c.get("grammar_evidence")
        if not isinstance(g,dict) or g.get("qualifiers"):
            invalid.append(c.get("relational_candidate_id"));continue
        for k in ("subject","predicate","object"):
            s=g[k];a,b=s["article_start_char"],s["article_end_char"]
            if type(a) is not int or type(b) is not int or not 0<=a<b<=len(body) or body[a:b]!=s["text"]:
                invalid.append(c.get("relational_candidate_id"));break
    for i,c in enumerate(rejected):
        g=c.get("grammar_evidence")
        if g is None:continue
        for k in ("subject","predicate","object"):
            s=g[k];a,b=s["article_start_char"],s["article_end_char"]
            if type(a) is not int or type(b) is not int or not 0<=a<b<=len(body) or body[a:b]!=s["text"]:
                invalid.append("rejected_signal_"+str(i));break
    integrity=not invalid and obs["claim_inventory_preserved"] and not obs["claim_spans_missing_or_changed"] and not obs["claim_identity_findings"] and obs["native_certified"]
    summary={"checks":checks,"semantic_matches":sum(c["passed"] is True for c in checks),"semantic_checks":len(checks),
             "validated":[[c["subject_text"],c["matched_text"],c["object_text"],c["canonical_relation"]] for c in validated],
             "claim_count":len(l["logical_claim_units"]),"candidate_count":len(o["relational_candidates"]),
             "integrity_passed":integrity,"invalid_argument_spans":invalid,
             "boundary_abstentions":sum(u.get("reader_dependency_status","").startswith("ABSTAIN") for u in o["relational_claim_units"])}
    return summary

# Scan only live Python application source under backend, not test artifacts,
# data stores or backup trees. Exact S06 symbols plus literal stage markers.
SYMBOLS={"validate_relational_intelligence_intake_v1","build_relational_claim_units_v1","interpret_relational_signals_v1",
         "extract_subject_relation_object_candidates_v1","ground_relational_candidates_v1","normalize_relational_relations_v1",
         "resolve_relational_directionality_v1","validate_same_sentence_relations_v1","validate_cross_sentence_relations_v1",
         "assess_relational_confidence_evidence_v1","resolve_duplicate_redundant_relations_v1","consolidate_article_relational_intelligence_v1",
         "build_final_relational_intelligence_result_v1","certify_relational_intelligence_v1","run_reader_grounded_relational_intelligence_v1"}
MARKERS={"relational_intelligence_v1","relational_intelligence","certified_relational_intelligence_result_v1","RELATIONAL_INTELLIGENCE_CERTIFIED"}
def scan_callers(backend,root):
    scanned={}; direct={}; markers={}; errors=[]; captured={}
    for current,dirs,files in os.walk(backend,followlinks=False):
        dirs[:]=sorted(d for d in dirs if d not in {"data","__pycache__",".git",".venv","node_modules","backups","runtime_backups"} and not (Path(current)/d).is_symlink())
        for name in sorted(files):
            p=Path(current)/name
            if p.suffix!=".py" or p.is_symlink():continue
            rel=p.relative_to(root).as_posix();raw=p.read_bytes();scanned[rel]=sha(raw)
            try:tree=ast.parse(raw,filename=rel)
            except (SyntaxError,ValueError) as exc:errors.append({"path":rel,"error":str(exc)});continue
            exact=[];general=[]
            for n in ast.walk(tree):
                names=[]
                if isinstance(n,ast.Name):names=[n.id]
                elif isinstance(n,ast.Attribute):names=[n.attr]
                elif isinstance(n,ast.alias):names=[n.name.split(".")[-1]]
                elif isinstance(n,ast.ImportFrom) and n.module:names=[n.module.split(".")[-1]]
                elif isinstance(n,ast.Constant) and isinstance(n.value,str):names=[n.value]
                for v in names:
                    if v in SYMBOLS or v=="relational_intelligence_v1":exact.append({"name":v,"line":getattr(n,"lineno",None)})
                    elif v in MARKERS:general.append({"name":v,"line":getattr(n,"lineno",None)})
            if exact:direct[rel]=exact;captured[rel]=raw
            if general:markers[rel]=general;captured[rel]=raw
    return {"scope":"backend Python source, excludes data and backup/cache directories","source_fingerprints":scanned,"direct_symbol_references":direct,
            "stage_marker_references":markers,"parse_errors":errors},captured

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={ROOT/H3:H3_HASH,HOME/R3:R3_HASH,HOME/R5:R5_HASH,HOME/R4:R4_HASH,ROOT/H4SCRIPT:H4SCRIPT_HASH}
    def verify_fixed():
        for p,h in fixed.items():pin(p,h)
    verify_fixed();h3=runpy.run_path(str(ROOT/H3));fixed[ROOT/h3["HELPER"]]=h3["HELPER_HASH"];verify_fixed()
    h2=runpy.run_path(str(ROOT/h3["HELPER"]))
    fixed.update({ROOT/h2["R1"]:h2["R1_HASH"],ROOT/h2["R7"]:h2["R7_HASH"]});verify_fixed()
    h1=runpy.run_path(str(ROOT/h2["R1"]));h7=runpy.run_path(str(ROOT/h2["R7"]))
    sources,verify,h6,h4=h7["prepare"](True)
    fixed.update({ROOT/h1["S07"]:h1["S07_HASH"],HOME/h1["R7"]:h1["R7_HASH"],HOME/h1["C3"]:h1["C3_HASH"]})
    verify_fixed()
    auth=json.loads(pin(HOME/h1["R7"],h1["R7_HASH"]))
    need(auth["status"]=="S05_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and sources==auth["installed_fingerprints"] and auth["protected_inputs_preserved"] is True,"R7 authority")
    with zipfile.ZipFile(HOME/R3) as z:_,r3=authority(z)
    with zipfile.ZipFile(HOME/R5) as z:proposed,r5=r5_authority(z,r3)
    old_scan=None
    with zipfile.ZipFile(HOME/R4) as z:old_scan=json.loads(z.read("caller_scan.json"))
    s07=runpy.run_path(str(ROOT/h1["S07"]));rel=h4["load"](proposed)
    # Match the previously qualified native Reader -> S01-S05 fixture route.
    s01=runpy.run_path(str(ROOT/"LC_S01_R2_PERMANENT_INTEGRATION_CERTIFICATION.py"))
    fixed[ROOT/s01["F76"]]=s01["F76_HASH"];pin(ROOT/s01["F76"],s01["F76_HASH"])
    f76=runpy.run_path(str(ROOT/s01["F76"]))
    fixed[ROOT/f76["F75"]]=f76["F75_HASH"];pin(ROOT/f76["F75"],f76["F75_HASH"])
    q=runpy.run_path(str(ROOT/f76["F75"]))
    fixed[ROOT/q["D3"]]="3bdaf4b17fcf9ac265866e255a39bbf9142e8121381738d9b5899f55e763d236"
    fixed[ROOT/q["D4"]]="1afa8bf7dcdc2d1cf13dbca8a88174556b4cf1cd30c6a3c0283347342cfba2e8"
    verify_fixed();d3,_=q["helpers"]();f76["readonly_guard"]();get=q["imports"](d3)
    B=h1["B"]
    struct,prod,entity,phrase=map(get,(q["S"],q["P"],q["E"],B+"phrase_neighborhood_intelligence_v1.py"))
    for mod in (struct,prod,entity,phrase):
        p=Path(mod.__file__).resolve();pin(p,sources[p.relative_to(ROOT).as_posix()])
    topic=runpy.run_path(str(ROOT/(B+"topic_intent_intelligence_v1.py")))
    sections=runpy.run_path(str(ROOT/(B+"section_evidence_intelligence_v1.py")))
    logic=runpy.run_path(str(ROOT/h7["S05"]))
    section_helper=runpy.run_path(str(ROOT/"LC_S04_CAPABILITY_BASELINE_QUALIFICATION.py"))
    logical_helper=runpy.run_path(str(ROOT/h7["H5"]))
    original_vocab=entity.SEMANTIC_VOCAB_ROOT
    absent=HOME/("S06_R6_NONEXISTENT_VOCAB_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    need(not absent.exists(),"Absent vocabulary path exists")
    scan,captured=scan_callers(ROOT/"backend",ROOT)
    need(bool(scan["source_fingerprints"]),"Backend source scan empty")
    parse_review=[]
    for finding in scan["parse_errors"]:
        path=finding["path"];raw=pin(ROOT/path,scan["source_fingerprints"][path])
        stem=Path(path).stem
        references=[]
        for source_rel,digest in scan["source_fingerprints"].items():
            if source_rel==path:continue
            code=pin(ROOT/source_rel,digest)
            if stem.encode() in code:references.append(source_rel)
        parse_review.append(dict(finding,sha256=sha(raw),literal_python_references=references,known_prior_backup=(path in {x["path"] for x in old_scan["parse_errors"]} and sha(raw)==old_scan["source_fingerprints"].get(path)),inactive_proven=False))
        captured[path]=raw
    need(isinstance(rel,dict) and callable(rel.get("run_reader_grounded_relational_intelligence_v1")),"S06 candidate entrypoint unavailable before execution")
    print("PASS | R3/R5 authority, installed Reader/S01-S05/S07, vocabulary and models")
    print("CALLER SCAN | exact references:",len(scan["direct_symbol_references"]),"| stage markers:",len(scan["stage_marker_references"]),"| parse reviews:",len(scan["parse_errors"]),flush=True)
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    output=HOME/("S06_R6_CONTEXTUAL_BOUNDARY_EVIDENCE_"+stamp+".zip")
    rows=[];hashes={}
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED) as z:
        def save(n,b):
            need(n not in hashes,"Duplicate archive member");hashes[n]=sha(b);z.writestr(n,b)
        save("caller_scan.json",enc(scan))
        for path,raw in captured.items():save("caller_sources/"+path,raw)
        for name,title,body,wants,qualifiers,causal in P:
            reader=None;reader_error=None
            try:reader=s01["synthetic"](struct,prod,"s06_r6_"+name,title,body)
            except Exception as exc:reader_error={"error":repr(exc),"traceback":traceback.format_exc()}
            for mode in ("original_vocabulary","no_vocabulary"):
                row={"case":name,"mode":mode}
                record={"title":title,"body":body,"expected":wants,"expected_qualifiers":qualifiers,"expected_causal_boundary":causal,"reader":reader}
                stage="Reader"
                try:
                    if reader_error:record["reader_error"]=reader_error;raise RuntimeError(reader_error["error"])
                    before_reader=enc(reader)
                    entity.SEMANTIC_VOCAB_ROOT=original_vocab if mode=="original_vocabulary" else absent
                    stage="S01";e=entity.run_entity_concept_intelligence_v1(reader);record["entity"]=e
                    stage="S02";g=phrase.run_phrase_neighborhood_intelligence_v1(e);record["graph"]=g
                    stage="S03";t=topic["run_topic_intent_intelligence_v1"](g,reader);record["topic"]=t
                    stage="S04";sc=section_helper["chain"](sections,t,g,e,reader);record["section_evidence"]=sc
                    stage="S05";l,trace,error=logical_helper["chain"](logic,sc);record["logical_trace"]=trace
                    need(not error,"S05 native error "+str(error));record["logical"]=l
                    stage="S06";need(enc(reader)==before_reader,"Upstream Reader mutated")
                    before=enc([l,e,reader])
                    start=time.perf_counter()
                    final=rel["run_reader_grounded_relational_intelligence_v1"](l,e,reader,body)
                    elapsed=time.perf_counter()-start;record["output"]=final
                    payload=enc(final)
                    need(enc([l,e,reader])==before,"S06 changed upstream evidence")
                    row.update(inspect(h1,l,final,body,wants,qualifiers,causal))
                    # A timing/size observation, not a full capacity certification.
                    row["resource"]={"build_seconds":elapsed,"json_bytes":len(payload),"gzip_bytes":len(gzip.compress(payload,compresslevel=6,mtime=0))}
                    stage="S07 intake";handoff=h1["intake"](s07,final);record["s07_intake"]=handoff;row["s07_accepted"]=handoff["accepted"]
                    row["status"]="SEMANTIC_MATCH" if row["semantic_matches"]==row["semantic_checks"] and row["integrity_passed"] and row["s07_accepted"] else "SEMANTIC_REVIEW"
                    if (name in KNOWN_MISSES and row["status"]=="SEMANTIC_REVIEW"
                        and row["integrity_passed"] and row["s07_accepted"]
                        and not l["logical_claim_units"] and not final["relational_candidates"]):
                        row["status"]="UPSTREAM_PARSE_MISS_SAFE_ABSTENTION"
                    if name in KNOWN_MISSES:
                        row["upstream_zero_claims"]=not l["logical_claim_units"]
                    row["reader_body_tokens"]=[{"text":t["text"],"pos":t["pos"],"dependency":t["dependency"]} for u in reader["article_linguistic_evidence"]["linguistic_units"] if u["region"]=="BODY" for t in u["tokens"]]

                except Exception as exc:
                    row.update(status="EXECUTION_REVIEW",stage=stage,error=repr(exc));record["traceback"]=traceback.format_exc()
                finally:entity.SEMANTIC_VOCAB_ROOT=original_vocab
                rows.append(row);record["observation"]=row
                save(f"fixtures/{name}/{mode}.json",enc(record))
                print(f"{row['status']} | {name} | {mode} | checks={row.get('semantic_matches','N/A')}/{row.get('semantic_checks','N/A')} | S07={row.get('s07_accepted','N/A')} | {row.get('error','')}",flush=True)
        # Compare semantic triples independent of vocabulary and preserve differential evidence.
        parity=[]
        for name,*_ in P:
            pair=[v for v in rows if v["case"]==name]
            comparable=all("validated" in v for v in pair)
            equivalent=comparable and sorted(pair[0]["validated"])==sorted(pair[1]["validated"])
            parity.append({"case":name,"comparable":comparable,"equivalent":equivalent})
        for path,digest in scan["source_fingerprints"].items():pin(ROOT/path,digest)
        verify();verify_fixed()
        allmatch=all(v["status"]=="SEMANTIC_MATCH" for v in rows) and all(v["equivalent"] for v in parity)
        no_new_review=all(v["status"] in ("SEMANTIC_MATCH","UPSTREAM_PARSE_MISS_SAFE_ABSTENTION") for v in rows) and all(v["equivalent"] for v in parity)
        unresolved=sum(v["status"]=="UPSTREAM_PARSE_MISS_SAFE_ABSTENTION" for v in rows)
        summary={"status":"S06_R6_CONTEXTUAL_BOUNDARY_PASSED" if allmatch else ("S06_R6_CONTEXTUAL_BOUNDARY_RECORDED_UPSTREAM_MISS_OPEN" if no_new_review else "S06_R6_TARGETED_REVIEW_REQUIRED"),
                 "r3_evidence_sha256":R3_HASH,"r5_evidence_sha256":R5_HASH,"candidate_sha256":R5_CANDIDATE,"upstream_parse_miss_count":unresolved,"caller_parse_review":parse_review,"results":rows,"parity":parity,
                 "caller_scan_complete":not scan["parse_errors"],"direct_symbol_reference_paths":list(scan["direct_symbol_references"]),
                 "stage_marker_reference_paths":list(scan["stage_marker_references"]),
                 "fixture_evidence_hashes":hashes,"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO"}
        z.writestr("report.json",enc(summary))
    with zipfile.ZipFile(output) as z:
        need(z.testzip() is None and len(z.namelist())==len(hashes)+1 and set(z.namelist())==set(hashes)|{"report.json"} and z.read("report.json")==enc(summary),"ZIP inventory")
        for n,h in hashes.items():need(sha(z.read(n))==h,"ZIP readback")
    verify();verify_fixed()
    print("STATUS:",summary["status"])
    print("FRESH CASES:",len(P),"| RUNS:",len(rows),"| SEMANTIC MATCH:",sum(v["status"]=="SEMANTIC_MATCH" for v in rows),"| SEMANTIC REVIEW:",sum(v["status"]=="SEMANTIC_REVIEW" for v in rows),"| EXECUTION REVIEW:",sum(v["status"]=="EXECUTION_REVIEW" for v in rows))
    print("UPSTREAM PARSE MISSES (NOT SEMANTIC PASSES):",unresolved)
    print("S07 HANDOFF:",sum(v.get("s07_accepted") is True for v in rows),"/",len(rows),"| NICHE/VOCABULARY PARITY:",sum(v["equivalent"] for v in parity),"/",len(P))
    print("CALLER REFERENCES:",len(scan["direct_symbol_references"]),"| STAGE MARKERS:",len(scan["stage_marker_references"]))
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",output);print("EVIDENCE SHA256:",sha(output.read_bytes()))
    return 0 if no_new_review else 2
if __name__=="__main__":sys.exit(main())

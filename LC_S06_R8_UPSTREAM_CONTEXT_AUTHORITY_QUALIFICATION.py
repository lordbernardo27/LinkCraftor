"""R8: determine whether genuine article context resolves upstream parsing misses.
Read-only diagnostic; never substitute paraphrases or synthetic parses into evidence.
"""
import hashlib,json,runpy,sys,zipfile,traceback
from pathlib import Path
from datetime import datetime
ROOT=Path.cwd().resolve(); HOME=Path.home()
R7="S06_R7_COORDINATION_SCOPE_CANDIDATE_EVIDENCE_20261225_152837_736053.zip"
R7_HASH="0acf04a31f1f953f58a197dc723166ec6771d92443058a1c47d3fbbe01637e13"
CANDIDATE="5fecd167cf68eb717c80c004d13f83ac1b60c48e1519ed01d3a3ea0b5ac4f209"
H7="LC_S06_R7_COORDINATION_SCOPE_QUALIFICATION.py"
H7_HASH="e3132d50a146b732bb73e90985a2b41d0c4b58a9a203623b8e230cc7bf6bd8ab"
# Each target is unchanged source text. Context is present in the synthetic
# BODY itself, never appended during parsing to manufacture a relation.
# Gold: target predicate token, subject, object, or None for noun fragments.
CASES=(
 ("accent_isolated","Agricultural trade","Cafés roast cocoa.","Cafés roast cocoa.",("Cafés","roast","cocoa")),
 ("ascii_isolated","Agricultural trade","Cafes roast cocoa.","Cafes roast cocoa.",("Cafes","roast","cocoa")),
 ("accent_same_block","Agricultural trade","Local cafés prepare beans on site. Cafés roast cocoa. The beans cool overnight.","Cafés roast cocoa.",("Cafés","roast","cocoa")),
 ("ascii_same_block","Agricultural trade","Local cafes prepare beans on site. Cafes roast cocoa. The beans cool overnight.","Cafes roast cocoa.",("Cafes","roast","cocoa")),
 ("accent_cross_block","Agricultural trade","Local cafés prepare beans on site.\nCafés roast cocoa.\nThe beans cool overnight.","Cafés roast cocoa.",("Cafés","roast","cocoa")),
 ("ascii_cross_block","Agricultural trade","Local cafes prepare beans on site.\nCafes roast cocoa.\nThe beans cool overnight.","Cafes roast cocoa.",("Cafes","roast","cocoa")),
 ("explicit_adverb","Agricultural trade","Cafés roast cocoa every morning.","Cafés roast cocoa every morning.",("Cafés","roast","cocoa")),
 ("clear_subject","Agricultural trade","Factories roast cocoa.","Factories roast cocoa.",("Factories","roast","cocoa")),
 ("clear_accent","Food service","Cafés serve coffee.","Cafés serve coffee.",("Cafés","serve","coffee")),
 ("noun_label","Product label","Café roast cocoa blend.","Café roast cocoa blend.",None),
 ("noun_label_context","Product label","The catalogue lists product labels. Café roast cocoa blend. This label names a product.","Café roast cocoa blend.",None),
 ("noun_label_cross_block","Product label","The catalogue lists product labels.\nCafé roast cocoa blend.\nThis label names a product.","Café roast cocoa blend.",None),
 ("noun_filter","Equipment catalogue","Industrial water filters.","Industrial water filters.",None),
 ("noun_filter_context","Equipment catalogue","The inventory lists equipment categories.\nIndustrial water filters.\nThis is a catalogue entry.","Industrial water filters.",None),
 ("verb_filter","Water treatment","Technicians filter water.","Technicians filter water.",("Technicians","filter","water")),
 ("verb_calibrate","Engineering","Technicians calibrate sensors.","Technicians calibrate sensors.",("Technicians","calibrate","sensors")),
)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch "+str(p));return b
def load(p,h):
    pin(p,h);return runpy.run_path(str(p))
def authority(z):
    r=json.loads(z.read("report.json"));raw=z.read("candidate.py")
    need(r["status"]=="S06_R7_COORDINATION_SCOPE_CANDIDATE_PASSED_UPSTREAM_REVIEW_OPEN"
         and sha(raw)==r["candidate_sha256"]==CANDIDATE and r["r3_exact"]==124 and r["r4_r5_exact"]==60
         and r["r6_corrected"]==4 and r["r6_semantic_matches"]==38 and r["r6_upstream_parse_misses"]==4
         and r["protected_inputs_preserved"] is True and r["application_patches"]==0 and r["production_activation"]=="NO-GO","R7 authority")
    inventory={"report.json","candidate.py"}
    for row in r["r3_regressions"]["cases"]:
        n="outputs/"+row["case"];need(n not in inventory and sha(z.read(n))==row["output_sha256"],"R3 digest");inventory.add(n)
    for prefix,rows in (("r4_outputs",r["r4_runs"]),("r6_outputs",r["r6_runs"])):
        for row in rows:
            n=prefix+"/"+row["case"]+"/"+row["mode"]+".json"
            need(n not in inventory and sha(z.read(n))==row["output_sha256"],"Replay digest");inventory.add(n)
    need(z.testzip() is None and len(z.namelist())==len(inventory)==228 and set(z.namelist())==inventory,"R7 inventory")
    return raw,r

def tokens(doc):
    rows=[{"text":t.text,"lemma":t.lemma_,"pos":t.pos_,"tag":t.tag_,"dependency":t.dep_,"head_index":t.head.i,"token_index":t.i,"start_char":t.idx,"end_char":t.idx+len(t.text)} for t in doc]
    need(all(doc.text[t["start_char"]:t["end_char"]]==t["text"] for t in rows),"Token offset")
    return rows

def observe(rows,a,b,gold):
    inside=[t for t in rows if a<=t["start_char"] and t["end_char"]<=b]
    ids={t["token_index"] for t in inside}
    need(bool(inside),"No target tokens")
    verbs=[t for t in inside if t["pos"] in {"VERB","AUX"} and t["dependency"]=="ROOT"]
    found=[]
    for p in verbs:
        subjects=[t for t in inside if t["head_index"]==p["token_index"] and t["dependency"]=="nsubj"]
        objects=[t for t in inside if t["head_index"]==p["token_index"] and t["dependency"] in {"dobj","obj"}]
        for s in subjects:
            for o in objects:found.append([s["text"],p["text"],o["text"]])
    external=[t["token_index"] for t in inside if t["head_index"] not in ids]
    return {"target_tokens":inside,"root_verbs":[t["text"] for t in verbs],"local_triples":found,
            "cross_target_heads":external,"gold_match":(list(gold) in found if gold else not found)}

def native_observation(result,body,a,b,gold):
    found=[];invalid=[]
    for c in result["relational_candidates"]:
        if not(c.get("relation_validated") is True and c.get("is_representative_relation") is True):continue
        g=c.get("grammar_evidence")
        if not isinstance(g,dict) or g.get("qualifiers"):invalid.append(c.get("relational_candidate_id"));continue
        spans=[g[k] for k in ("subject","predicate","object")]
        valid=all(type(s["article_start_char"]) is int and type(s["article_end_char"]) is int and
                  0<=s["article_start_char"]<s["article_end_char"]<=len(body) and
                  body[s["article_start_char"]:s["article_end_char"]]==s["text"] for s in spans)
        if not valid:invalid.append(c.get("relational_candidate_id"));continue
        if a<=spans[1]["article_start_char"] and spans[1]["article_end_char"]<=b:
            if not all(a<=s["article_start_char"] and s["article_end_char"]<=b for s in spans):invalid.append(c.get("relational_candidate_id"))
            found.append([s["text"] for s in spans])
    match=(list(gold) in found if gold else not found)
    return {"target_relations":found,"gold_match":match,"invalid_spans":invalid}

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={ROOT/H7:H7_HASH,HOME/R7:R7_HASH}
    def verify_fixed():
        for p,h in fixed.items():pin(p,h)
    def helper(name,h):
        fixed[ROOT/name]=h;return load(ROOT/name,h)
    q7=helper(H7,H7_HASH)
    q6=helper(q7["H6"],q7["H6_HASH"])
    q3=helper(q6["H3"],q6["H3_HASH"])
    q2=helper(q3["HELPER"],q3["HELPER_HASH"])
    q1=helper(q2["R1"],q2["R1_HASH"])
    s05cert=helper(q2["R7"],q2["R7_HASH"])
    sources,verify,_,h4=s05cert["prepare"](True)
    fixed.update({ROOT/q1["S07"]:q1["S07_HASH"],HOME/q1["R7"]:q1["R7_HASH"],HOME/q7["R6"]:q7["R6_HASH"]})
    with zipfile.ZipFile(HOME/R7) as z:raw,r7=authority(z)
    with zipfile.ZipFile(HOME/q7["R6"]) as z:
        r6=q7["authority6"](z,q6);scan=json.loads(z.read("caller_scan.json"))
    fixed.update({ROOT/n:h for n,h in scan["source_fingerprints"].items()})
    verify_fixed()
    cert=json.loads(pin(HOME/q1["R7"],q1["R7_HASH"]))
    need(cert["status"]=="S05_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and sources==cert["installed_fingerprints"],"S05 authority")
    s07=runpy.run_path(str(ROOT/q1["S07"]));rel=h4["load"](raw)
    s01=helper("LC_S01_R2_PERMANENT_INTEGRATION_CERTIFICATION.py","2b0f256811b75a6ba765c89a98c82ecaee7a818457d4603f91503ecf059fc32d")
    f76=helper(s01["F76"],s01["F76_HASH"]);f75=helper(f76["F75"],f76["F75_HASH"])
    fixed.update({ROOT/f75["D3"]:"3bdaf4b17fcf9ac265866e255a39bbf9142e8121381738d9b5899f55e763d236",ROOT/f75["D4"]:"1afa8bf7dcdc2d1cf13dbca8a88174556b4cf1cd30c6a3c0283347342cfba2e8"})
    verify_fixed();d3,_=f75["helpers"]();f76["readonly_guard"]();get=f75["imports"](d3)
    B=q1["B"]
    struct,prod,entity,phrase=map(get,(f75["S"],f75["P"],f75["E"],B+"phrase_neighborhood_intelligence_v1.py"))
    for mod in (struct,prod,entity,phrase):
        p=Path(mod.__file__).resolve();pin(p,sources[p.relative_to(ROOT).as_posix()])
    topic=runpy.run_path(str(ROOT/(B+"topic_intent_intelligence_v1.py")))
    sections=runpy.run_path(str(ROOT/(B+"section_evidence_intelligence_v1.py")))
    logic=runpy.run_path(str(ROOT/s05cert["S05"]))
    section_helper=helper("LC_S04_CAPABILITY_BASELINE_QUALIFICATION.py","ab44a0d7c6c91c2587b16cdf521077a0231656989ef08e7fc868c329426ecb15")
    logical_helper=helper(s05cert["H5"],s05cert["HELPERS"][s05cert["H5"]])
    original_vocab=entity.SEMANTIC_VOCAB_ROOT
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    absent=HOME/("S06_R8_NONEXISTENT_VOCAB_"+stamp);need(not absent.exists(),"Absent vocabulary exists")
    print("PASS | R7 exact evidence, pinned Reader/S01-S05/S07, vocabulary and model files",flush=True)
    import spacy
    spacy.require_cpu()
    # The native producer already uses this exact cached transformer.
    native=prod.native._load_linguistic_model()
    small=spacy.load("en_core_web_sm")
    need(all(nlp.lang=="en" and nlp.meta.get("version")=="3.8.0" for nlp in (native,small)),"Model identity")
    output=HOME/("S06_R8_UPSTREAM_CONTEXT_AUTHORITY_EVIDENCE_"+stamp+".zip")
    rows=[];hashes={}
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED) as z:
        def save(name,value):
            need(name not in hashes,"Duplicate member");b=enc(value);hashes[name]=sha(b);z.writestr(name,b)
        for case,title,body,target,gold in CASES:
            need(body.count(target)==1,"Target identity")
            a=body.index(target);b=a+len(target)
            rec={"case":case,"title":title,"body":body,"target":target,"target_span":[a,b],"expected":gold,"diagnostics":{},"native_runs":[]}
            # Models independently examine the untouched target and untouched whole BODY.
            for name,nlp in (("en_core_web_trf",native),("en_core_web_sm",small)):
                one=tokens(nlp(target));whole=tokens(nlp(body))
                rec["diagnostics"][name]={"isolated":observe(one,0,len(target),gold),"whole_body":observe(whole,a,b,gold),"whole_body_tokens":whole}
            row={"case":case,"expected":gold,"native_modes":[]}
            try:
                reader=s01["synthetic"](struct,prod,"s06_r8_"+case,title,body)
                rec["reader"]=reader
                for mode in ("original_vocabulary","no_vocabulary"):
                    item={"mode":mode};stage="S01"
                    try:
                        entity.SEMANTIC_VOCAB_ROOT=original_vocab if mode=="original_vocabulary" else absent
                        before=enc(reader);e=entity.run_entity_concept_intelligence_v1(reader)
                        stage="S02";g=phrase.run_phrase_neighborhood_intelligence_v1(e)
                        stage="S03";t=topic["run_topic_intent_intelligence_v1"](g,reader)
                        stage="S04";sc=section_helper["chain"](sections,t,g,e,reader)
                        stage="S05";l,trace,error=logical_helper["chain"](logic,sc);need(not error,"S05 "+str(error))
                        stage="S06";need(enc(reader)==before,"Reader changed")
                        upstream=enc([l,e,reader]);final=rel["run_reader_grounded_relational_intelligence_v1"](l,e,reader,body)
                        need(enc([l,e,reader])==upstream,"S06 changed input")
                        stage="S07";handoff=q1["intake"](s07,final)
                        obs=native_observation(final,body,a,b,gold)
                        item.update(obs,claim_count=len(l["logical_claim_units"]),s07_accepted=handoff["accepted"])
                        item["status"]="MATCH" if obs["gold_match"] and not obs["invalid_spans"] and handoff["accepted"] else "REVIEW"
                        rec["native_runs"].append(dict(item,logical=l,entity=e,output=final))
                    except Exception as exc:
                        item.update(status="EXECUTION_REVIEW",stage=stage,error=repr(exc));rec["native_runs"].append(dict(item,traceback=traceback.format_exc()))
                    finally:entity.SEMANTIC_VOCAB_ROOT=original_vocab
                    row["native_modes"].append(item)
            except Exception as exc:row.update(reader_error=repr(exc));rec["traceback"]=traceback.format_exc()
            row["diagnostics"]={m:{"isolated_match":d["isolated"]["gold_match"],"whole_body_match":d["whole_body"]["gold_match"],"whole_body_triples":d["whole_body"]["local_triples"]} for m,d in rec["diagnostics"].items()}
            rows.append(row);save("fixtures/"+case+".json",rec)
            print("OBSERVED |",case,"|",row["diagnostics"],"| native",[(x["mode"],x["status"],x.get("target_relations")) for x in row["native_modes"]],flush=True)
        verify();verify_fixed()
        matches=sum(v["status"]=="MATCH" for r in rows for v in r["native_modes"])
        reviews=sum(v["status"]=="REVIEW" for r in rows for v in r["native_modes"])
        errors=sum(v["status"]=="EXECUTION_REVIEW" for r in rows for v in r["native_modes"])+sum("reader_error" in r for r in rows)
        summary={"status":"S06_R8_UPSTREAM_CONTEXT_AUTHORITY_RECORDED" if not errors else "S06_R8_EXECUTION_REVIEW_REQUIRED",
                 "r7_evidence_sha256":R7_HASH,"candidate_sha256":CANDIDATE,"cases":rows,"native_matches":matches,"native_reviews":reviews,"execution_reviews":errors,
                 "fixture_evidence_hashes":hashes,"reader_context_candidate_installed":False,"caller_integration_pending":True,
                 "protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO"}
        z.writestr("report.json",enc(summary))
    with zipfile.ZipFile(output) as z:
        need(z.testzip() is None and len(z.namelist())==len(hashes)+1 and set(z.namelist())==set(hashes)|{"report.json"},"ZIP inventory")
        need(z.read("report.json")==enc(summary),"Report readback")
        for name,h in hashes.items():need(sha(z.read(name))==h,"Fixture readback")
    verify();verify_fixed()
    print("STATUS:",summary["status"])
    print("CASES:",len(rows),"| NATIVE MATCH:",matches,"| NATIVE REVIEW:",reviews,"| EXECUTION REVIEW:",errors)
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",output);print("EVIDENCE SHA256:",sha(output.read_bytes()))
    return 2 if errors else 0
if __name__=="__main__":sys.exit(main())

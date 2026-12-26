"""S06 R5: targeted corrections from verified R4 evidence; no installation."""
import copy,hashlib,json,runpy,sys,zipfile
from contextlib import ExitStack
from pathlib import Path
from datetime import datetime
ROOT=Path.cwd().resolve(); HOME=Path.home()
R4="S06_R4_FRESH_NATIVE_SEMANTIC_EVIDENCE_20261225_002024_517585.zip"
R4_HASH="76cda96961fbf10d6a8fd03c4db136f03b3fbdcdfd6faa3f0e2e4571c09b92f2"
H4="LC_S06_R4_FRESH_NATIVE_SEMANTIC_QUALIFICATION.py"
H4_HASH="5fd5f2ddd9199834566bfc4ebfd6779203c999b2bd88a62e357d32fb8c13da4e"
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def candidate(raw,h):
    need(sha(raw)==h,"R3 source authority")
    s=raw.decode().replace("\r\n","\n")
    def change(a,b):
        nonlocal s
        need(s.count(a)==1,"Source anchor drift: "+a[:100]);s=s.replace(a,b,1)
    change('        if v in {"have","do"}:continue # underspecified auxiliary/possession',
'''        # A shared subject is permitted only for an explicit additive finite
        # coordinated predicate with its own object, not alternatives or ellipsis.
        conj_parent=p["head_index"] if p["dependency"]=="conj" else None
        def coordinator(child,parent):
            # spaCy may attach cc to parent or child; require a marker between verbs.
            return [j for j in kids(parent,{"cc"})+kids(child,{"cc"})
                    if by[parent]["end_char"] <= by[j]["start_char"] < by[child]["start_char"]]
        if v in {"have","do"}:continue # underspecified auxiliary/possession''')
    change('        passive=bool(kids(i,{"nsubjpass","auxpass"}))',
'''        passive=bool(kids(i,{"nsubjpass","auxpass"}))
        if not subjects and conj_parent is not None and not passive and objects:
            parent=by[conj_parent]
            cc=coordinator(i,conj_parent)
            if (parent["dependency"]=="ROOT" and p.get("tag") in {"VBP","VBZ","VBD"}
                and parent.get("tag") in {"VBP","VBZ","VBD"}
                and cc and all(lemma(j)=="and" for j in cc)
                and not kids(conj_parent,{"nsubjpass","auxpass","aux"})
                and len(kids(conj_parent,{"nsubj"}))==1
                and not kids(i,{"aux","auxpass"})):
                subjects=kids(conj_parent,{"nsubj"})''')
    change('''        qual=[]
        if any(t["dependency"]=="neg" or t["lemma"].casefold() in {"not","never","no","neither","nor"} for t in ts):qual.append("NEGATED")
        if any(t.get("tag")=="MD" for t in ts):qual.append("MODAL")''',
'''        # Split polarity only at independently asserted finite contrast clauses.
        # Other coordination, modality and sentence-wide conditions stay conservative.
        def subtree(root):
            seen={root};todo=[root]
            while todo:
                for j in children[todo.pop()]:
                    if j not in seen:seen.add(j);todo.append(j)
            return seen
        contrast=[]
        for j in kids(i,{"conj"}):
            cc=coordinator(j,i)
            if (by[j]["pos"] in {"VERB","AUX"} and by[j].get("tag") in {"VBP","VBZ","VBD"}
                and len(kids(j,{"nsubj","nsubjpass"}))==1 and cc
                and all(lemma(k)=="but" for k in cc)):
                contrast.append(j)
        local_ids=set(by)
        for j in contrast:local_ids-=subtree(j)
        if conj_parent is not None:
            cc=coordinator(i,conj_parent)
            if (p.get("tag") in {"VBP","VBZ","VBD"} and len(kids(i,{"nsubj","nsubjpass"}))==1
                and cc and all(lemma(j)=="but" for j in cc)):
                local_ids &= subtree(i)
        local=[by[j] for j in local_ids]
        qual=[]
        if any(t["dependency"]=="neg" or t["lemma"].casefold() in {"not","never","no","neither","nor"} for t in local):qual.append("NEGATED")
        if any(t.get("tag")=="MD" for t in ts):qual.append("MODAL")''')
    change('''            canonical_relation
            in causal_sensitive_relations
        )

        normalized = dict(''',
'''            canonical_relation
            in causal_sensitive_relations
            or (canonical_relation == "OPEN_PREDICATE:cause"
                and candidate.get("grammar_evidence", {}).get("lemma") == "cause")
        )

        normalized = dict(''')
    out=s.replace("\n","\r\n").encode();compile(out,"s06_r5_candidate.py","exec");return out

def r4_authority(z,q):
    r=json.loads(z.read("report.json")); hashes=r["fixture_evidence_hashes"]
    need(r["status"]=="S06_R4_FRESH_NATIVE_TARGETED_REVIEW_REQUIRED" and r["candidate_sha256"]==q["CANDIDATE_HASH"]
         and r["r3_evidence_sha256"]==q["R3_HASH"] and r["protected_inputs_preserved"] is True
         and r["application_patches"]==0 and r["production_activation"]=="NO-GO","R4 authority")
    need(len(r["results"])==60 and sum(x["status"]=="SEMANTIC_MATCH" for x in r["results"])==52
         and {x["case"] for x in r["results"] if x["status"]!="SEMANTIC_MATCH"}=={"unicode","two_predicates","causal_explicit","scope_locality"},"R4 result inventory")
    need(z.testzip() is None and len(z.namelist())==len(hashes)+1 and set(z.namelist())==set(hashes)|{"report.json"},"R4 archive inventory")
    for n,h in hashes.items():need(sha(z.read(n))==h,"R4 evidence mismatch "+n)
    return r

def replay_r4(z,q,h1,s07,ns,archive=None):
    r=r4_authority(z,q);rows=[]
    for old in r["results"]:
        name,mode=old["case"],old["mode"]
        key=f"fixtures/{name}/{mode}.json";x=json.loads(z.read(key))
        l,e,reader,body=x["logical"],x["entity"],x["reader"],x["body"]
        before=enc([l,e,reader,body]);out=ns["run_reader_grounded_relational_intelligence_v1"](l,e,reader,body)
        need(enc([l,e,reader,body])==before,"Upstream mutated")
        obs=q["inspect"](h1,l,out,body,x["expected"],x["expected_qualifiers"],x["expected_causal_boundary"])
        need(obs["integrity_passed"] and h1["intake"](s07,out)["accepted"],"Integrity or S07 gate: "+key)
        exact=enc(out)==enc(x["output"])
        semantic=obs["semantic_matches"]==obs["semantic_checks"]
        if name=="unicode":
            # No claim exists in upstream S05; do not reinterpret or fabricate it in S06.
            need(not l["logical_claim_units"] and not out["relational_candidates"] and exact and not semantic,"Unicode upstream boundary changed")
            status="UPSTREAM_LINGUISTIC_REVIEW"
        elif old["status"]=="SEMANTIC_MATCH":
            need(semantic and exact,"Regression of accepted R4 output: "+key);status="PASS"
        else:
            need(semantic,"Target correction failed: "+key);status="PASS"
        row={"case":name,"mode":mode,"status":status,"exact_r4_output":exact,"observation":obs,"output_sha256":sha(enc(out))}
        rows.append(row)
        if archive:archive.writestr("r4_outputs/"+name+"/"+mode+".json",enc(out))
        print(status,"|",name,mode,"| checks",obs["semantic_matches"],"/",obs["semantic_checks"],flush=True)
    need(sum(x["status"]=="PASS" for x in rows)==58,"R4 correction coverage")
    return rows

def reader_diagnostics(z, archive):
    # Compare installed, fingerprint-qualified models without changing reader selection.
    import gc,spacy
    spacy.require_cpu()
    probes=(
        ("original","Cafés roast cocoa."),
        ("ascii","Cafes roast cocoa."),
        ("synonym","Coffee shops roast cocoa."),
        ("accent_unambiguous","Cafés serve coffee."),
        ("context","Cafés roast cocoa every morning."),
        ("noun_phrase","Café roast cocoa blend."),
        ("noun_phrase_context","The café roast cocoa blend."),
        ("other_subject","Factories roast cocoa."),
    )
    rows=[]
    for name in ("en_core_web_sm","en_core_web_trf"):
        nlp=spacy.load(name);need(nlp.lang=="en" and nlp.meta.get("version")=="3.8.0","Model identity")
        for case,body in probes:
            doc=nlp(body)
            tokens=[{"text":t.text,"lemma":t.lemma_,"pos":t.pos_,"tag":t.tag_,"dependency":t.dep_,"head":t.head.i,"index":t.i,"start":t.idx,"end":t.idx+len(t.text)} for t in doc]
            need(all(body[t["start"]:t["end"]]==t["text"] for t in tokens),"Diagnostic token span")
            rows.append({"model":name,"case":case,"body":body,"tokens":tokens})
            print("READER DIAGNOSTIC |",name,case,"|",[(t["text"],t["pos"],t["dependency"]) for t in tokens],flush=True)
            del doc
        del nlp;gc.collect()
    scan=json.loads(z.read("caller_scan.json"))
    parse_review=[]
    for row in scan["parse_errors"]:
        rel=row["path"];path=ROOT/rel;need(path.resolve().is_relative_to(ROOT),"Caller path outside repository")
        raw=pin(path,scan["source_fingerprints"][rel])
        archive.writestr("caller_parse_review/"+rel,raw)
        parse_review.append(dict(row,sha256=sha(raw)))
    archive.writestr("reader_diagnostics.json",enc(rows))
    archive.writestr("caller_parse_review.json",enc(parse_review))
    return rows,parse_review

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={ROOT/H4:H4_HASH,HOME/R4:R4_HASH}
    def verify_fixed():
        for p,h in fixed.items():pin(p,h)
    verify_fixed();q=runpy.run_path(str(ROOT/H4));fixed.update({ROOT/q["H3"]:q["H3_HASH"],HOME/q["R3"]:q["R3_HASH"]});verify_fixed()
    h3=runpy.run_path(str(ROOT/q["H3"]));fixed[ROOT/h3["HELPER"]]=h3["HELPER_HASH"];verify_fixed()
    h2=runpy.run_path(str(ROOT/h3["HELPER"]));fixed.update({ROOT/h2["R1"]:h2["R1_HASH"],ROOT/h2["R7"]:h2["R7_HASH"]});verify_fixed()
    h1=runpy.run_path(str(ROOT/h2["R1"]));h7=runpy.run_path(str(ROOT/h2["R7"]))
    sources,verify,h6,h4=h7["prepare"](True)
    fixed.update({ROOT/h1["S07"]:h1["S07_HASH"],HOME/h1["R7"]:h1["R7_HASH"],**{HOME/n:h for n,h in h3["ARCHIVES"].values()}});verify_fixed()
    s07=runpy.run_path(str(ROOT/h1["S07"]))
    with zipfile.ZipFile(HOME/q["R3"]) as z:raw,r3=q["authority"](z)
    proposed=candidate(raw,q["CANDIDATE_HASH"]);need(sha(proposed)=="f39af03d4e13966d8ac953d33c3665ae7b8cf1e739dc8f8e195ec7a4e303e1ee","R5 candidate fingerprint");ns=h4["load"](proposed)
    output=HOME/("S06_R5_TARGETED_SEMANTIC_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    print("PASS | Exact R3/R4 and protected installed sources")
    with ExitStack() as stack:
        z={k:stack.enter_context(zipfile.ZipFile(HOME/n)) for k,(n,h) in h3["ARCHIVES"].items()}
        r4=stack.enter_context(zipfile.ZipFile(HOME/R4))
        r4_authority(r4,q)
        out=stack.enter_context(zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED))
        # Invoke original R3 regression and 19 tamper controls against this exact candidate.
        qualify=h3["qualify"];g=qualify.__globals__;g["candidate"]=lambda _:proposed;g["R3_HASH"]=sha(proposed)
        report,_=qualify(z,h2,h1,h4,s07,out)
        oldrows={x["case"]:x for x in r3["cases"]}
        changes=[x["case"] for x in report["cases"] if x["output_sha256"]!=oldrows[x["case"]]["output_sha256"]]
        need(not changes,"Previously certified R3 output changed")
        rows=replay_r4(r4,q,h1,s07,ns,out)
        diagnostics,parse_review=reader_diagnostics(r4,out)
        verify();verify_fixed()
        summary={"status":"S06_R5_TARGETED_CORRECTION_CANDIDATE_PASSED_UPSTREAM_REVIEW_OPEN",
                 "candidate_sha256":sha(proposed),"r3_candidate_sha256":q["CANDIDATE_HASH"],"r3_regressions":report,
                 "r3_changed_outputs":changes,"r4_runs":rows,"upstream_linguistic_review":"unicode: reader tags roast as NOUN; S05 claims=0",
                 "reader_diagnostic_count":len(diagnostics),"caller_parse_review":parse_review,"caller_scan_review_open":True,"application_patches":0,"protected_inputs_preserved":True,"production_activation":"NO-GO"}
        out.writestr("candidate.py",proposed);out.writestr("report.json",enc(summary))
    with zipfile.ZipFile(output) as z:need(z.testzip() is None and sha(z.read("candidate.py"))==sha(proposed) and z.read("report.json")==enc(summary),"Evidence archive integrity")
    verify();verify_fixed()
    print("STATUS:",summary["status"])
    print("R3 REPLAY: 124/124 | R3 CHANGED OUTPUTS:",len(changes),"| CONTROLS: 19/19")
    print("R4 MATCH: 58/60 | UPSTREAM LINGUISTIC REVIEW: 2/60 | S07 HANDOFF: 60/60")
    print("READER DIAGNOSTICS:",len(diagnostics),"| CALLER PARSE REVIEW:",len(parse_review))
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",output);print("EVIDENCE SHA256:",sha(output.read_bytes()))
if __name__=="__main__":main()

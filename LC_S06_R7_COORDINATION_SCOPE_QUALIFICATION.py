"""S06 R7: qualify predicate alternatives and finite-auxiliary contrast, no install."""
import hashlib,json,runpy,sys,zipfile
from pathlib import Path
from datetime import datetime
from contextlib import ExitStack

ROOT=Path.cwd().resolve()
HOME=Path.home()
H6="LC_S06_R6_CONTEXTUAL_BOUNDARY_QUALIFICATION.py"
H6_HASH="9c865fd5653f32e6f51090641599ccdf887e18d8bfcba1f49929350c3ff05ac7"
H5="LC_S06_R5_TARGETED_SEMANTIC_CORRECTION_QUALIFICATION.py"
H5_HASH="546f1a9b4648ad7226523c825c4d776afb232e541be98fef5f183a44e1cdc4b2"
R6="S06_R6_CONTEXTUAL_BOUNDARY_EVIDENCE_20261225_145337_827031.zip"
R6_HASH="97428ae36b6b1a9caff6e391bbf37681dc15b09df9a86fc75d35ad6dc839808d"
R5_CANDIDATE="f39af03d4e13966d8ac953d33c3665ae7b8cf1e739dc8f8e195ec7a4e303e1ee"
TARGETS={"shared_or","independent_negative_last"}

def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b

def candidate(raw):
    need(sha(raw)==R5_CANDIDATE,"Exact R5 source required")
    s=raw.decode().replace("\r\n","\n")
    def change(a,b):
        nonlocal s
        need(s.count(a)==1,"Source anchor drift: "+a[:100])
        s=s.replace(a,b,1)
    change('        # A shared subject is permitted only for an explicit additive finite\n        # coordinated predicate with its own object, not alternatives or ellipsis.',
           '        # A shared subject is permitted for explicit finite coordination.\n        # Alternatives are retained as rejected signals, not assertions.')
    change('        if v in {"have","do"}:continue # underspecified auxiliary/possession',
'''        def finite(k):
            return (by[k].get("tag") in {"VBP","VBZ","VBD"}
                    or any(by[j].get("tag") in {"VBP","VBZ","VBD"}
                           for j in kids(k,{"aux","auxpass"})))
        # Identify the connected verbal coordination group, not unrelated nouns.
        group={i};todo=[i]
        while todo:
            k=todo.pop()
            neighbors=[j for j in kids(k,{"conj"}) if by[j]["pos"] in {"VERB","AUX"}]
            if by[k]["dependency"]=="conj":
                parent=by[k]["head_index"]
                if by[parent]["pos"] in {"VERB","AUX"}:neighbors.append(parent)
            for j in neighbors:
                if j not in group:group.add(j);todo.append(j)
        alternative=any(lemma(j) in {"or","nor"} for child in group
                        if by[child]["dependency"]=="conj" and by[child]["head_index"] in group
                        for j in coordinator(child,by[child]["head_index"]))
        if v in {"have","do"}:continue # underspecified auxiliary/possession''')
    change('                and cc and all(lemma(j)=="and" for j in cc)',
           '                and cc and (all(lemma(j)=="and" for j in cc)\n                            or (alternative and all(lemma(j) in {"or","nor"} for j in cc)))')
    change('if (by[j]["pos"] in {"VERB","AUX"} and by[j].get("tag") in {"VBP","VBZ","VBD"}',
           'if (by[j]["pos"] in {"VERB","AUX"} and finite(j)')
    change('if (p.get("tag") in {"VBP","VBZ","VBD"} and len(kids(i,{"nsubj","nsubjpass"}))==1',
           'if (finite(i) and len(kids(i,{"nsubj","nsubjpass"}))==1')
    change('        local=[by[j] for j in local_ids]\n        qual=[]',
           '        local=[by[j] for j in local_ids]\n        qual=[]\n        if alternative:qual.append("ALTERNATIVE")')
    out=s.replace("\n","\r\n").encode()
    compile(out,"s06_r7_candidate.py","exec")
    return out

def authority6(z,h6):
    r=json.loads(z.read("report.json"));hashes=r["fixture_evidence_hashes"]
    need(r["status"]=="S06_R6_TARGETED_REVIEW_REQUIRED" and r["candidate_sha256"]==R5_CANDIDATE
         and r["r3_evidence_sha256"]==h6["R3_HASH"] and r["r5_evidence_sha256"]==h6["R5_HASH"]
         and r["protected_inputs_preserved"] is True and r["application_patches"]==0
         and r["production_activation"]=="NO-GO","R6 authority")
    need(z.testzip() is None and len(z.namelist())==len(hashes)+1 and set(z.namelist())==set(hashes)|{"report.json"},"R6 inventory")
    for n,h in hashes.items():need(sha(z.read(n))==h,"R6 digest "+n)
    rows=r["results"]
    need(len(rows)==42 and len({(x["case"],x["mode"]) for x in rows})==42
         and sum(x["status"]=="SEMANTIC_MATCH" for x in rows)==34
         and {x["case"] for x in rows if x["status"]=="SEMANTIC_REVIEW"}==TARGETS
         and sum(x["status"]=="UPSTREAM_PARSE_MISS_SAFE_ABSTENTION" for x in rows)==4
         and all(x["s07_accepted"] and x["integrity_passed"] for x in rows),"R6 coverage")
    return r

def replay6(z,h6,h1,s07,ns,out=None):
    r=authority6(z,h6);rows=[]
    for old in r["results"]:
        name,mode=old["case"],old["mode"];key=f"fixtures/{name}/{mode}.json"
        x=json.loads(z.read(key));l,e,reader,body=(x[k] for k in ("logical","entity","reader","body"))
        before=enc([l,e,reader,body])
        result=ns["run_reader_grounded_relational_intelligence_v1"](l,e,reader,body)
        need(enc([l,e,reader,body])==before,"Upstream changed "+key)
        obs=h6["inspect"](h1,l,result,body,x["expected"],x["expected_qualifiers"],x["expected_causal_boundary"])
        need(obs["integrity_passed"] and h1["intake"](s07,result)["accepted"],"Integrity/S07 "+key)
        exact=enc(result)==enc(x["output"])
        if name in h6["KNOWN_MISSES"]:
            need(exact and not l["logical_claim_units"] and not result["relational_candidates"],"Upstream abstention changed")
            status="UPSTREAM_PARSE_MISS_SAFE_ABSTENTION"
        else:
            need(obs["semantic_matches"]==obs["semantic_checks"],"Semantic failure "+key)
            if name not in TARGETS:need(exact,"Previously accepted R6 output changed "+key)
            if name=="shared_or":
                rejections=[q for u in result["relational_claim_units"] for q in u.get("relational_signal_rejections",[])]
                verbs={q["grammar_evidence"]["predicate"]["text"] for q in rejections if "ALTERNATIVE" in q.get("grammar_evidence",{}).get("qualifiers",[])}
                need(verbs=={"wash","sort"},"Both alternative predicates must be audited")
            status="SEMANTIC_MATCH"
        row={"case":name,"mode":mode,"status":status,"exact_r6_output":exact,"observation":obs,"output_sha256":sha(enc(result))}
        rows.append(row)
        if out:out.writestr("r6_outputs/"+name+"/"+mode+".json",enc(result))
        print(status,"|",name,mode,"|",obs["semantic_matches"],"/",obs["semantic_checks"],"| exact prior=",exact,flush=True)
    need(sum(row["status"]=="SEMANTIC_MATCH" for row in rows)==38,"R6 coverage")
    for name,*_ in h6["P"]:
        a,b=[row for row in rows if row["case"]==name]
        need(sorted(a["observation"]["validated"])==sorted(b["observation"]["validated"]),"Vocabulary parity "+name)
    return rows

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={ROOT/H6:H6_HASH,ROOT/H5:H5_HASH,HOME/R6:R6_HASH}
    def verify_fixed():
        for p,h in fixed.items():pin(p,h)
    verify_fixed()
    h6=runpy.run_path(str(ROOT/H6));h5=runpy.run_path(str(ROOT/H5))
    fixed.update({ROOT/h6["H3"]:h6["H3_HASH"],HOME/h6["R3"]:h6["R3_HASH"],HOME/h6["R5"]:h6["R5_HASH"],HOME/h6["R4"]:h6["R4_HASH"],ROOT/h6["H4SCRIPT"]:h6["H4SCRIPT_HASH"]})
    verify_fixed()
    q=runpy.run_path(str(ROOT/h6["H4SCRIPT"]));h3=runpy.run_path(str(ROOT/h6["H3"]))
    fixed[ROOT/h3["HELPER"]]=h3["HELPER_HASH"];verify_fixed()
    h2=runpy.run_path(str(ROOT/h3["HELPER"]))
    fixed.update({ROOT/h2["R1"]:h2["R1_HASH"],ROOT/h2["R7"]:h2["R7_HASH"]});verify_fixed()
    h1=runpy.run_path(str(ROOT/h2["R1"]));h7=runpy.run_path(str(ROOT/h2["R7"]))
    sources,verify,h6_prior,h4=h7["prepare"](True)
    fixed.update({ROOT/h1["S07"]:h1["S07_HASH"],HOME/h1["R7"]:h1["R7_HASH"],**{HOME/n:h for n,h in h3["ARCHIVES"].values()}});verify_fixed()
    s07=runpy.run_path(str(ROOT/h1["S07"]))
    with zipfile.ZipFile(HOME/h6["R3"]) as z:_,r3=h6["authority"](z)
    with zipfile.ZipFile(HOME/h6["R5"]) as z:raw,r5=h6["r5_authority"](z,r3)
    proposed=candidate(raw)
    need(sha(proposed)=="5fecd167cf68eb717c80c004d13f83ac1b60c48e1519ed01d3a3ea0b5ac4f209","Exact tested R7 candidate fingerprint")
    ns=h4["load"](proposed)
    print("PASS | Exact R3/R5/R6 evidence and protected installed sources")
    output=HOME/("S06_R7_COORDINATION_SCOPE_CANDIDATE_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with ExitStack() as stack:
        zz={k:stack.enter_context(zipfile.ZipFile(HOME/n)) for k,(n,h) in h3["ARCHIVES"].items()}
        z4=stack.enter_context(zipfile.ZipFile(HOME/h6["R4"]))
        z6=stack.enter_context(zipfile.ZipFile(HOME/R6))
        r6=authority6(z6,h6)
        scan=json.loads(z6.read("caller_scan.json"))
        # Recheck every previously scanned source; no claims that historical
        # syntax-review files are inactive or that native runtime is connected.
        fixed.update({ROOT/n:h for n,h in scan["source_fingerprints"].items()})
        verify_fixed()
        out=stack.enter_context(zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED))
        qualify=h3["qualify"];g=qualify.__globals__;g["candidate"]=lambda _:proposed;g["R3_HASH"]=sha(proposed)
        prior,_=qualify(zz,h2,h1,h4,s07,out)
        old={x["case"]:x["output_sha256"] for x in r3["cases"]}
        need(len(prior["cases"])==124 and all(old[x["case"]]==x["output_sha256"] for x in prior["cases"]),"R3 output regression")
        rows4=h5["replay_r4"](z4,q,h1,s07,ns,out)
        old4={(x["case"],x["mode"]):x["output_sha256"] for x in r5["r4_runs"]}
        need(len(rows4)==60 and all(old4[(x["case"],x["mode"])]==x["output_sha256"] for x in rows4),"R5 output regression")
        rows6=replay6(z6,h6,h1,s07,ns,out)
        verify();verify_fixed()
        summary={"status":"S06_R7_COORDINATION_SCOPE_CANDIDATE_PASSED_UPSTREAM_REVIEW_OPEN","candidate_sha256":sha(proposed),
                 "r6_evidence_sha256":R6_HASH,"r3_regressions":prior,"r4_runs":rows4,"r6_runs":rows6,
                 "r3_exact":124,"r4_r5_exact":60,"r6_exact":38,"r6_corrected":4,"r6_semantic_matches":38,
                 "r6_upstream_parse_misses":4,"caller_parse_review":r6["caller_parse_review"],
                 "caller_integration_pending":True,"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO"}
        out.writestr("candidate.py",proposed);out.writestr("report.json",enc(summary))
    with zipfile.ZipFile(output) as z:
        need(z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==228,"Archive inventory")
        need(z.read("candidate.py")==proposed and z.read("report.json")==enc(summary),"Archive readback")
        for row in prior["cases"]:need(sha(z.read("outputs/"+row["case"]))==row["output_sha256"],"R3 readback")
        for prefix,rows in (("r4_outputs",rows4),("r6_outputs",rows6)):
            for row in rows:need(sha(z.read(prefix+"/"+row["case"]+"/"+row["mode"]+".json"))==row["output_sha256"],"Replay readback")
    verify();verify_fixed()
    print("STATUS:",summary["status"])
    print("R3 REPLAY: 124/124 EXACT | R5 REPLAY: 60/60 EXACT | CONTROLS: 19/19")
    print("R6 REPLAY: 42/42 | SEMANTIC MATCH: 38 | UPSTREAM PARSE MISSES: 4")
    print("R6 CORRECTED: 4/4 | S07 HANDOFF: 42/42 | VOCABULARY PARITY: 21/21")
    print("CALLER REVIEW: OPEN | APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",output);print("EVIDENCE SHA256:",sha(output.read_bytes()))
if __name__=="__main__":main()

"""S05 R6 niche-neutral and optimized candidate qualification. No installation."""
import hashlib,json,runpy,sys,zipfile,time,tracemalloc,gzip,statistics,gc
import importlib.metadata as metadata
from pathlib import Path
from datetime import datetime
ROOT=Path.cwd().resolve()
HOME=Path.home().resolve()
B="backend/server/semantic_intelligence/"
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
def load_candidate(data,filename):
    ns={"__name__":"isolated_candidate","__file__":filename}
    exec(compile(data,filename,"exec"),ns)
    return ns
def timed_chain(ns,stages,source):
    current=source;times={}
    for i,stage in enumerate(stages):
      start=time.perf_counter()
      result=ns[stage](current)
      times[stage]=time.perf_counter()-start
      if i:current=result
    return current,times
def measure(ns,stages,source,accepted):
    before=sha(enc(source)); observations=[]
    for _ in range(3):
      gc.collect()
      start=time.perf_counter()
      output,times=timed_chain(ns,stages,source)
      elapsed=time.perf_counter()-start
      need(enc(output)==accepted,"Repeated output drift")
      observations.append((elapsed,times))
      del output
    gc.collect()
    tracemalloc.start()
    try:
      output,_=timed_chain(ns,stages,source)
      payload=enc(output)
      _,peak=tracemalloc.get_traced_memory()
    finally:tracemalloc.stop()
    need(payload==accepted,"Traced output drift")
    compressed=gzip.compress(payload,compresslevel=6,mtime=0)
    need(gzip.decompress(compressed)==payload,"Lossless roundtrip")
    need(sha(enc(source))==before,"Input mutation")
    return {"source_sha256":before,"output_sha256":sha(payload),"json_bytes":len(payload),"gzip_bytes":len(compressed),"traced_peak_bytes":peak,"median_build_seconds":statistics.median(t for t,_ in observations),"median_stage_seconds":{k:statistics.median(v[k] for _,v in observations) for k in stages},"nonadjacent_pairs":len(output["non_adjacent_pair_evaluations"]),"section_count":output["section_count"],"lossless_roundtrip":True,"exact_output_preserved":True}
def show(kind,m):
    print(f"{kind} | {m['case']} | claims={m['claims']} | nonadjacent_pairs={m['nonadjacent_pairs']} | build={m['median_build_seconds']:.4f}s | JSON={m['json_bytes']/1048576:.2f} MiB | gzip={m['gzip_bytes']/1048576:.2f} MiB | peak={m['traced_peak_bytes']/1048576:.2f} MiB",flush=True)
def candidate(data, optimized=True):
    need(sha(data)=="778f99dbf326f2e1ab14cdbfa400bc972bc80fd762b6da9cc34e5d4b8bcd8960","R3 patch authority")
    s=data.decode("utf-8"); newline="\r\n" if "\r\n" in s else "\n"
    s=s.replace("\r\n","\n")
    a=s.index("def detect_non_adjacent_same_section_relations_v1(")
    b=s.index("\ndef map_premise_conclusion_v1(",a)
    segment=s[a:b]
    def replace(old,new):
        nonlocal segment
        if segment.count(old)!=1:raise RuntimeError("Patch anchor mismatch: "+old[:80])
        segment=segment.replace(old,new,1)
    replace('        "baby",\n        "babies",\n        "child",\n        "children",\n','')
    if optimized:
        replace('''        for left_index in range(
            len(section_units)
        ):''','''        # Cache text features and accepted condition cues once per claim.
        # Keep the complete canonical pair audit and identical pair order.
        features = []
        for unit in section_units:
            terms = substantive_terms(str(unit.get("text") or ""))
            signals = (unit.get("discourse_signal_analysis") or {}).get("signals", [])
            conditions = [
                signal for signal in signals
                if signal.get("accepted") is True
                and signal.get("signal_type") == "CONDITION"
                and isinstance(signal.get("start_char"), int)
                and signal.get("start_char") <= 5
            ]
            features.append((terms, conditions))
        article_prefix = str(adjacent_relation_result.get("article_id") or "") + "|"

        for left_index in range(
            len(section_units)
        ):''')
        start=segment.index('                right_signals = list(')
        end=segment.index('                shared_terms = sorted(',start)
        old=segment[start:end]
        replace(old,'''                left_terms = features[left_index][0]
                right_terms, initial_conditions = features[right_index]

''')
        replace('''                    str(
                        adjacent_relation_result.get(
                            "article_id"
                        )
                        or ""
                    )
                    + "|"
                    + str(source_id)''','''                    article_prefix
                    + str(source_id)''')
    result=(s[:a]+segment+s[b:]).replace("\n",newline).encode("utf-8")
    compile(result,"s05_r6_candidate","exec")
    return result
R3="S05_R3_SEMANTIC_CORRECTION_CANDIDATE_20261224_130633_884422.zip"
R4="S05_R4_ZERO_CLAIM_COMPATIBILITY_EVIDENCE_20261224_134305_848179.zip"
R5="S05_R5_RESOURCE_AND_NICHE_PARITY_EVIDENCE_20261224_135312_577552.zip"
R3_HASH="ee83b53d6a2ac405446dc572f434ce9a009159c605af47b7c6d0a3610835549e"
R4_HASH="b1698f9d1302e13994a80b9ea2e6540b49f5f745d83e3428a910d825a1eccb7d"
R5_HASH="bac0da7777aadde241618a6665b67ebb06dd3d763590c5bd7ed0e4353c650eec"
R1_HELPER="LC_S05_R1_EVIDENCE_INTEGRITY_CANDIDATE_QUALIFICATION.py"
R1_HASH="61cb125643fbad92ee84891af8fb544f5ec11f6971c5d1157713c21e04d3fe86"
S05_HASH="778f99dbf326f2e1ab14cdbfa400bc972bc80fd762b6da9cc34e5d4b8bcd8960"
REFERENCE_HASH="e0dc3bf69605c1c3fe2038991e128096b4eaecafd0c7e49c2b7670b1a87de1b0"
CANDIDATE_HASH="dfab56b70e32e9b991b6b4f9b9ccb1826f0a83d970d098112d702e4d107116fc"
S06_CANDIDATE_HASH="07fdd1470297c39836a7675ffa9a2d733843ba14e38e72483410e9609639ad82"
NICHE_TERMS={"baby","babies","child","children"}

def compare_pairs(old,new,allow_new_relation=False):
    import re
    # Independent oracle: only the restored terms can change pair evidence.
    units={u["logical_claim_unit_id"]:u for u in old["logical_claim_units"]}
    a=old["non_adjacent_pair_evaluations"]; b=new["non_adjacent_pair_evaluations"]
    need(len(a)==len(b),"Pair audit inventory changed")
    changed=0
    for p,q in zip(a,b):
        left=units[p["source_logical_claim_unit_id"]]["text"]
        right=units[p["target_logical_claim_unit_id"]]["text"]
        terms=lambda x:set(re.findall(r"[A-Za-z][A-Za-z'-]+",x.lower()))
        expected=sorted(set(p["shared_substantive_terms"]) | (terms(left)&terms(right)&NICHE_TERMS))
        need(q["shared_substantive_terms"]==expected and q["shared_substantive_term_count"]==len(expected),"Unexpected term delta")
        stable=dict(q)
        stable["shared_substantive_terms"]=p["shared_substantive_terms"]
        stable["shared_substantive_term_count"]=p["shared_substantive_term_count"]
        if allow_new_relation:
            for k in ("relation_detected","logical_relation_id","relation_type"):
                stable[k]=p[k]
        need(stable==p,"Unexpected pair evidence delta")
        changed+=p!=q
    if not allow_new_relation:
        repaired=dict(new);repaired["non_adjacent_pair_evaluations"]=a
        need(enc(repaired)==enc(old),"Previously approved non-pair intelligence changed")
    return changed

def benchmark(ref,opt,stages,source,accepted):
    # Only the hot stage is timed here; serialization and setup are excluded.
    upstream,_=timed_chain(ref,stages[:4],source)
    stage=stages[4]
    want=enc(ref[stage](upstream))
    need(enc(opt[stage](upstream))==want,"Optimizer stage mismatch")
    obs=[[],[]]
    before=sha(enc(upstream))
    for r in range(9):
        for i in ([0,1] if r%2==0 else [1,0]):
            ns=(ref,opt)[i]
            gc.collect()
            start=time.perf_counter()
            out=ns[stage](upstream)
            obs[i].append(time.perf_counter()-start)
            need(enc(out)==want,"Benchmark output mismatch")
            del out
    need(sha(enc(upstream))==before,"Benchmark input changed")
    t0,t1=[statistics.median(x) for x in obs]
    ref_measure=measure(ref,stages,source,accepted)
    opt_measure=measure(opt,stages,source,accepted)
    return {"reference_stage_seconds":t0,"optimized_stage_seconds":t1,"stage_reduction_fraction":1-t1/t0,"reference_full":ref_measure,"optimized_full":opt_measure}

def qualify(z3,z4,z5,h5,h1):
    r3=json.loads(z3.read("candidate_report.json"));r4=json.loads(z4.read("candidate_report.json"));r5=json.loads(z5.read("report.json"))
    raw=z3.read("candidate.py");rel=z4.read("s06_candidate.py")
    need(r3["status"]=="S05_R3_SEMANTIC_CORRECTION_CANDIDATE_PASSED" and not r3["errors"] and len(r3["results"])==64 and all(x["passed"] for x in r3["results"]) and len(r3["controls"])==28 and all(x["rejected"] for x in r3["controls"]),"R3 authority")
    need(r4["status"]=="S05_R4_ZERO_CLAIM_COMPATIBILITY_CANDIDATE_PASSED" and r4["r3_evidence_sha256"]==R3_HASH and r4["protected_inputs_preserved"] and len(r4["intake_replays"])==64 and all(x["accepted"] for x in r4["intake_replays"]) and len(r4["native_full_chains"])==30 and len(r4["controls"])==39 and all(x["rejected"] for x in r4["controls"]),"R4 authority")
    need(r5["status"]=="S05_R5_RESOURCE_AND_NICHE_PARITY_BASELINE_RECORDED" and r5["parity_status"]=="DIFFERENTIAL_REVIEW" and r5["r3_sha256"]==R3_HASH and r5["r4_sha256"]==R4_HASH and r5["protected_inputs_preserved"] and len(r5["replays"])==64 and len(r5["stress_measurements"])==4 and len(r5["parity_observations"])==2,"R5 authority")
    need(sha(raw)==r3["candidate_sha256"]==r4["s05_candidate_sha256"]==r5["s05_candidate_sha256"]==S05_HASH,"S05 authority")
    need(sha(rel)==r4["s06_candidate_sha256"]==r5["s06_candidate_sha256"]==S06_CANDIDATE_HASH,"S06 authority")
    reference=candidate(raw,False);optimized=candidate(raw,True)
    need(sha(reference)==REFERENCE_HASH and sha(optimized)==CANDIDATE_HASH,"Candidate digest")
    old=load_candidate(raw,B+"logical_intelligence_v1.py")
    ref=load_candidate(reference,B+"logical_intelligence_v1.py")
    opt=load_candidate(optimized,B+"logical_intelligence_v1.py")
    downstream=load_candidate(rel,S06)
    stages=h5["STAGES"];rows=[];bench=[];parity=[];records={}
    def run(name,obj,allow_new_relation=False):
        src=obj["source"]; baseline=obj["output"]; pre=sha(enc(src))
        original,_=timed_chain(old,stages,src)
        need(enc(original)==enc(baseline),"Baseline drift: "+name)
        corrected,_=timed_chain(ref,stages,src)
        out,_=timed_chain(opt,stages,src)
        need(enc(out)==enc(corrected),"Optimization changes corrected semantics: "+name)
        count=compare_pairs(baseline,out,allow_new_relation)
        need(sha(enc(src))==pre,"Source mutated")
        inspection=h5["inspect"](src,out,downstream)
        need(inspection["native_certified"] and inspection["exact_claim_inventory"] and inspection["article_identity_preserved"] and not inspection["claim_identity_or_text_mismatch_ids"] and not inspection["claim_absolute_span_missing_or_changed_ids"] and inspection["s06_intake_accepted"],"Native certification or handoff: "+name)
        if not allow_new_relation:
            need(enc(downstream["validate_relational_intelligence_intake_v1"](baseline))==enc(downstream["validate_relational_intelligence_intake_v1"](out)),"S06 receipt changed")
        result={"case":name,"claims":out["logical_claim_unit_count"],"changed_pair_rows":count,"exact_prior_output":enc(baseline)==enc(out),"output_sha256":sha(enc(out)),"prior_output_sha256":sha(enc(baseline)),"input_sha256":pre,"s06_intake_accepted":True}
        records["outputs/"+name]=enc(out)
        print("PASS | "+name+" | changed_pair_rows="+str(count),flush=True)
        return result,out
    for row in r3["results"]:
        name=row["group"]+"/"+row["case"]+".json"
        data=z3.read(name)
        need(sha(data)==r3["fixture_evidence_hashes"][name],"R3 member digest")
        obj=json.loads(data)
        need(sha(enc(obj["output"]))==row["output_sha256"],"R3 output digest")
        result,_=run(name,obj)
        rows.append(result)
    need(len(rows)==64 and sum(not x["exact_prior_output"] for x in rows)==4,"Qualified replay delta inventory")
    for m in r5["stress_measurements"]:
        name="stress/"+m["case"]+".json"
        obj=json.loads(z5.read(name))
        need(sha(enc(obj["source"]))==m["source_sha256"] and sha(enc(obj["output"]))==m["output_sha256"],"Stress fingerprint")
        result,out=run(name,obj)
        need(result["exact_prior_output"],"Stress output changed")
        stats=benchmark(ref,opt,stages,obj["source"],enc(out))
        stats.update(case=name,claims=out["logical_claim_unit_count"],pairs=len(out["non_adjacent_pair_evaluations"]))
        bench.append(stats)
        print(f"BENCHMARK | {name} | {stats['reference_stage_seconds']*1000:.3f} -> {stats['optimized_stage_seconds']*1000:.3f} ms | reduction={stats['stage_reduction_fraction']*100:.2f}% | JSON={stats['optimized_full']['json_bytes']/1048576:.2f} MiB | peak={stats['optimized_full']['traced_peak_bytes']/1048576:.2f} MiB",flush=True)
    for noun in ("child","robot"):
        name="parity/"+noun+".json";obj=json.loads(z5.read(name))
        result,out=run(name,obj,noun=="child")
        p=out["non_adjacent_pair_evaluations"]
        need(len(p)==1 and p[0]["shared_substantive_terms"]==sorted((noun,"supervision")) and p[0]["relation_detected"] is True and p[0]["structurally_strong"] is True and p[0]["target_initial_condition"] is True,"Niche parity not resolved")
        need(len(out["non_adjacent_relations"])==1 and out["non_adjacent_relations"][0]["conditional_structure_finalized"] is True and out["non_adjacent_relations"][0]["causal_relation_inferred"] is False and out["non_adjacent_relations"][0]["truth_assessed"] is False,"Conditional reasoning boundary")
        need(len(out["eligible_finalized_chain_edges"])==1 and out["logical_chain_count"]==0,"Unexpected chain")
        if noun=="child":
            need(not obj["output"]["non_adjacent_relations"] and out["conditional_mappings"]==obj["output"]["conditional_mappings"],"Unexpected child delta")
            for k in ("premise_conclusion_mappings","qualification_mappings","exception_mappings","adjacent_relations","logical_tension_candidates","logical_chains","intra_claim_support_clarification_contrast_mappings","cross_claim_support_clarification_contrast_mappings"):
                need(out[k]==obj["output"][k],"Unrelated parity delta "+k)
        else: need(result["exact_prior_output"],"Robot regression")
        parity.append(result)
        print("PARITY PASS | "+noun+" | conditional application detected",flush=True)
    source=json.loads(z3.read("r1_replay/engineering/original_vocabulary.json"))["source"]
    zero=json.loads(z3.read("r1_replay/command/native.json"))["source"]
    controls=h5["controls"](opt,source)+h1["extra_controls"](h5,opt,source,zero)
    need(len(controls)==28 and all(q["rejected"] for q in controls),"S05 integrity controls")
    dense=[m for m in bench if m["claims"]>=100]
    speed_gate=len(dense)==2 and all(m["stage_reduction_fraction"]>=.15 for m in dense)
    memory_gate=all(m["optimized_full"]["traced_peak_bytes"]<=1.10*m["reference_full"]["traced_peak_bytes"] for m in bench)
    report={"status":"S05_R6_NICHE_NEUTRAL_OPTIMIZED_CANDIDATE_PASSED" if speed_gate and memory_gate else "S05_R6_RESOURCE_REVIEW_REQUIRED","r3_sha256":R3_HASH,"r4_sha256":R4_HASH,"r5_sha256":R5_HASH,"s05_original_candidate_sha256":S05_HASH,"s05_candidate_sha256":CANDIDATE_HASH,"s06_candidate_sha256":S06_CANDIDATE_HASH,"replays":rows,"stress_benchmarks":bench,"parity":parity,"controls":controls,"speed_gate":speed_gate,"memory_nonregression_gate":memory_gate,"full_pair_audit_preserved":True,"quadratic_audit_inventory_retained":True,"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO"}
    records.update({"s05_candidate.py":optimized,"s06_candidate.py":rel,"report.json":enc(report)})
    return report,records

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={HOME/S04_REPORT:S04_HASH,HOME/S01_SOURCE:S01_HASH,ROOT/S06:S06_HASH,
        ROOT/S01_HELPER:"2b0f256811b75a6ba765c89a98c82ecaee7a818457d4603f91503ecf059fc32d",
        ROOT/S04_HELPER:"ab44a0d7c6c91c2587b16cdf521077a0231656989ef08e7fc868c329426ecb15",
        ROOT/S05_HELPER:"febf00440d44bb0a2aa32de25c1649ece77e079ef28eabda93c918d48d957231"}
    auth=json.loads(pin(HOME/S04_REPORT,S04_HASH))
    need(auth["status"]=="S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_PASSED" and auth["installed"] is True and auth["protected_inputs_preserved"] is True and not auth["errors"],"S04 authority")
    fixed.update({ROOT/k:v for k,v in auth["installed_fingerprints"].items()})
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
    fixed.update({HOME/R3:R3_HASH,HOME/R4:R4_HASH,HOME/R5:R5_HASH,ROOT/R1_HELPER:R1_HASH})
    verify()

    h5=runpy.run_path(str(ROOT/S05_HELPER))
    h1=runpy.run_path(str(ROOT/R1_HELPER))
    print("PASS | exact R3/R4/R5 authority, protected installed sources, vocabulary and model files",flush=True)
    with zipfile.ZipFile(HOME/R3) as z3,zipfile.ZipFile(HOME/R4) as z4,zipfile.ZipFile(HOME/R5) as z5:
        report,records=qualify(z3,z4,z5,h5,h1)
    verify()
    path=HOME/("S05_R6_NICHE_NEUTRAL_OPTIMIZED_CANDIDATE_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for k,v in records.items():z.writestr(k,v)
    with zipfile.ZipFile(path) as z:
        need(z.testzip() is None and set(z.namelist())==set(records),"ZIP integrity")
        for k,v in records.items():need(z.read(k)==v,"ZIP readback")
    verify()
    print("STATUS:",report["status"])
    print("REPLAY: 64/64 | STRESS: 4/4 | NICHE PARITY: 2/2 | CONTROLS: 28/28")
    print("EXACT PRIOR OUTPUTS: 60/64 | EXPLAINED AUDIT-ONLY DELTAS: 4/64")
    print("FULL PAIR AUDIT PRESERVED: YES | SPEED GATE:",report["speed_gate"],"| MEMORY NONREGRESSION:",report["memory_nonregression_gate"])
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",path)
    print("EVIDENCE SHA256:",sha(path.read_bytes()))
    return 0 if report["speed_gate"] and report["memory_nonregression_gate"] else 1

if __name__=="__main__":sys.exit(main())

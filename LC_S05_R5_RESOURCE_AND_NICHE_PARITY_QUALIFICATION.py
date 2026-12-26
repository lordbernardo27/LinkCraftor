"""S05 R5 read-only resource and niche-parity characterization."""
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
    # Source and archive authority for the accepted S05/S06 pair.
    r3path=HOME/"S05_R3_SEMANTIC_CORRECTION_CANDIDATE_20261224_130633_884422.zip"
    r4path=HOME/"S05_R4_ZERO_CLAIM_COMPATIBILITY_EVIDENCE_20261224_134305_848179.zip"
    fixed.update({
      r3path:"ee83b53d6a2ac405446dc572f434ce9a009159c605af47b7c6d0a3610835549e",
      r4path:"b1698f9d1302e13994a80b9ea2e6540b49f5f745d83e3428a910d825a1eccb7d",
    })
    verify()
    with zipfile.ZipFile(r3path) as z, zipfile.ZipFile(r4path) as zz:
      r3=json.loads(z.read("candidate_report.json"))
      r4=json.loads(zz.read("candidate_report.json"))
      raw=z.read("candidate.py");rel=zz.read("s06_candidate.py")
      need(r3["status"]=="S05_R3_SEMANTIC_CORRECTION_CANDIDATE_PASSED" and not r3["errors"] and len(r3["results"])==64 and all(x["passed"] for x in r3["results"]) and len(r3["controls"])==28 and all(x["rejected"] for x in r3["controls"]),"R3 authority")
      need(sha(raw)==r3["candidate_sha256"]==r4["s05_candidate_sha256"]=="778f99dbf326f2e1ab14cdbfa400bc972bc80fd762b6da9cc34e5d4b8bcd8960","S05 candidate")
      need(r4["status"]=="S05_R4_ZERO_CLAIM_COMPATIBILITY_CANDIDATE_PASSED" and r4["r3_evidence_sha256"]==fixed[r3path] and r4["protected_inputs_preserved"] is True and len(r4["intake_replays"])==64 and all(q["accepted"] for q in r4["intake_replays"]) and len(r4["native_full_chains"])==30 and sum(q["count"]==0 for q in r4["native_full_chains"])==2 and len(r4["controls"])==39 and all(q["rejected"] for q in r4["controls"]),"R4 authority")
      need(sha(rel)==r4["s06_candidate_sha256"]=="07fdd1470297c39836a7675ffa9a2d733843ba14e38e72483410e9609639ad82","S06 candidate")
      ns=load_candidate(raw,B+"logical_intelligence_v1.py")
      downstream=load_candidate(rel,S06)
      print("PASS | exact R3 and R4 candidates, installed sources and model authority",flush=True)
      replays=[]; measures=[];stress=[];probes=[];records={}
      for row in r3["results"]:
        name=row["group"]+"/"+row["case"]+".json"
        member=z.read(name)
        need(sha(member)==r3["fixture_evidence_hashes"][name],"Archive member fingerprint")
        obj=json.loads(member)
        accepted=enc(obj["output"])
        need(sha(accepted)==row["output_sha256"],"Output fingerprint")
        source=obj["source"]
        source_fp=sha(enc(source))
        output,times=timed_chain(ns,h5["STAGES"],source)
        need(sha(enc(source))==source_fp,"S04 source mutated: "+name)
        need(enc(output)==accepted,"S05 replay changed: "+name)
        receipt=downstream["validate_relational_intelligence_intake_v1"](output)
        need(receipt["logical_claim_unit_count"]==row["claims"],"S06 handoff count")
        replays.append({"case":name,"output_sha256":sha(accepted),"claims":row["claims"],"exact":True})
        if row["group"]=="r1_replay" and row["case"].startswith("uucd_") and row["case"].endswith("/original_vocabulary"):
          measurement=measure(ns,h5["STAGES"],source,accepted)
          measurement.update(case=name,claims=row["claims"])
          measures.append(measurement)
          show("ACTUAL",measurement)
        else: print("PASS | replay | "+name,flush=True)
      def native(name,title,body):
        started=time.perf_counter()
        reader=s01["synthetic"](struct,prod,name,title,body)
        e=entity.run_entity_concept_intelligence_v1(reader)
        g=phrase.run_phrase_neighborhood_intelligence_v1(e)
        t=topic["run_topic_intent_intelligence_v1"](g,reader)
        source=h4["chain"](sections,t,g,e,reader)
        return source, time.perf_counter()-started
      for n in (25,50,100,200):
        name="dense_"+str(n)
        body=" ".join(("The motor powers the conveyor.","The controller records the output.","The sensor measures the temperature.","The fan cools the enclosure.")[i%4] for i in range(n))
        source,upstream_seconds=native("s05_r5_"+name,"Equipment operation",body)
        output,_=timed_chain(ns,h5["STAGES"],source)
        accepted=enc(output)
        claims=output["logical_claim_unit_count"]
        need(claims==len(h5["source_claims"](source)) and claims>0,"Stress claim accounting")
        need(all(body[u["article_start_char"]:u["article_end_char"]]==u["text"] for u in output["logical_claim_units"]),"Stress claim source offsets")
        need(downstream["validate_relational_intelligence_intake_v1"](output)["logical_claim_unit_count"]==claims,"Stress S06 intake")
        m=measure(ns,h5["STAGES"],source,accepted)
        m.update(case=name,requested_sentences=n,claims=claims,upstream_seconds=upstream_seconds)
        stress.append(m)
        records["stress/"+name+".json"]=enc({"body":body,"source":source,"output":output,"measurement":m})
        show("STRESS",m)
      for noun in ("child","robot"):
        body=f"The {noun} requires supervision. The notice is blue. If the {noun} lacks supervision, the attendant remains nearby."
        source,seconds=native("s05_r5_parity_"+noun,"Supervision requirements",body)
        output,_=timed_chain(ns,h5["STAGES"],source)
        units={u["logical_claim_unit_id"]:u for u in output["logical_claim_units"]}
        pairs=[]
        for p in output["non_adjacent_pair_evaluations"]:
          a=units[p["source_logical_claim_unit_id"]]; b=units[p["target_logical_claim_unit_id"]]
          if "requires supervision" in a["text"].lower() and "lacks supervision" in b["text"].lower():
            pairs.append(p)
        row={"case":noun,"claims":len(units),"target_pair_count":len(pairs),"target_pairs":pairs,"upstream_seconds":seconds}
        probes.append(row)
        records["parity/"+noun+".json"]=enc({"body":body,"source":source,"output":output,"observation":row})
        print("PARITY | "+noun+" | "+str([(p["shared_substantive_terms"],p["relation_detected"]) for p in pairs]),flush=True)
      need(len(replays)==64 and len(measures)==4 and len(stress)==4 and len(probes)==2,"Evidence coverage")
      # Record rather than certify arbitrary resource thresholds or semantics.
      comparable=all(len(q["target_pairs"])==1 and q["target_pairs"][0]["structurally_strong"] and q["target_pairs"][0]["target_initial_condition"] for q in probes)
      parity_status=("MATCH" if probes[0]["target_pairs"][0]["relation_detected"]==probes[1]["target_pairs"][0]["relation_detected"] else "DIFFERENTIAL_REVIEW") if comparable else "PROBE_EVIDENCE_REVIEW"
      print("NICHE PARITY:",parity_status,flush=True)
      report={"status":"S05_R5_RESOURCE_AND_NICHE_PARITY_BASELINE_RECORDED","r3_sha256":fixed[r3path],"r4_sha256":fixed[r4path],"s05_candidate_sha256":sha(raw),"s06_candidate_sha256":sha(rel),"replays":replays,"actual_measurements":measures,"stress_measurements":stress,"parity_observations":probes,"parity_status":parity_status,"source_filter_niche_terms":["baby","babies","child","children"],"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO"}
    verify()
    path=HOME/("S05_R5_RESOURCE_AND_NICHE_PARITY_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    records["report.json"]=enc(report)
    with zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED) as z:
      for k,v in records.items():z.writestr(k,v)
    with zipfile.ZipFile(path) as z:
      need(z.testzip() is None and set(z.namelist())==set(records),"ZIP integrity")
      for k,v in records.items():need(z.read(k)==v,"ZIP readback")
    verify()
    print("STATUS:",report["status"])
    print("REPLAY: 64/64 | ACTUAL: 4/4 | STRESS: 4/4 | NICHE PARITY PROBES: 2/2")
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",path)
    print("EVIDENCE SHA256:",sha(path.read_bytes()))
    return 0

if __name__=="__main__":sys.exit(main())

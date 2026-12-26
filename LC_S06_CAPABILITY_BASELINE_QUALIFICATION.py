"""S06 baseline: 64 approved S05 evidence cases, no source changes or activation."""
import hashlib,json,runpy,sys,zipfile,traceback,time,gzip,tracemalloc
from pathlib import Path
from datetime import datetime
from contextlib import ExitStack
ROOT=Path.cwd().resolve(); HOME=Path.home().resolve()
R7="S05_R7_PERMANENT_INTEGRATION_CERTIFICATION_20261224_144127_197183.json"
R7_HASH="49c13f8e49970e80f7d9848e704b3ce07c0165d707867f9cbe9358dc1adad0ea"
E7="S05_R7_INSTALLED_REGRESSION_EVIDENCE_20261224_144127_197183.zip"
E7_HASH="0eaeac29ae48d1626b8a9785844804bc01bf44dcbef0561ca7ce68775b02ba5d"
S01="S01_R1_CANDIDATE_EVIDENCE_20261222_110126_815598.zip"
S01_HASH="e2a297ea25277a717e0bc0fe29db37d51d8df09805c43c3f1f208549c4e96356"
S01_REPORT="S01_R2_PERMANENT_INTEGRATION_CERTIFICATION_20261222_111100_486501.json"
S01_REPORT_HASH="fd3ea3e7b1599b7ed86ca55151a3bd61b5775519204b4e3c56f23d921d912301"
HELPER="LC_S05_R7_PERMANENT_INTEGRATION_CERTIFICATION.py"
HELPER_HASH="666d8a42a8c33a7bc4acec631f14574b567819d703697ab5c957566bc513acb7"
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def replay(report,z7,z1,z3,z2,z03,h4,ns,archive):
    results=[];hashes={}
    approved={r["case"]:r for r in report["runs"]}
    native={r["case"]:r for r in report["s06_native_full_chains"]}
    cases=[r["case"] for r in report["runs"] if r["case"].startswith(("r1_replay/","r2_replay/","fresh_native/"))]
    need(len(cases)==64 and len(set(cases))==64 and len(native)==30,"Case coverage")
    for name in cases:
        payload=z7.read("outputs/"+name)
        need(sha(payload)==approved[name]["output_sha256"],"Certified S05 output mismatch "+name)
        logic=json.loads(payload)
        group,case=name.split("/",1)
        if group=="r2_replay":entity=json.loads(z2.read("fixtures/"+case))["entity"]
        elif group=="fresh_native":entity=json.loads(z3.read("native_inputs/"+case))["entity"]
        elif case.endswith("/native.json"):entity=json.loads(z03.read("native/"+case.split("/")[0]+".json"))["entity"]
        else:entity=json.loads(z1.read(case))["output"]
        before=enc([logic,entity])
        row={"case":name,"logical_claims":logic["logical_claim_unit_count"]}
        evidence={"logical":logic,"entity":entity}
        try:
            start=time.perf_counter()
            stages=h4["pipeline"](ns,logic,entity)
            elapsed=time.perf_counter()-start
            final=stages[-1]
            need(enc([logic,entity])==before,"Upstream mutation")
            need(final["relational_certification_summary"]["certification_passed"] is True,"Native certification")
            if name in native:need(sha(enc(final))==native[name]["final_sha256"],"Prior native result changed")
            units=final["relational_claim_units"]
            source={u["logical_claim_unit_id"]:u for u in logic["logical_claim_units"]}
            identities=[u["upstream_logical_claim_unit_id"] for u in units]
            mismatches=[];span_findings=[]
            for u in units:
                k=u["upstream_logical_claim_unit_id"];orig=source.get(k,{})
                if any(u.get(f)!=orig.get(f) for f in ("text","article_id","section_id","sentence_id","statement_evidence_id")):mismatches.append(k)
                if any(u.get(f)!=orig.get(f) for f in ("article_start_char","article_end_char")):span_findings.append(k)
            inventory_ok=len(identities)==len(set(identities)) and set(identities)==set(source)
            summary=final["article_relational_summary"]; relations=final["consolidated_relations"]
            row.update(status="OBSERVED",native_certified=True,prior_native_match=name in native,claim_inventory_preserved=inventory_ok,claim_identity_or_text_mismatches=mismatches,claim_spans_missing_or_changed=span_findings,relation_candidates=len(final["relational_candidates"]),consolidated_relations=len(relations),validated_relations=summary["validated_relation_count"],build_seconds=elapsed,next_stage=final["next_stage"])
            evidence["output"]=final
            if name.startswith("r1_replay/uucd_") and case.endswith("original_vocabulary.json"):
                raw=enc(final); compressed=gzip.compress(raw,mtime=0); need(gzip.decompress(compressed)==raw,"Compression roundtrip")
                tracemalloc.start()
                try: measured=h4["pipeline"](ns,logic,entity)[-1]; _,peak=tracemalloc.get_traced_memory()
                finally:tracemalloc.stop()
                need(enc(measured)==raw,"Resource replay drift")
                row["resource"]={"json_bytes":len(raw),"gzip_bytes":len(compressed),"traced_peak_bytes":peak}
            print(f"OBSERVED | {name} | claims={len(units)}/{len(source)} | spans_missing_or_changed={len(span_findings)} | candidates={row['relation_candidates']} | consolidated={len(relations)} | validated={row['validated_relations']}",flush=True)
        except Exception as ex:
            row.update(status="EXECUTION_REVIEW",error=repr(ex))
            evidence["traceback"]=traceback.format_exc()
            print("REVIEW |",name,repr(ex),flush=True)
        need(enc([logic,entity])==before,"Upstream evidence mutated: "+name)
        evidence["observation"]=row; results.append(row)
        member="cases/"+name; data=enc(evidence); hashes[member]=sha(data);archive.writestr(member,data)
    return results,hashes
def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={HOME/R7:R7_HASH,HOME/E7:E7_HASH,HOME/S01:S01_HASH,HOME/S01_REPORT:S01_REPORT_HASH,ROOT/HELPER:HELPER_HASH}
    def verify_fixed():
        for p,h in fixed.items():pin(p,h)
    verify_fixed()
    report=json.loads(pin(HOME/R7,R7_HASH));s01=json.loads(pin(HOME/S01_REPORT,S01_REPORT_HASH))
    need(report["status"]=="S05_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and report["installed"] and not report["errors"] and report["protected_inputs_preserved"] and report["s06_zero_claim_compatibility_certified"] and not report["s06_full_semantic_certification"] and len(report["runs"])==70,"S05 R7 authority")
    need(s01["status"]=="S01_PERMANENT_INTEGRATION_CERTIFICATION_PASSED","S01 authority")
    h7=runpy.run_path(str(ROOT/HELPER))
    sources,verify,h6,h4=h7["prepare"](True)
    need(sources==report["installed_fingerprints"],"Exact installed inventory")
    ns=runpy.run_path(str(ROOT/h7["S06"]))
    print("PASS | exact R7, installed S01-S06, prior evidence, vocabulary and model files",flush=True)
    out=HOME/("S06_CAPABILITY_BASELINE_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with ExitStack() as stack:
        z7,z1,z3,z2,z03=[stack.enter_context(zipfile.ZipFile(HOME/n)) for n in (E7,S01,h6["R3"],h4["R2"],h4["S03"])]
        archive=stack.enter_context(zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED))
        rows,hashes=replay(report,z7,z1,z3,z2,z03,h4,ns,archive)
        verify();verify_fixed()
        summary={"status":"S06_CAPABILITY_BASELINE_RECORDED","s05_r7_report_sha256":R7_HASH,"s05_r7_evidence_sha256":E7_HASH,"installed_fingerprints":sources,"results":rows,"fixture_evidence_hashes":hashes,"protected_inputs_preserved":True,"application_patches":0,"semantic_certification_granted":False,"production_activation":"NO-GO"}
        archive.writestr("report.json",enc(summary))
    with zipfile.ZipFile(out) as z:
        need(z.testzip() is None and z.read("report.json")==enc(summary),"ZIP integrity")
        need(set(z.namelist())==set(hashes)|{"report.json"},"ZIP inventory")
        for k,v in hashes.items():need(sha(z.read(k))==v,"ZIP readback "+k)
    verify();verify_fixed()
    print("STATUS:",summary["status"])
    print("ATTEMPTED: 64/64 | OBSERVED:",sum(r["status"]=="OBSERVED" for r in rows),"| EXECUTION REVIEWS:",sum(r["status"]!="OBSERVED" for r in rows))
    print("CLAIM SPAN FINDINGS:",sum(len(r.get("claim_spans_missing_or_changed",[])) for r in rows))
    print("FRESH SEMANTIC PROBES AND S07 HANDOFF: PENDING")
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",out,"\nEVIDENCE SHA256:",sha(out.read_bytes()))
    return 0
if __name__=="__main__":sys.exit(main())

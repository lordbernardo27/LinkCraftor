"""Read-only bounded S02 resource baseline using pinned R2 authority.
The synthetic stress records are isolated contract fixtures, not canonically ingested articles.
No application changes, production jobs or Semantic Memory writes.
"""
import gc
import hashlib
import json
import runpy
import sys
import time
import tracemalloc
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path.cwd().resolve()
HOME = Path.home()
TARGET = "backend/server/semantic_intelligence/phrase_neighborhood_intelligence_v1.py"
TARGET_HASH = "97bacd62ae50b2f7337fc142a54dcf2b3dc6631207c284c31fc8ff8cf35b01f7"
S02_REPORT = "S02_R2_PERMANENT_INTEGRATION_CERTIFICATION_20261222_220426_538071.json"
S02_HASH = "bac45aeef3f81aa299106d52428bb727dcfc05b546364e06e91218ba0abb253f"
S02_ZIP = "S02_R2_INSTALLED_REGRESSION_EVIDENCE_20261222_220426_538071.zip"
S02_ZIP_HASH = "8ef4c92a2cda93c56cc2d78f2cc18941821fda463868c813f521ee65faa70f37"
S01_REPORT = "S01_R2_PERMANENT_INTEGRATION_CERTIFICATION_20261222_111100_486501.json"
S01_HASH = "fd3ea3e7b1599b7ed86ca55151a3bd61b5775519204b4e3c56f23d921d912301"
S01_ZIP = "S01_R2_INSTALLED_REGRESSION_EVIDENCE_20261222_111100_486501.zip"
S01_ZIP_HASH = "ca5a877510531bd9533d04e3d19b71fe7e5ee86049ca77b3b879fc446c7ff381"

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def enc(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False).encode()

def say(message):
    print(message, flush=True)

def pin(path, expected):
    need(path.is_file() and not path.is_symlink(), f"Missing regular file: {path}")
    data = path.read_bytes()
    need(sha(data) == expected, f"Fingerprint mismatch: {path}")
    return data

def make_fixture(template, n, per_paragraph, repeats):
    # Each synthetic mention occupies a real, nonoverlapping span in an isolated body.
    # Only the S02-consumed interface is synthesized; no reader/S01 certification claimed.
    objects = []
    cursor = 0
    body_parts = []
    for group in range(0, n, per_paragraph):
        block = f"stress_block_{group}"
        para = f"stress_paragraph_{group}"
        section = f"stress_section_{group}"
        for i in range(group, min(group + per_paragraph, n)):
            label = f"concept_{i:04d}"
            objects.append({
                "canonical_text": label, "semantic_kind": "concept",
                "semantic_identity_key": ["concept", label, None],
                "mention_count": repeats, "evidence": []
            })
        for _ in range(repeats):
            for i in range(group, min(group + per_paragraph, n)):
                label = objects[i]["canonical_text"]
                objects[i]["evidence"].append({
                    "article_start_char": cursor,
                    "article_end_char": cursor + len(label),
                    "mention_text": label, "source_kind": "CANONICAL_BODY",
                    "block_id": block, "section_id": section, "paragraph_id": para
                })
                body_parts.append(label + ' ')
                cursor += len(label) + 1
        body_parts.append('\n')
        cursor += 1
    tag = f"S02_STRESS_{n}_{per_paragraph}_{repeats}"
    body = ''.join(body_parts)
    need(len(body) == cursor, 'Synthetic body length mismatch')
    for obj in objects:
        for e in obj['evidence']:
            need(body[e['article_start_char']:e['article_end_char']]==e['mention_text'], 'Synthetic span mismatch')
    result = {k: template[k] for k in (
        "schema_version", "status", "phase", "next_stage",
        "processing_boundaries", "persistence_policy"
    )}
    result.update({
        "workspace_id": "ISOLATED_S02_STRESS", "document_id": tag,
        "source_type": "synthetic_contract_fixture", "source_id": tag,
        "article_id": tag, "body_ref": "ISOLATED_ONLY/" + tag,
        "content_hash": sha(body.encode()), "title": tag,
        "final_primary_topic": None, "semantic_objects": objects[:60],
        "complete_semantic_objects": objects,
        "semantic_object_count": min(n, 60), "eligible_object_count": n,
        "truncated_object_count": max(0, n-60)
    })
    return result

def validate_stress(out, n, per_paragraph, repeats):
    expected = sum(k*(k-1)//2 for k in
                   (min(per_paragraph, n-i) for i in range(0,n,per_paragraph)))
    rows = out["neighborhoods"]
    need(out["semantic_object_count"] == n and len(rows) == expected
         and out["neighborhood_count"] == expected
         and out["eligible_neighborhood_count"] == expected
         and out["truncated_neighborhood_count"] == 0
         and rows == out["complete_neighborhoods"], "Stress inventory mismatch")
    seen = set()
    ids = set()
    links = set()
    for r in rows:
        a = int(r["left_canonical_text"].split("_")[-1])
        b = int(r["right_canonical_text"].split("_")[-1])
        need(0 <= a < b < n and a//per_paragraph == b//per_paragraph,
             "Cross-paragraph or invalid synthetic pair")
        need((a,b) not in seen and r["neighborhood_id"] not in ids,
             "Duplicated synthetic pair")
        seen.add((a,b)); ids.add(r["neighborhood_id"])
        links.add((a,b,r["neighborhood_id"])); links.add((b,a,r["neighborhood_id"]))
        k = min(per_paragraph, n - (a//per_paragraph)*per_paragraph)
        stride = len(f"concept_{a:04d}")+1
        distance = (b-a)*stride
        if repeats > 1:
            distance = min(distance, (k-(b-a))*stride)
        p = r["paragraph_evidence"]
        need(len(p)==1 and r["minimum_char_distance"]==distance
             and p[0]["minimum_char_distance"]==distance
             and abs(p[0]["left_occurrence"]["article_start_char"]-
                     p[0]["right_occurrence"]["article_start_char"])==distance,
             "Incorrect nearest occurrence")
        need(r["relationship_semantics_inferred"] is False, "Unexpected inference")
    actual = set()
    need(len(out["object_neighborhoods"])==n, "Missing object profiles")
    for obj in out["object_neighborhoods"]:
        a = int(obj["canonical_text"].split("_")[-1])
        need(len(obj["neighbors"])==obj["neighbor_count"], "Invalid adjacency count")
        for neighbor in obj["neighbors"]:
            b = int(neighbor["neighbor"].split("_")[-1])
            actual.add((a,b,neighbor["neighborhood_id"]))
    need(actual==links, "Incomplete/asymmetric adjacency")

def measure(run, source, label, accepted=None, stress=None):
    before = sha(enc(source))
    gc.collect()
    t = time.perf_counter()
    out = run(source)
    build = time.perf_counter()-t
    t = time.perf_counter()
    raw = enc(out)
    serialize = time.perf_counter()-t
    digest = sha(raw)
    size = len(raw)
    if accepted is not None:
        need(raw==accepted, f"Certified R2 graph drift: {label}")
    if stress:
        validate_stress(out,*stress)
    # Quantify redundant complete-inventory serialization without modifying the contract.
    duplicate_bytes = len(enc(out["complete_neighborhoods"]))
    count = out["neighborhood_count"]
    del raw, out
    gc.collect()
    # A separate run avoids mixing tracing overhead with reported wall-clock time.
    tracemalloc.start()
    try:
        out = run(source)
        _, build_peak = tracemalloc.get_traced_memory()
        raw = enc(out)
        _, total_peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    need(sha(raw)==digest and sha(enc(source))==before, "Nondeterminism or input mutation")
    del raw,out
    record = {
        "case": label, "neighborhoods": count,
        "objects": source["eligible_object_count"],
        "build_seconds": round(build,6), "serialize_seconds": round(serialize,6),
        "build_python_peak_bytes": build_peak, "build_and_serialize_python_peak_bytes": total_peak,
        "json_bytes": size, "complete_inventory_serialized_bytes": duplicate_bytes,
        "complete_inventory_share": round(duplicate_bytes/size,4), "output_sha256": digest,
        "scope": "SYNTHETIC_CONTRACT_STRESS" if stress else "CERTIFIED_ACTUAL_REPLAY"
    }
    say(f"MEASURED | {label} | pairs={count} | build={build:.3f}s | JSON={size/1048576:.2f} MiB | traced_peak={total_peak/1048576:.2f} MiB")
    return record

def batch(run, source, expected_hash, count):
    gc.collect()
    before=sha(enc(source)); t=time.perf_counter()
    total=0
    for _ in range(count):
        out=run(source); raw=enc(out)
        need(sha(raw)==expected_hash,"Batch output drift")
        total+=len(raw)
        del out,raw
    elapsed=time.perf_counter()-t
    need(sha(enc(source))==before,"Batch input mutation")
    say(f"MEASURED | sequential batch {count} | {elapsed:.3f}s | {total/1048576:.2f} MiB cumulative JSON")
    return {"documents_replayed":count,"elapsed_seconds":round(elapsed,6),
            "cumulative_json_bytes":total,"articles_per_second":round(count/elapsed,3),
            "scope":"SEQUENTIAL_REPEATED_LARGEST_ACTUAL_CASE_NOT_CONCURRENT"}

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve()
         and sys.dont_write_bytecode, "Use exact project Python with -B")
    cert=json.loads(pin(HOME/S02_REPORT,S02_HASH))
    prior=json.loads(pin(HOME/S01_REPORT,S01_HASH))
    need(cert["status"]=="S02_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and
         cert["total_runs"]==36 and cert["negative_and_selection_controls"]==7 and
         cert["protected_inputs_preserved"] and not cert["errors"] and
         prior["status"]=="S01_PERMANENT_INTEGRATION_CERTIFICATION_PASSED",
         "Certification authority")
    fixed={ROOT/p:h for p,h in cert["installed_fingerprints"].items()}
    fixed.update({HOME/S02_REPORT:S02_HASH,HOME/S01_REPORT:S01_HASH,
                  HOME/S02_ZIP:S02_ZIP_HASH,HOME/S01_ZIP:S01_ZIP_HASH})
    need(fixed[ROOT/TARGET]==TARGET_HASH,"Installed S02 authority")
    for p,h in fixed.items(): pin(p,h)
    mod=runpy.run_path(str(ROOT/TARGET))
    run=mod["run_phrase_neighborhood_intelligence_v1"]
    say("PASS | Exact installed S02 and previous evidence verified")
    actual=[]; stress=[]; batches=[]; positive=0; rejected=0; largest=None
    with zipfile.ZipFile(HOME/S01_ZIP) as a, zipfile.ZipFile(HOME/S02_ZIP) as b:
        need(a.testzip() is None and b.testzip() is None,"Archive integrity")
        for r in cert["runs"]:
            case,mode=r["case"],r["mode"]
            name=f"{case}/{mode}.json"
            source=json.loads(a.read(name))["output"]
            before=sha(enc(source))
            if r["status"]=="PASS_EXPECTED_NO_HANDOFF":
                try: run(source)
                except mod["PhraseNeighborhoodIntelligenceError"]: rejected+=1
                else: raise RuntimeError("Insufficient evidence accepted")
            else:
                need(r["status"]=="PASS","Unknown certified run")
                expected=b.read(name)
                if case.startswith("uucd_") and mode=="original_vocabulary":
                    row=measure(run,source,case,accepted=expected);actual.append(row)
                    if largest is None or row["json_bytes"]>largest[0]:
                        largest=(row["json_bytes"],source,row["output_sha256"])
                else:
                    need(enc(run(source))==expected,f"Graph drift: {name}")
                positive+=1
            need(sha(enc(source))==before,"Input mutation")
        need(positive==34 and rejected==2 and len(actual)==4,"Incomplete R2 replay")
        say("PASS | 36/36 certified case replays")
        template=json.loads(a.read("engineering/original_vocabulary.json"))["output"]
    for n,k,r in [(50,50,1),(100,100,1),(200,200,1),(200,20,1),(40,40,20)]:
        source=make_fixture(template,n,k,r)
        stress.append(measure(run,source,f"objects={n},per_paragraph={k},repeats={r}",stress=(n,k,r)))
    for n in (5,20):
        batches.append(batch(run,largest[1],largest[2],n))
    for p,h in fixed.items(): pin(p,h)
    report={
        "status":"S02_RESOURCE_BASELINE_RECORDED",
        "functional_replay_passed":36,"stress_cases_passed":len(stress),
        "actual_profiles":actual,"stress_profiles":stress,"batch_profiles":batches,
        "python_version":sys.version,"installed_source_sha256":TARGET_HASH,
        "protected_inputs_preserved":True,"application_patches":0,
        "production_activation":"NO-GO",
        "measurement_limits":"Bounded single-process replay; tracemalloc measures Python allocations, not whole-process RSS. No throughput SLA or live concurrent workload certified.",
        "resource_decision":"REVIEW_MEASURED_COST_AND_DUPLICATE_SERIALIZATION_BEFORE_S03"
    }
    path=HOME/("S02_R3_RESOURCE_EFFICIENCY_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".json")
    with path.open("xb") as f:f.write(enc(report))
    say("\nSTATUS: "+report["status"])
    say("CERTIFIED REPLAY: 36/36 | STRESS CASES: 5/5 | SEQUENTIAL BATCHES: 2/2")
    say("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    say("REPORT: "+str(path));say("REPORT SHA256: "+sha(path.read_bytes()))

if __name__=="__main__":
    main()

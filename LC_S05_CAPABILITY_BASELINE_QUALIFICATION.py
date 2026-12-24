"""Read-only S05 capability baseline against exact S04 R4 installed evidence.
Observations, including rejected valid inputs or accepted malformed inputs, are
not certification. No application file, vocabulary, model or data store is written.
"""
import copy
import gzip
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
HOME = Path.home().resolve()
REPORT = "S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_20261224_014557_581869.json"
REPORT_HASH = "ce07a42bb3c9ef326fcbfb8adfee204ffefb4e7e4948fcfcb691dd50635f1a60"
INSTALLED = "S04_R4_INSTALLED_REGRESSION_EVIDENCE_20261224_014557_581869.zip"
INSTALLED_HASH = "20e33523a5f098869078537bd03c4b188f9f1bdf6cdbd0cd8797caeaa3004dd8"
CANDIDATE = "S04_R3_INDEXED_SCORING_CANDIDATE_EVIDENCE_20261224_014057_365856.zip"
CANDIDATE_HASH = "c3ec97b75b92beaf9cf0811aed96a2e6a8027df3142df1534c54b137b8701fc3"
S05 = "backend/server/semantic_intelligence/logical_intelligence_v1.py"
S05_HASH = "3d7e3d14ebbe98ebd1ea1600924e05483cf7c9148dc4c6bc92b60fecf622d695"
S06 = "backend/server/semantic_intelligence/relational_intelligence_v1.py"
S06_HASH = "920735205f087ba99a644f48c4d0a8a95b916846eb5ff237b71707764ead3f2d"
STAGES = (
    "validate_logical_intelligence_intake_v1",
    "build_logical_claim_units_v1",
    "interpret_discourse_signals_v1",
    "detect_adjacent_claim_relations_v1",
    "detect_non_adjacent_same_section_relations_v1",
    "map_premise_conclusion_v1",
    "map_qualification_exception_v1",
    "map_conditional_logic_v1",
    "map_support_clarification_contrast_v1",
    "construct_logical_chains_v1",
    "detect_logical_tension_candidates_v1",
    "consolidate_article_logic_v1",
    "build_final_logical_intelligence_result_v1",
    "certify_logical_intelligence_v1",
)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def enc(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False).encode()

def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def pin(path, expected):
    need(path.is_file() and not path.is_symlink(), "Missing regular file: " + str(path))
    data = path.read_bytes()
    need(sha(data) == expected, "Fingerprint mismatch: " + str(path))
    return data

def say(message):
    print(message, flush=True)

def chain(ns, source):
    """Return outcome and stage trace, including native rejections."""
    trace = []
    current = source
    for i, stage in enumerate(STAGES):
        try:
            result = ns[stage](current)
        except Exception as exc:
            return None, trace, {"stage": stage, "type": type(exc).__name__,
                                 "error": str(exc),
                                 "native_contract_rejection": isinstance(exc, ns["LogicalIntelligenceError"])}
        trace.append({"stage": stage, "status": result.get("status"),
                      "logical_claim_unit_count": result.get("logical_claim_unit_count")})
        if i != 0:  # the validator returns a receipt, not the stage input
            current = result
    return current, trace, None

def source_claims(source):
    return [c for section in source["section_evidence_units"]
            for c in section["claim_evidence"]["claim_candidates"]]

def inspect(source, output, downstream):
    claims = source_claims(source)
    logical = output.get("logical_claim_units") or []
    expected_by_id = {c["statement_evidence_id"]: c for c in claims}
    logical_ids = [c["statement_evidence_id"] for c in logical]
    missing_spans = []
    mismatches = []
    for claim in logical:
        key = claim["statement_evidence_id"]
        expected = expected_by_id.get(key)
        if expected is None:
            mismatches.append(key)
            continue
        if any(claim.get(k) != expected.get(k) for k in
               ("text", "article_id", "section_id", "sentence_id", "block_id", "paragraph_id")):
            mismatches.append(key)
        if any(claim.get(k) != expected.get(k) for k in ("article_start_char", "article_end_char")):
            missing_spans.append(key)
    try:
        receipt = downstream["validate_relational_intelligence_intake_v1"](output)
        accepted = True
        error = None
    except Exception as exc:
        accepted = False
        receipt = None
        error = {"type": type(exc).__name__, "error": str(exc)}
    return {
        "native_certified": output.get("status") == "LOGICAL_INTELLIGENCE_CERTIFIED",
        "source_claim_count": len(claims), "logical_claim_count": len(logical),
        "exact_claim_inventory": len(logical_ids) == len(expected_by_id) == len(claims)
                                 and set(logical_ids) == set(expected_by_id),
        "claim_identity_or_text_mismatch_ids": mismatches,
        "claim_absolute_span_missing_or_changed_ids": missing_spans,
        "article_identity_preserved": all(output.get(k) == source.get(k) for k in
            ("article_id", "document_id", "workspace_id", "source_id", "source_type", "content_hash")),
        "summary": output.get("final_logical_summary"),
        "boundaries": output.get("processing_boundaries"),
        "s06_intake_accepted": accepted, "s06_intake_receipt": receipt,
        "s06_intake_error": error,
    }

def controls(ns, source):
    def unit(x):
        return x["section_evidence_units"][0]
    def claim(x):
        return unit(x)["claim_evidence"]["claim_candidates"][0]
    def score(x):
        return unit(x)["evidence_strength"]["claim_scores"][0]
    mutations = {
        "wrong_claim_article_id": lambda x: claim(x).update(article_id="forged"),
        "wrong_claim_section_id": lambda x: claim(x).update(section_id="forged"),
        "altered_claim_span": lambda x: claim(x).update(article_start_char=-1),
        "altered_claim_text": lambda x: claim(x).update(text="Forged evidence."),
        "removed_claim_score": lambda x: unit(x)["evidence_strength"]["claim_scores"].pop(),
        "negative_evidence_score": lambda x: score(x).update(evidence_strength_score=-1),
        "missing_section": lambda x: x["section_evidence_units"].pop(),
        "duplicate_claim": lambda x: unit(x)["claim_evidence"]["claim_candidates"].append(copy.deepcopy(claim(x))),
        "wrong_schema": lambda x: x.update(schema_version="invalid"),
        "wrong_status": lambda x: x.update(status="invalid"),
    }
    rows = []
    for name, mutate in mutations.items():
        altered = copy.deepcopy(source)
        mutate(altered)
        output, trace, error = chain(ns, altered)
        rejected = error is not None and error["native_contract_rejection"]
        rows.append({"case": name, "rejected": rejected, "trace": trace, "error": error,
                     "output_status": output.get("status") if output is not None else None})
        say("CONTROL | " + name + " | " + ("REJECTED" if rejected else "REVIEW"))
    return rows

def main():
    need(Path(sys.executable).resolve() == (ROOT / ".venv/Scripts/python.exe").resolve()
         and sys.dont_write_bytecode, "Exact project Python and -B required")
    authority_bytes = pin(HOME / REPORT, REPORT_HASH)
    authority = json.loads(authority_bytes)
    need(authority["status"] == "S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_PASSED"
         and authority["installed"] is True and authority["protected_inputs_preserved"] is True
         and authority["resource_gate_passed"] is True and not authority["errors"]
         and not authority["rollback_completed"] and not authority["persistence_activated"]
         and authority["production_activation"] == "NO-GO"
         and authority["evidence_sha256"] == INSTALLED_HASH
         and authority["r3_evidence_sha256"] == CANDIDATE_HASH, "S04 R4 authority")
    need(len(authority["runs"]) == 40 and len(authority["controls"]) == 10
         and all(c["rejected"] for c in authority["controls"])
         and set(authority["upstream_exclusions"]) == {
             "insufficient/original_vocabulary.json", "insufficient/no_vocabulary.json"},
         "S04 run or exclusion inventory mismatch")
    fixed = {ROOT / k: v for k, v in authority["installed_fingerprints"].items()}
    need(fixed[ROOT / S05] == S05_HASH, "Unexpected S05 authority")
    fixed.update({ROOT / S06: S06_HASH, HOME / REPORT: REPORT_HASH,
                  HOME / INSTALLED: INSTALLED_HASH, HOME / CANDIDATE: CANDIDATE_HASH})
    def verify():
        for path, fingerprint in fixed.items():
            pin(path, fingerprint)
    verify()
    ns = runpy.run_path(str(ROOT / S05))
    downstream = runpy.run_path(str(ROOT / S06))
    say("PASS | S04 R4 authority, installed evidence and exact S05/S06 sources")
    rows = []
    defects = []
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    output_path = HOME / ("S05_CAPABILITY_BASELINE_EVIDENCE_" + stamp + ".zip")
    names = {"outputs/" + r["case"] + "/" + r["mode"] + ".json" for r in authority["runs"]}
    need(len(names) == 40, "Duplicate input cases")
    with zipfile.ZipFile(HOME / INSTALLED) as installed, \
         zipfile.ZipFile(HOME / CANDIDATE) as candidate, \
         zipfile.ZipFile(output_path, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        need(installed.testzip() is None and candidate.testzip() is None
             and len(installed.namelist()) == 40 and set(installed.namelist()) == names
             and set(candidate.namelist()) == names | {"candidate.py", "candidate_report.json"},
             "Archive inventory mismatch")
        for row in authority["runs"]:
            case, mode = row["case"], row["mode"]
            name = "outputs/" + case + "/" + mode + ".json"
            data = installed.read(name)
            need(sha(data) == row["output_sha256"] and data == candidate.read(name),
                 "S04 output authority mismatch: " + name)
            source = json.loads(data)
            before = sha(enc(source))
            archive.writestr("inputs/" + case + "/" + mode + ".json", data)
            started = time.perf_counter()
            output, trace, error = chain(ns, source)
            elapsed = time.perf_counter() - started
            need(sha(enc(source)) == before, "S05 mutated S04 input: " + name)
            entry = {"case": case, "mode": mode, "input_sha256": sha(data),
                     "source_claim_count": len(source_claims(source)),
                     "stage_trace": trace, "error": error, "build_seconds": elapsed}
            if output is None:
                defects.append({"case": case, "mode": mode, "error": error})
                say(f"REVIEW | {case} | {mode} | claims={entry['source_claim_count']} | {error['stage']} | {error['error']}")
            else:
                result = inspect(source, output, downstream)
                payload = enc(output)
                entry.update(result)
                entry["output_sha256"] = sha(payload)
                archive.writestr(name, payload)
                summary = result["summary"] or {}
                spans = len(result["claim_absolute_span_missing_or_changed_ids"])
                say(f"OBSERVED | {case} | {mode} | claims={result['logical_claim_count']}/{result['source_claim_count']} | spans_missing_or_changed={spans} | S06={'ACCEPTED' if result['s06_intake_accepted'] else 'REVIEW'}")
                if case.startswith("uucd_") and mode == "original_vocabulary":
                    tracemalloc.start()
                    measured, _, measured_error = chain(ns, source)
                    measured_payload = enc(measured) if measured is not None else None
                    _, peak = tracemalloc.get_traced_memory()
                    tracemalloc.stop()
                    need(measured_error is None and measured_payload == payload, "Measured output drift")
                    gz = gzip.compress(payload, compresslevel=6, mtime=0)
                    need(gzip.decompress(gz) == payload, "Compression roundtrip")
                    entry["resources"] = {"json_bytes": len(payload), "gzip_bytes": len(gz),
                                          "traced_build_and_serialization_peak_bytes": peak}
                    del measured, measured_payload, gz
                    say(f"RESOURCE | {case} | JSON={len(payload)/1048576:.2f} MiB | peak={peak/1048576:.2f} MiB")
            rows.append(entry)
        control_input = json.loads(installed.read("outputs/engineering/original_vocabulary.json"))
        control_rows = controls(ns, control_input)
        verify()
        completed = sum(r["error"] is None for r in rows)
        need(len(rows) == 40 and len(control_rows) == 10, "Incomplete baseline")
        report = {
            "status": "S05_CAPABILITY_BASELINE_RECORDED",
            "scope": "Exact 40 S04 installed output replays and ten integrity controls; not independent logical capability certification. Fresh logical semantic probes pending.",
            "s04_authority_sha256": REPORT_HASH, "s04_installed_evidence_sha256": INSTALLED_HASH,
            "s05_source_sha256": S05_HASH, "s06_source_sha256": S06_HASH,
            "runs": rows, "completed": completed, "observed_execution_defects": defects,
            "controls": control_rows, "upstream_exclusions": authority["upstream_exclusions"],
            "protected_inputs_preserved": True, "application_patches": 0,
            "production_activation": "NO-GO",
        }
        archive.writestr("baseline_report.json", enc(report))
        archive.writestr("authority/" + REPORT, authority_bytes)
        archive.writestr("source/" + S05, pin(ROOT / S05, S05_HASH))
        archive.writestr("source/" + S06, pin(ROOT / S06, S06_HASH))
    with zipfile.ZipFile(output_path) as archive:
        need(archive.testzip() is None and json.loads(archive.read("baseline_report.json")) == report,
             "Evidence archive readback failed")
        for row in rows:
            if row["error"] is None:
                name = "outputs/" + row["case"] + "/" + row["mode"] + ".json"
                need(sha(archive.read(name)) == row["output_sha256"], "Output readback mismatch")
    verify()
    say("STATUS: " + report["status"])
    say(f"ATTEMPTED: {len(rows)}/40 | COMPLETED: {completed} | EXECUTION FINDINGS: {len(defects)}")
    say(f"CONTROLS REJECTED: {sum(c['rejected'] for c in control_rows)}/10 | UPSTREAM EXCLUSIONS: 2")
    say("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    say("EVIDENCE: " + str(output_path))
    say("EVIDENCE SHA256: " + sha(output_path.read_bytes()))
    return 0

if __name__ == "__main__":
    sys.exit(main())

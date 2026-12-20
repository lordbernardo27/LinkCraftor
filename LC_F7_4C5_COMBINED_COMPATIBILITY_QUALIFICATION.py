"""F7.4C5: combined, isolated compatibility gate. No application writes."""
import copy
import hashlib
import json
import sys
import traceback
import types
from datetime import datetime
from pathlib import Path

BASE = "backend/server/semantic_intelligence/"
PKG = BASE.rstrip("/").replace("/", ".")
PRODUCER = BASE + "article_linguistic_evidence_v2.py"
ENTITY = BASE + "entity_concept_intelligence_v1.py"
READER = BASE + "semantic_intelligence_runtime_reader_v1.py"
NATIVE = BASE + "contextual_topic_reader_v1.py"
REPORTS = {
    "C3": ("F7_4C3_INTELLIGENCE_INPUT_REQUIREMENTS_20261218_162446_123564.json", "bb747127620119561d32a30b199af7a05c116fc5386c1467fdf70ef7db117e69"),
    "C2": ("F7_4C2B_DYNAMIC_CONSUMER_COMPATIBILITY_20261218_155148_743603.json", "20e446aefbc6434af5b51a86b66078771fbdbaeaa467a57a62c0fff7e294be6c"),
    "F6": ("F6_6_FINAL_INTEGRATION_QUALIFICATION_20261218_145721_973511.json", "cf5a01c8eb8bef33778cfbbb5766d0ac9b784be7ba109438e368e271245acb93"),
    "C4": ("F7_4C4_EVIDENCE_CONTRACT_QUALIFICATION_20261218_170144_667160.json", "4b0eb3de8fde7b4e1c5935730b560a27b1c848d28749b4ae6ecdc82c73eef512"),
}
EXPECTED = {
    PRODUCER: "1d47bc6146166b2f5d2335a1c74fe141199a2682b84c5d2a0d1b48af1ec21639",
    ENTITY: "b15a0096d07d06a91168abe7eedbc0527585bc383763eeacb66dd16e360ec43e",
    READER: "6d271fe970539e5e698eed3f9cbf69235e8905267c7025e39955b4648085aaa7",
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def isolated_packages():
    # Namespace containers only; no application startup or mocked functions.
    for name in ("backend", "backend.server", PKG):
        if name in sys.modules:
            raise RuntimeError("Unexpected preloaded application package: " + name)
        module = types.ModuleType(name)
        module.__path__ = []
        module.__package__ = name
        sys.modules[name] = module
        if "." in name:
            parent, child = name.rsplit(".", 1)
            setattr(sys.modules[parent], child, module)

def load_module(root, relative, data, alias=None):
    short = alias or Path(relative).stem
    name = PKG + "." + short
    module = types.ModuleType(name)
    # Preserve the intended installed module's read-only vocabulary resolution.
    module.__file__ = str(root / relative)
    module.__package__ = PKG
    sys.modules[name] = module
    setattr(sys.modules[PKG], short, module)
    exec(compile(data, str(root / relative), "exec"), module.__dict__)
    return module

def main():
    root, home = Path.cwd().resolve(), Path.home()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    report_path = home / ("F7_4C5_COMBINED_COMPATIBILITY_QUALIFICATION_" + stamp + ".json")
    checks, errors, results, protected, absent = [], [], [], {}, []
    candidates = {}
    def check(label, ok):
        checks.append({"name": label, "passed": bool(ok)})
        print(("PASS" if ok else "FAIL") + " | " + label, flush=True)
        if not ok:
            raise RuntimeError(label)
    def read(path, expected):
        data = path.read_bytes()
        check("Exact fingerprint: " + path.name, sha(data) == expected)
        protected[path] = expected
        return data
    def load(path, expected):
        return json.loads(read(path, expected).decode("utf-8-sig"))
    def preservation():
        return all(p.is_file() and sha(p.read_bytes()) == h for p, h in protected.items()) and all(not p.exists() for p in absent)
    try:
        check("Exact virtual environment", Path(sys.executable).resolve() == (root / ".venv/Scripts/python.exe").resolve())
        reports = {k: load(home / n, h) for k, (n, h) in REPORTS.items()}
        c3,c2,f6,c4 = (reports[k] for k in ("C3","C2","F6","C4"))
        check("C3 accepted", c3["source_capture_complete"] is True and c3["successful_assertions"] == 52)
        check("C2B accepted", c2["tested_consumer_chain_qualified"] is True and c2["successful_assertions"] == 66)
        check("F6.6 accepted", f6["isolated_integration_certified"] is True and f6["successful_assertions"] == 104)
        check("C4 accepted", c4["status"] == "F7_4C4_EVIDENCE_CONTRACT_QUALIFICATION_PASSED" and c4["successful_assertions"] == 97 and c4["failed_assertions"] == 0 and c4["errors"] == [])
        current = {item["path"]: read(root / item["path"], item["sha256"]) for item in c3["complete_intelligence_source_evidence"]}
        check("Exact C4 three-component inventory", set(c4["candidate_files"]) == set(EXPECTED))
        staged = {}
        for rel, expected in EXPECTED.items():
            spec = c4["candidate_files"][rel]
            check("Reconstructed C4 authority: " + rel, spec["candidate_sha256"] == expected and spec["original_sha256"] == f6["candidate_files"][rel]["original_sha256"])
            staged[rel] = read(Path(spec["candidate_path"]), expected)
            compile(staged[rel], rel, "exec")
            if spec["original_sha256"] is None:
                check("Producer still uninstalled", not (root / rel).exists())
                absent.append(root / rel)
            else:
                read(root / rel, spec["original_sha256"])
            candidates[rel] = spec
        old_spec = f6["candidate_files"][ENTITY]
        old_bytes = read(Path(old_spec["candidate_path"]), old_spec["candidate_sha256"])
        handoff = load(Path(f6["native_handoff_evidence_path"]), f6["native_handoff_evidence_sha256"])
        check("Exact two native handoffs", handoff["schema"] == "f6_6_native_handoff_evidence_v1" and len(handoff["articles"]) == 2 and {a["name"] for a in handoff["articles"]} == {"CANONICAL_12","CANONICAL_13"})
        isolated_packages()
        native = load_module(root, NATIVE, current[NATIVE])
        producer = load_module(root, PRODUCER, staged[PRODUCER])
        old = load_module(root, ENTITY, old_bytes, "_f6_baseline_entity")
        entity = load_module(root, ENTITY, staged[ENTITY])
        def existing(name):
            rel = BASE + name + ".py"
            return load_module(root, rel, current[rel])
        phrase = existing("phrase_neighborhood_intelligence_v1")
        topic = existing("topic_intent_intelligence_v1")
        section = existing("section_evidence_intelligence_v1")
        consolidation = existing("article_semantic_consolidation_v1")
        check("Full producer and consumer modules loaded from verified bytes", producer.native is native and callable(producer.build_article_linguistic_evidence_v2) and callable(entity.run_entity_concept_intelligence_v1))
        vocab_files = sorted(entity.SEMANTIC_VOCAB_ROOT.glob("*.json"))
        vocab_hashes = {p: sha(p.read_bytes()) for p in vocab_files}
        protected.update(vocab_hashes)
        check("Baseline and candidate use identical vocabulary path", old.SEMANTIC_VOCAB_ROOT == entity.SEMANTIC_VOCAB_ROOT)
        architecture = consolidation.get_article_semantic_consolidation_architecture_v1()
        contracts = consolidation._ARTICLE_SEMANTIC_UPSTREAM_RESULT_CONTRACTS
        check("Consolidation registry retains all fifteen upstream stages", len(contracts) == 15 and len(architecture["upstream_phase_order"]) == 15)
        for row in handoff["articles"]:
            name = row["name"]
            print("\nARTICLE:", name, flush=True)
            reader = copy.deepcopy(row["reader_output"])
            before = copy.deepcopy(reader)
            try:
                def article_check(label, ok):
                    check(name + " | " + label, ok)
                model = reader["semantic_reading_model"]
                ev = reader["article_linguistic_evidence"]
                article_check("Shared validator accepts exact native evidence unchanged", producer.validate_article_linguistic_evidence_v2(title=model["article"]["title"], semantic_reading_model=model, evidence=ev) is ev)
                article_check("Corrected intake matches F6.6 evidence", entity.validate_entity_concept_intake_v1(reader) == row["intake_output"])
                baseline = old.run_entity_concept_intelligence_v1(reader)
                # Share the real already-loaded model, not a mock or replacement.
                entity._SPACY_MODEL = old._SPACY_MODEL
                e = entity.run_entity_concept_intelligence_v1(reader)
                article_check("Full entity output identical before/after guard", e == baseline)
                p = phrase.run_phrase_neighborhood_intelligence_v1(e)
                t = topic.run_topic_intent_intelligence_v1(p, reader)
                s = section.build_section_evidence_units_v1(t,p,e,reader)
                s = section.map_structural_evidence_v1(s,reader)
                s = section.attach_entity_concept_evidence_v1(s,e)
                s = section.attach_phrase_neighborhood_evidence_v1(s,p)
                s = section.attach_topic_intent_evidence_v1(s,t)
                s = section.extract_statement_claim_evidence_v1(s,reader)
                s = section.score_evidence_strength_v1(s)
                s = section.measure_evidence_coverage_v1(s)
                s = section.flag_contradiction_insufficient_evidence_v1(s)
                s = section.build_final_section_evidence_result_v1(s)
                foundation = {"semantic_runtime_reader": reader, "entity_concept_intelligence": e, "phrase_neighborhood_intelligence": p, "topic_intent_intelligence": t, "section_evidence_intelligence": s}
                for layer, result in foundation.items():
                    contract = contracts[layer]
                    article_check(layer + " consolidation metadata", all(result.get(k) == contract[k] for k in ("schema_version","phase","status","next_stage")) and all(contract[k] is None or result.get(k) == contract[k] for k in ("patch","persistence_policy")))
                    if layer != "semantic_runtime_reader":
                        article_check(layer + " article identity", all(result.get(k) == row["intake_output"].get(k) for k in ("workspace_id","document_id","source_type","source_id","content_hash","body_ref","article_id")))
                for label, field in (("missing expressions","qualified_expression_evidence"),("missing dependencies","grammatical_relationship_evidence")):
                    modified = copy.deepcopy(reader)
                    modified["article_linguistic_evidence"][field].clear()
                    try:
                        entity.run_entity_concept_intelligence_v1(modified)
                    except entity.EntityConceptIntelligenceError as exc:
                        article_check("Full entrypoint rejects " + label, "Reader evidence contract:" in str(exc))
                    else:
                        article_check("Full entrypoint rejects " + label, False)
                modified = copy.deepcopy(reader)
                modified["article_linguistic_evidence"]["linguistic_units"][0]["tokens"][0]["text"] += " invented"
                try:
                    entity.run_entity_concept_intelligence_v1(modified)
                except entity.EntityConceptIntelligenceError as exc:
                    article_check("Full entrypoint rejects altered token", "Reader evidence contract:" in str(exc))
                else:
                    article_check("Full entrypoint rejects altered token", False)
                article_check("Native reader output unchanged", reader == before)
                results.append({"name": name, "foundation_contracts": list(foundation), "section_result_status": s["status"], "entity_output_unchanged": True, "reader_output_unchanged": True, "negative_controls": 3})
            except Exception as exc:
                errors.append({"article":name,"error":str(exc),"traceback":traceback.format_exc()})
                print("ARTICLE ERROR:",name,str(exc),flush=True)
        check("Both actual article chains complete", len(results) == 2 and not errors)
        check("All protected sources, candidates, vocabulary and reports unchanged", preservation() and sorted(entity.SEMANTIC_VOCAB_ROOT.glob("*.json")) == vocab_files)
    except Exception as exc:
        errors.append({"error":str(exc),"traceback":traceback.format_exc()})
        print("ERROR:",str(exc),flush=True)
    passed = not errors and all(c["passed"] for c in checks) and len(results) == 2 and preservation()
    report = {"status":"F7_4C5_COMBINED_COMPATIBILITY_QUALIFICATION_PASSED" if passed else "F7_4C5_COMBINED_COMPATIBILITY_REVIEW_REQUIRED",
              "successful_assertions":sum(c["passed"] for c in checks),"failed_assertions":sum(not c["passed"] for c in checks),"errors":errors,"assertions":checks,"article_results":results,"candidate_files":candidates,"protected_sources_preserved":preservation(),"reader_transformer_executions":0,"full_26_layer_runtime_certification":False,"consolidation_full_bundle_executed":False,"permanent_integration_certified":False,"application_source_patches":0,"production_jobs_submitted":0,"production_activation":"NO-GO"}
    with report_path.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,ensure_ascii=True)
    print("\nSTATUS:",report["status"],"\nPASS:",report["successful_assertions"],"FAIL:",report["failed_assertions"],"ERRORS:",len(errors))
    print("REPORT:",report_path,"\nREPORT SHA256:",sha(report_path.read_bytes()))
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    return 0 if passed else 1

if __name__ == "__main__":
    sys.exit(main())

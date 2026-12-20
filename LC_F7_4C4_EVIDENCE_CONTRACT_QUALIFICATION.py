"""F7.4C4: read-only qualification and separate candidate preparation."""
import ast
import copy
import hashlib
import json
from pathlib import Path
from datetime import datetime
import sys
import types
import traceback
from collections.abc import Mapping
from typing import Any

BASE = "backend/server/semantic_intelligence/"
PRODUCER = BASE + "article_linguistic_evidence_v2.py"
ENTITY = BASE + "entity_concept_intelligence_v1.py"
READER = BASE + "semantic_intelligence_runtime_reader_v1.py"
NATIVE = BASE + "contextual_topic_reader_v1.py"
PACKAGE = "backend.server.semantic_intelligence"
C3_NAME = "F7_4C3_INTELLIGENCE_INPUT_REQUIREMENTS_20261218_162446_123564.json"
C3_SHA = "bb747127620119561d32a30b199af7a05c116fc5386c1467fdf70ef7db117e69"
F6_NAME = "F6_6_FINAL_INTEGRATION_QUALIFICATION_20261218_145721_973511.json"
F6_SHA = "cf5a01c8eb8bef33778cfbbb5766d0ac9b784be7ba109438e368e271245acb93"
C2_NAME = "F7_4C2B_DYNAMIC_CONSUMER_COMPATIBILITY_20261218_155148_743603.json"
C2_SHA = "20e446aefbc6434af5b51a86b66078771fbdbaeaa467a57a62c0fff7e294be6c"
EXPECTED = {
    PRODUCER: "5faa0683a2b0701a1b8faf7534ca238b665cec30d930bec24019a84ada4fbce5",
    ENTITY: "27db28d3fb7b97b3ecf3bb7c8b1940b94cccdd5c1a452178e88e864c17af981b",
    READER: "6d271fe970539e5e698eed3f9cbf69235e8905267c7025e39955b4648085aaa7",
    NATIVE: "c80ce97093b242522d9a40e57a2012285c35e24e01d6acdf3e6c7e55a3e35532",
}

VALIDATOR = '''
def validate_article_linguistic_evidence_v2(
    *, title, semantic_reading_model, evidence
):
    """Validate observed source evidence without parsing or interpreting it.

    Offsets remain reading-unit-local. A canonical block or heading mapping
    identifies the source; no absolute body offset is invented.
    Returns the existing evidence object unchanged on success.
    """
    from collections.abc import Mapping

    def need(condition, reason):
        if not condition:
            raise ValueError("Reader evidence contract: " + reason)

    need(isinstance(evidence, Mapping), "invalid evidence mapping")
    need(evidence.get("schema_version") == "semantic_article_linguistic_evidence_v2"
         and evidence.get("status") == "READING_EVIDENCE_PREPARED", "schema/status")
    canonical = native.build_native_units(title, semantic_reading_model)
    for field, expected in (("reading_units", canonical["units"]),
                            ("heading_mappings", canonical["heading_mappings"]),
                            ("blank_blocks", canonical["blank_blocks"])):
        need(evidence.get(field) == expected, "canonical source " + field)

    units = {row["unit_id"]: row for row in canonical["units"]}
    parsed = evidence.get("linguistic_units")
    need(isinstance(parsed, list), "linguistic units")
    need([row.get("unit_id") for row in parsed] ==
         [row["unit_id"] for row in canonical["units"]], "unit coverage/order")

    def span(row, uid=None, text_field="surface_text"):
        need(isinstance(row, Mapping), "span mapping")
        if uid is None:
            uid = row.get("unit_id")
        need(uid in units, "unknown source unit")
        unit = units[uid]
        for field in ("region", "section_id"):
            if field in row:
                need(row[field] == unit[field], "span " + field)
        start, end = row.get("start_char"), row.get("end_char")
        text = unit["text"]
        need(type(start) is int and type(end) is int
             and 0 <= start < end <= len(text)
             and text[start:end] == row.get(text_field), "source span mismatch")
        return (uid, start, end)

    def ordered_spans(rows, uid, text_field):
        need(isinstance(rows, list), "span collection")
        cursor = 0
        text = units[uid]["text"]
        for row in rows:
            _, start, end = span(row, uid, text_field)
            need(start >= cursor and not text[cursor:start].strip(),
                 "overlapping or missing source coverage")
            cursor = end
        need(not text[cursor:].strip(), "incomplete source coverage")

    dependencies = []
    token_count = sentence_count = 0
    for row in parsed:
        uid = row["unit_id"]
        unit = units[uid]
        need(all(row.get(field) == unit[field]
                 for field in ("text", "region", "section_id")), "parsed source identity")
        tokens = row.get("tokens")
        sentences = row.get("sentences")
        ordered_spans(tokens, uid, "text")
        ordered_spans(sentences, uid, "surface_text")
        need([token.get("token_index") for token in tokens] ==
             list(range(len(tokens))), "token index coverage")
        for token in tokens:
            i, head = token["token_index"], token.get("head_index")
            need(type(head) is int and 0 <= head < len(tokens), "unknown dependency head")
            need(all(isinstance(token.get(k), str)
                     for k in ("lemma", "pos", "tag", "dependency")), "token annotation")
            if head != i:
                dependencies.append({"unit_id": uid, "dependent_token_index": i,
                                     "head_token_index": head,
                                     "observed_dependency": token["dependency"],
                                     "semantic_relationship_validated": False})
        token_count += len(tokens)
        sentence_count += len(sentences)
    need(evidence.get("grammatical_relationship_evidence") == dependencies,
         "dependency inventory mismatch")

    def collection(name):
        rows = evidence.get(name)
        need(isinstance(rows, list), "invalid collection " + name)
        for row in rows:
            span(row)
        return rows

    def grouped(name):
        groups = evidence.get(name)
        need(isinstance(groups, Mapping), "invalid groups " + name)
        count = 0
        for rows in groups.values():
            need(isinstance(rows, list), "invalid grouped collection " + name)
            for row in rows:
                span(row)
            count += len(rows)
        return count

    candidate_count = grouped("candidate_concept_evidence")
    grouped("cross_context_anchor_observations")
    grouped("named_entity_grammatical_observations")
    expressions = collection("qualified_expression_evidence")
    need(len({span(row) for row in expressions}) == len(expressions),
         "duplicate expression span")
    need(all(row.get("semantic_interpretation_completed") is False
             for row in expressions), "premature expression interpretation")
    named = collection("named_entity_observations")
    need(all(row.get("entity_identity_certified") is False for row in named),
         "premature entity certification")
    titles = evidence.get("named_title_occurrence_observations")
    need(isinstance(titles, list), "invalid title observations")
    for row in titles:
        span(row["title_evidence"])
        for field in ("body_evidence", "entity_evidence"):
            for item in row[field]:
                span(item)
        need(row.get("entity_identity_certified") is False
             and row.get("semantic_subject_certified") is False, "premature title certification")
    content = evidence.get("content_observations")
    need(isinstance(content, Mapping), "content observations")
    for field in ("imperative_sentences", "informative_sentence_observations"):
        need(isinstance(content.get(field), list), "invalid " + field)
        for row in content[field]:
            span(row)
            for item in row.get("objects", []):
                span(item, row["unit_id"])
    informative = content["informative_sentence_observations"]
    need(content.get("informative_sentence_count") == len(informative)
         and content.get("informative_body_unit_count") ==
         len({row["unit_id"] for row in informative})
         and content.get("automatic_article_rejection") is False, "content counters")
    provenance = evidence.get("evidence_provenance")
    need(isinstance(provenance, Mapping), "provenance")
    expected = {"token_count": token_count, "sentence_count": sentence_count,
                "candidate_concept_occurrences": candidate_count,
                "expression_occurrences": len(expressions),
                "named_entity_observations": len(named),
                "grammatical_dependencies": len(dependencies)}
    need(all(provenance.get(k) == v for k, v in expected.items()), "provenance counters")
    need(provenance.get("offset_scope") == "READING_UNIT_LOCAL"
         and provenance.get("absolute_canonical_offsets_certified") is False,
         "unsupported offset certification")
    handoff = evidence.get("intelligence_handoff")
    need(isinstance(handoff, Mapping)
         and handoff.get("next_stage") == "entity_and_concept_intelligence"
         and all(handoff.get(k) is False for k in (
             "semantic_understanding_completed", "semantic_relationships_validated",
             "semantic_memory_written", "downstream_execution_started")), "handoff responsibility")
    return evidence
'''

def sha(b):
    return hashlib.sha256(b).hexdigest()

def once(data, anchor, replacement):
    if data.count(anchor) != 1:
        raise ValueError("Missing or ambiguous source anchor: " + repr(anchor[:100]))
    return data.replace(anchor, replacement, 1)

def prepare(source):
    for rel, data in source.items():
        if sha(data) != EXPECTED[rel]:
            raise ValueError("Unexpected candidate fingerprint: " + rel)
    producer = source[PRODUCER]
    anchor = b'    return {\n        "schema_version":\n            "semantic_article_linguistic_evidence_v2",'
    producer = once(producer, anchor, anchor.replace(b"return {", b"result = {", 1))
    # Qualified producer ends with its output dictionary.
    if not producer.rstrip().endswith(b"    }"):
        raise ValueError("Producer return boundary changed")
    producer = producer.rstrip() + b'''
    return validate_article_linguistic_evidence_v2(
        title=title, semantic_reading_model=semantic_reading_model,
        evidence=result
    )
''' + VALIDATOR.encode("utf-8")
    entity = source[ENTITY]
    anchor = b'    article_id = article.get("article_id")\n'
    addition = b'''    # Shared, read-only provenance validation before intelligence execution.
    from backend.server.semantic_intelligence.article_linguistic_evidence_v2 import (
        validate_article_linguistic_evidence_v2,
    )
    try:
        validate_article_linguistic_evidence_v2(
            title=article.get("title"),
            semantic_reading_model=semantic_reading_model,
            evidence=reading_evidence,
        )
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise EntityConceptIntelligenceError(str(exc)) from exc

'''
    entity = once(entity, anchor, addition + anchor)
    result = {PRODUCER: producer, ENTITY: entity, READER: source[READER]}
    for rel, data in result.items():
        compile(data, rel, "exec")
    return result

def module_functions(data, filename, names, env):
    """Execute only specified definitions from exact source, never models."""
    tree = ast.parse(data, filename=filename)
    selected = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))
                and node.name in names]
    if {node.name for node in selected} != set(names):
        raise RuntimeError("Required source declarations missing: " + filename)
    tree = ast.Module(body=selected, type_ignores=[])
    exec(compile(tree, filename, "exec"), env)
    return env

def isolated_contracts(source, revised, native_bytes):
    native = types.SimpleNamespace()
    module_functions(native_bytes, NATIVE, {"build_native_units"}, native.__dict__)
    producer = types.ModuleType(PACKAGE + ".article_linguistic_evidence_v2")
    producer.native = native
    module_functions(revised[PRODUCER], PRODUCER,
                     {"validate_article_linguistic_evidence_v2"}, producer.__dict__)
    sys.modules[producer.__name__] = producer
    names = {"validate_entity_concept_intake_v1", "EntityConceptIntelligenceError"}
    old = module_functions(source[ENTITY], ENTITY, names, {"Mapping": Mapping, "Any": Any})
    new = module_functions(revised[ENTITY], ENTITY, names, {"Mapping": Mapping, "Any": Any})
    return old, new, producer

def trial(reader, old, new, producer, check):
    before = copy.deepcopy(reader)
    validate = producer.validate_article_linguistic_evidence_v2
    model = reader["semantic_reading_model"]
    evidence = reader["article_linguistic_evidence"]
    title = model["article"]["title"]
    check("Positive shared validator preserves evidence",
          validate(title=title, semantic_reading_model=model, evidence=evidence) is evidence)
    old_intake = old["validate_entity_concept_intake_v1"]
    new_intake = new["validate_entity_concept_intake_v1"]
    expected = old_intake(reader)
    check("Corrected intake preserves original result", new_intake(reader) == expected)
    mutations = []
    altered = copy.deepcopy(reader)
    e = altered["article_linguistic_evidence"]
    e["reading_units"][0]["text"] += " altered"
    e["linguistic_units"][0]["text"] += " altered"
    mutations.append(("coordinated source text alteration", altered))
    altered = copy.deepcopy(reader)
    altered["article_linguistic_evidence"]["qualified_expression_evidence"].clear()
    mutations.append(("removed expression inventory", altered))
    altered = copy.deepcopy(reader)
    altered["article_linguistic_evidence"]["grammatical_relationship_evidence"].clear()
    mutations.append(("removed dependency inventory", altered))
    altered = copy.deepcopy(reader)
    e = altered["article_linguistic_evidence"]
    e["linguistic_units"][0]["tokens"][0]["text"] += " invented"
    mutations.append(("altered token span", altered))
    altered = copy.deepcopy(reader)
    altered["article_linguistic_evidence"]["evidence_provenance"]["token_count"] += 1
    mutations.append(("false provenance counter", altered))
    for label, altered in mutations:
        old_intake(altered)
        check("Original intake weakness reproduced: " + label, True)
        try:
            new_intake(altered)
        except new["EntityConceptIntelligenceError"] as exc:
            check("Corrected intake rejected: " + label, "Reader evidence contract:" in str(exc))
        else:
            check("Corrected intake rejected: " + label, False)
    check("Original complete reader evidence unchanged", before == reader)
    return expected

def main():
    root, home = Path.cwd().resolve(), Path.home()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    report_path = home / ("F7_4C4_EVIDENCE_CONTRACT_QUALIFICATION_" + stamp + ".json")
    candidate_root = home / ("LINKCRAFTOR_F7_4C4_CANDIDATE_" + stamp)
    protected, assertions, errors, results, candidates = {}, [], [], [], {}
    def check(name, ok):
        assertions.append({"name": name, "passed": bool(ok)})
        print(("PASS" if ok else "FAIL") + " | " + name)
        if not ok:
            raise RuntimeError(name)
    def read(path, expected):
        data = path.read_bytes()
        check("Exact fingerprint: " + path.name, sha(data) == expected)
        protected[path] = expected
        return data
    def load(path, expected):
        return json.loads(read(path, expected).decode("utf-8-sig"))
    try:
        check("Exact project virtual environment", Path(sys.executable).resolve() ==
              (root / ".venv/Scripts/python.exe").resolve())
        c3 = load(home / C3_NAME, C3_SHA)
        c2 = load(home / C2_NAME, C2_SHA)
        f6 = load(home / F6_NAME, F6_SHA)
        check("C3 source authority", c3["source_capture_complete"] is True and c3["successful_assertions"] == 52)
        check("C2B accepted", c2["tested_consumer_chain_qualified"] is True and c2["successful_assertions"] == 66)
        check("F6.6 accepted", f6["isolated_integration_certified"] is True and f6["successful_assertions"] == 104)
        for item in c3["complete_intelligence_source_evidence"]:
            read(root / item["path"], item["sha256"])
        source = {}
        for rel in (PRODUCER, ENTITY, READER):
            spec = f6["candidate_files"][rel]
            check("Accepted staged fingerprint authority: " + rel, spec["candidate_sha256"] == EXPECTED[rel])
            source[rel] = read(Path(spec["candidate_path"]), EXPECTED[rel])
            if spec["original_sha256"] is None:
                check("New producer remains uninstalled", not (root / rel).exists())
            else:
                read(root / rel, spec["original_sha256"])
        native_bytes = read(root / NATIVE, EXPECTED[NATIVE])
        revised = prepare(source)
        check("Both targeted patches compile; reader bytes unchanged", revised[READER] == source[READER])
        native = load(Path(f6["native_handoff_evidence_path"]), f6["native_handoff_evidence_sha256"])
        check("Exact native handoff schema and two actual articles", native["schema"] == "f6_6_native_handoff_evidence_v1"
              and {row["name"] for row in native["articles"]} == {"CANONICAL_12", "CANONICAL_13"}
              and len(native["articles"]) == 2)
        old, new, producer = isolated_contracts(source, revised, native_bytes)
        for row in native["articles"]:
            name = row["name"]
            print("\nARTICLE:", name)
            try:
                actual = trial(row["reader_output"], old, new, producer, check)
                check(name + " | F6.6 intake result reproduced", actual == row["intake_output"])
                results.append({"name": name, "reader_evidence_preserved": True, "negative_controls": 5})
            except Exception as exc:
                errors.append({"article": name, "error": str(exc), "traceback": traceback.format_exc()})
                print("ARTICLE ERROR:", name, str(exc))
        check("Both actual articles passed", len(results) == 2 and not errors)
        check("All protected sources and reports preserved", all(p.is_file() and sha(p.read_bytes()) == v for p, v in protected.items()))
        check("Producer remains uninstalled", not (root / PRODUCER).exists())
        for rel, data in revised.items():
            path = candidate_root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as file:
                file.write(data)
            check("Staged exact candidate: " + rel, path.read_bytes() == data)
            candidates[rel] = {"candidate_path": str(path), "candidate_sha256": sha(data),
                               "original_sha256": f6["candidate_files"][rel]["original_sha256"]}
    except Exception as exc:
        errors.append({"error": str(exc), "traceback": traceback.format_exc()})
        print("ERROR:", str(exc))
    preserved = all(p.is_file() and sha(p.read_bytes()) == v for p, v in protected.items())
    passed = not errors and all(x["passed"] for x in assertions) and len(results) == 2 and len(candidates) == 3 and preserved
    report = {"status": "F7_4C4_EVIDENCE_CONTRACT_QUALIFICATION_PASSED" if passed else "F7_4C4_EVIDENCE_CONTRACT_REVIEW_REQUIRED",
              "successful_assertions": sum(x["passed"] for x in assertions),
              "failed_assertions": sum(not x["passed"] for x in assertions), "errors": errors,
              "article_results": results, "assertions": assertions, "candidate_files": candidates,
              "candidate_directory": str(candidate_root), "protected_sources_preserved": preserved,
              "complete_26_layer_runtime_certification": False, "permanent_integration_certified": False,
              "reader_transformer_executions": 0, "intelligence_executions": 0,
              "application_source_patches": 0, "production_jobs_submitted": 0, "production_activation": "NO-GO"}
    with report_path.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=True)
    print("\nSTATUS:", report["status"])
    print("PASS:", report["successful_assertions"], "FAIL:", report["failed_assertions"], "ERRORS:", len(errors))
    print("ACTUAL ARTICLES:", len(results), "STAGED COMPONENTS:", len(candidates))
    print("REPORT:", report_path, "\nREPORT SHA256:", sha(report_path.read_bytes()))
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    return 0 if passed else 1

if __name__ == "__main__":
    sys.exit(main())

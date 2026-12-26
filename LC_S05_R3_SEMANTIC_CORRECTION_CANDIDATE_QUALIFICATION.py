"""S05 R3 targeted semantic corrections; no installation.
Synthetic reader envelopes use real structural and linguistic producers.
Expected semantic outcomes are declared independently of observed results.
"""
import hashlib, json, runpy, sys, zipfile, traceback, copy
import importlib.metadata as metadata
from pathlib import Path
from datetime import datetime

ROOT=Path.cwd().resolve()
HOME=Path.home().resolve()
B="backend/server/semantic_intelligence/"
R1="S05_R1_EVIDENCE_INTEGRITY_CANDIDATE_20261224_121639_647184.zip"
R1_HASH="9e56adb740a77d22ff1d22c0ed148bf2676b8486dfd23c90fa1fc5043b11cec4"
CANDIDATE="749ae4899a88bc49f5e864e5b7375109a3b32c914c21af51897c24dbd6966ca2"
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
def say(msg):print(msg,flush=True)

# Each assertion specifies a mapping inventory and required roles/text or a
# negative expectation. No expected results are derived from S05 itself.
def has(key,fields):return {"inventory":key,"operator":"contains","fields":fields}
def empty(key):return {"inventory":key,"operator":"empty"}
def clause(key,left,a,right,b):
    return has(key,{left+".text":a,right+".text":b})
PRE="premise_conclusion_mappings"
COND="conditional_mappings"
QUAL="qualification_mappings"
EXC="exception_mappings"
INTRA="intra_claim_support_clarification_contrast_mappings"
CROSS="cross_claim_support_clarification_contrast_mappings"
TENSION="logical_tension_candidates"
CHAIN="logical_chains"
RELATIONS=(PRE,COND,QUAL,EXC,INTRA,CROSS,TENSION,CHAIN,"eligible_finalized_chain_edges")
FIXTURES=[
 ("reason_after","Equipment performance","The pump stopped because the power supply failed.",
  [clause(PRE,"premise","power supply failed","conclusion","pump stopped")],False),
 ("reason_before","Workshop testing","Because the power supply failed, the pump stopped.",
  [clause(PRE,"premise","power supply failed","conclusion","pump stopped")],False),
 ("condition_before","Network reliability","If the primary server fails, the backup server starts.",
  [clause(COND,"condition","primary server fails","consequent","backup server starts")],False),
 ("condition_after","Warehouse automation","The alarm sounds if the storage temperature rises.",
  [clause(COND,"condition","storage temperature rises","consequent","alarm sounds")],False),
 ("unless","Irrigation controls","The irrigation pump runs unless the reservoir is empty.",
  [dict(clause(COND,"condition","reservoir is empty","consequent","irrigation pump runs"),fields={"condition.text":"reservoir is empty","consequent.text":"irrigation pump runs","discourse_marker":"unless"})],False),
 ("possibility","Materials research","The coating may reduce corrosion.",
  [has(QUAL,{"qualification_kind":"EPISTEMIC_POSSIBILITY","qualified_scope":"coating may reduce corrosion"}),empty(PRE)],False),
 ("exception","Library access","All visitors need a ticket except staff members.",
  [has(EXC,{"exception_scope":"staff members"})],False),
 ("intra_contrast","Energy alternatives","Solar panels generate electricity during daylight, but batteries supply electricity at night.",
  [has(INTRA,{"relation_type":"INTRA_CLAIM_CONTRAST","left_clause.text":"solar panels generate electricity","right_clause.text":"batteries supply electricity"})],False),
 ("cross_contrast","Transport comparison","Electric trains produce no exhaust at the point of use. However, diesel trains emit exhaust.",
  [has(CROSS,{"relation_type":"CROSS_CLAIM_CONTRAST","source_claim_text":"electric trains produce no exhaust","target_claim_text":"diesel trains emit exhaust"})],False),
 ("cross_support","Crop observations","The greenhouse supports plant growth. For example, tomato plants grow inside the greenhouse.",
  [has(CROSS,{"relation_type":"CROSS_CLAIM_CLARIFICATION_EXAMPLE","source_claim_text":"greenhouse supports plant growth","target_claim_text":"tomato plants grow inside the greenhouse"})],False),
 ("cross_conclusion","Engineering report","The water tank is empty. Therefore, the pump cannot deliver water.",
  [clause(PRE,"premise","water tank is empty","conclusion","pump cannot deliver water")],False),
 ("nonadjacent","Production report","The warehouse has no spare batteries. The loading dock is painted blue. Therefore, the battery replacement cannot proceed.",
  [clause(PRE,"premise","warehouse has no spare batteries","conclusion","battery replacement cannot proceed")],False),
 ("chain","Railway operations","The signal is red. Therefore, the train must stop. Consequently, the platform arrival is delayed.",
  [has(CHAIN,{})],False),
 ("qualified_tension","Software performance","The update usually improves response time. However, the update sometimes increases response time.",
  [has(TENSION,{"source_text":"usually improves response time","target_text":"sometimes increases response time","contradiction_adjudicated":False})],False),
 ("neutral","Museum collection","The museum displays paintings. The museum owns a sculpture collection.",
  [empty(k) for k in RELATIONS],False),
 ("marker_mention","Grammar glossary","The term therefore appears in the glossary. The word because appears in the index.",
  [empty(k) for k in (PRE,COND,INTRA,CROSS,CHAIN)],False),
 ("negated_reason","Workshop inspection","The motor did not stop because the bearing failed.",
  # Ambiguous scope: do not certify a positive motor-stop conclusion.
  [{"inventory":PRE,"operator":"absent","fields":{"conclusion.text":"motor stopped"}}],False),
 ("commands","Assembly manual","Fasten the mounting bracket. Connect the signal cable. Rotate the adjustment knob.",
  [empty(k) for k in RELATIONS],True),
]

def field(row,path,units):
    if path in ("source_claim_text","target_claim_text"):
        side=path.split("_")[0]
        return units.get(row.get(side+"_logical_claim_unit_id"),{}).get("text")
    value=row
    for part in path.split("."):
        if not isinstance(value,dict):return None
        value=value.get(part)
    return value

def same(actual,expected):
    if isinstance(expected,str):return isinstance(actual,str) and expected.casefold() in actual.casefold()
    return type(actual) is type(expected) and actual==expected

def assess(output,expectations):
    units={x["logical_claim_unit_id"]:x for x in output["logical_claim_units"]}
    checks=[]
    for rule in expectations:
        rows=output.get(rule["inventory"])
        matches=[]
        valid=isinstance(rows,list)
        if valid:
            matches=[i for i,row in enumerate(rows) if all(same(field(row,k,units),v) for k,v in rule.get("fields",{}).items())]
        passed=valid and (not rows if rule["operator"]=="empty" else (not matches if rule["operator"]=="absent" else bool(matches)))
        checks.append({"expected":rule,"observed_count":len(rows) if valid else None,"matching_indices":matches,"passed":passed})
    return checks

import hashlib
def patch(data):
    def need(ok,msg):
        if not ok:raise RuntimeError(msg)
    need(hashlib.sha256(data).hexdigest()=="749ae4899a88bc49f5e864e5b7375109a3b32c914c21af51897c24dbd6966ca2","R1 bytes")
    bom=data.startswith(b'\xef\xbb\xbf');s=data.decode('utf-8-sig').replace('\r\n','\n')
    def replace(a,b):
        nonlocal s
        need(s.count(a)==1,"Anchor mismatch: "+a[:80]);s=s.replace(a,b,1)
    replace('            matched_text = match.group(1)\n\n            signal = {','''            matched_text = match.group(1)
            # A mentioned/quoted marker is an object of discussion, not a connective.
            prefix = text_value[:match.start(1)]
            suffix = text_value[match.end(1):]
            if (re.search(r"(?i)\\b(?:word|term|phrase|expression|connector|conjunction|adverb|marker|keyword|label|token)\\s+[\\\"'‘“]?$", prefix)
                    or (prefix[-1:] in ('"', "'", "‘", "“")
                        and suffix[:1] in ('"', "'", "’", "”"))):
                return
            signal = {''')
    a=s.index('def map_premise_conclusion_v1(');b=s.index('def map_qualification_exception_v1(',a)
    part=s[a:b]
    old='''    ordered_units = [
        updated_units['''
    need(part.count(old)==1,"G ordered anchor")
    insert='''    # Finalize author-signaled cross-claim conclusions, not truth or entailment.
    # For a skipped sentence, require a unique shared surface-term anchor in
    # the same paragraph/block (within four sentences); ambiguous ties abstain.
    def reference_terms(text):
        stop = {"therefore", "consequently", "however", "because", "otherwise",
                "although", "provided", "would", "could", "should", "cannot",
                "these", "those", "their", "there", "which", "while", "about",
                "after", "before", "that", "this", "with", "from", "have",
                "been", "being", "were", "will", "must", "also", "then", "into",
                "they", "them", "some", "such", "only", "more", "most",
                "very", "often", "usually", "sometimes", "likely"}
        tokens = set()
        for term in re.findall(r"[^\\W\\d_]+", text.casefold()):
            if len(term) < 4 or term in stop:
                continue
            if len(term) > 4 and term.endswith("ies"):
                term = term[:-3] + "y"
            elif len(term) > 4 and term.endswith("s") and not term.endswith(("ss", "us", "is")):
                term = term[:-1]
            tokens.add(term)
        return tokens

    by_id = {u["logical_claim_unit_id"]: u for u in source_units}
    positions = {(u["section_id"], u["sentence_global_index"]): u for u in source_units}
    final_by_relation = {}
    for relation in non_adjacent_relation_result["adjacent_relations"]:
        if relation.get("relation_type") != "RESULT_OR_CONCLUSION":
            continue
        target = by_id[relation["target_logical_claim_unit_id"]]
        adjacent = by_id[relation["source_logical_claim_unit_id"]]
        if (adjacent["section_id"] != target["section_id"]
                or target["sentence_global_index"] - adjacent["sentence_global_index"] != 1):
            continue
        signals = [v for v in target["discourse_signal_analysis"]["signals"]
                   if v["accepted"] is True and v["signal_type"] == "CONCLUSION"
                   and not target["text"][:v["start_char"]].strip()]
        if len(signals) != 1:
            continue
        signal = signals[0]
        conclusion = target["text"][signal["end_char"]:].strip(" \\t\\r\\n,;:")
        if not conclusion:
            continue
        terms = reference_terms(conclusion)
        immediate_overlap = reference_terms(adjacent["text"]) & terms
        earlier = []
        if not immediate_overlap:
            for distance in range(2, 5):
                u = positions.get((target["section_id"], target["sentence_global_index"]-distance))
                if u is None or u["paragraph_id"] != target["paragraph_id"] or u["block_id"] != target["block_id"]:
                    continue
                overlap = reference_terms(u["text"]) & terms
                if overlap:
                    earlier.append((u, overlap))
        if len(earlier) > 1:
            final_by_relation[relation["logical_relation_id"]] = {"premise_resolution_status":"AMBIGUOUS_PRIOR_REFERENCE_ABSTAINED"}
            continue
        source, overlap = earlier[0] if earlier else (adjacent, immediate_overlap)
        # A lexical overlap can identify a plausible antecedent, not a proven
        # logical dependency. Keep its resolution status explicit.
        sid, tid = source["logical_claim_unit_id"], target["logical_claim_unit_id"]
        nonlocal_reference = sid != adjacent["logical_claim_unit_id"]
        mid = "premise_conclusion_" + hashlib.sha256(
            (str(target["article_id"])+"|"+sid+"|"+tid+"|"+str(signal["start_char"])).encode("utf-8")
        ).hexdigest()[:16]
        mapping = {
            "premise_conclusion_mapping_id": mid,
            "mapping_scope": "CROSS_CLAIM_NON_ADJACENT_EXPLICIT" if nonlocal_reference else "CROSS_CLAIM_ADJACENT_EXPLICIT",
            "logical_claim_unit_id": tid, "section_id": target["section_id"],
            "sentence_id": target["sentence_id"], "sentence_global_index": target["sentence_global_index"],
            "source_logical_claim_unit_id": sid, "target_logical_claim_unit_id": tid,
            "source_sentence_global_index": source["sentence_global_index"],
            "target_sentence_global_index": target["sentence_global_index"],
            "discourse_signal_type": "CONCLUSION", "discourse_marker": signal["matched_text"],
            "mapping_pattern": "PRIOR_CLAIM_THEN_EXPLICIT_CONCLUSION_MARKER",
            "premise": {"text":source["text"],"role":"PREMISE","explicit":True},
            "conclusion":{"text":conclusion,"role":"CONCLUSION","explicit":True},
            "mapping_confidence":0.75 if nonlocal_reference else 0.95,
            "premise_conclusion_roles_finalized":not nonlocal_reference, "cross_claim_role_assignment":True,
            "antecedent_resolution_status":"HEURISTIC_CANDIDATE" if nonlocal_reference else "AUTHOR_DISCOURSE_MAPPED",
            "antecedent_resolution_basis":"UNIQUE_SHARED_SURFACE_TERM_WITHIN_PARAGRAPH" if nonlocal_reference else "AUTHOR_INITIAL_CONCLUSION_CONNECTOR",
            "shared_reference_terms":sorted(overlap),
            "antecedent_semantic_entailment_verified":False,
            "source_article_start_char":source["article_start_char"], "source_article_end_char":source["article_end_char"],
            "target_article_start_char":target["article_start_char"], "target_article_end_char":target["article_end_char"],
            "unstated_premise_inferred":False, "causal_relation_inferred":False,
            "truth_assessed":False, "article_local_only":True,
        }
        mappings.append(mapping)
        for uid in (sid, tid):
            context = updated_units[uid]["premise_conclusion_context"]
            context["mapping_ids"].append(mid)
            context["explicit_mapping_count"] += 1
        final_by_relation[relation["logical_relation_id"]] = {
            "premise_conclusion_roles_finalized":not nonlocal_reference,
            "premise_conclusion_mapping_id":mid,
            "premise_resolution_status":"ALTERNATIVE_PRIOR_REFERENCE_CANDIDATE" if nonlocal_reference else "AUTHOR_DISCOURSE_MAPPED",
        }

'''
    part=part.replace(old,insert+old,1)
    old2='''        adjacent_relations.append(
            copied
        )'''
    need(part.count(old2)==1,"G relation anchor");part=part.replace(old2,'''        copied.update(final_by_relation.get(relation.get("logical_relation_id"), {}))
        adjacent_relations.append(
            copied
        )''')
    part=part.replace('''            "intra_claim_mapping_only":
                True,

            "cross_claim_role_assignment_performed":
                False,''','''            "intra_claim_mapping_only":
                not any(m.get("cross_claim_role_assignment") for m in mappings),

            "cross_claim_role_assignment_performed":
                any(m.get("cross_claim_role_assignment") for m in mappings),''')
    old3="    non_adjacent_relations = []\n"
    need(part.count(old3)==1,"G section relation anchor")
    part=part.replace(old3, """    # Keep section-level and article-level relation records reconciled.
    for section in rebuilt_sections:
        section["adjacent_relations"] = [
            relation for relation in adjacent_relations
            if relation.get("section_id") == section.get("section_id")
        ]

    non_adjacent_relations = []
""",1)
    part=part.replace('It maps only explicit intra-claim structures supported by','It maps explicit intra-claim and author-signaled cross-claim structures supported by')
    s=s[:a]+part+s[b:]
    replace('''        if relation_type == "CONTRAST":
            if marker_lower == "but":''','''        if relation_type == "CONTRAST":
            if (marker_lower == "but" or (marker_lower in ("however", "yet")
                    and target_text[initial_signal["end_char"]:].lstrip().startswith(","))):''')
    # Include mapped premise/conclusion edges, not provisional relations.
    replace('''    edge_ids = [
        edge.get(
            "logical_chain_edge_id"''','''    for mapping in support_clarification_contrast_result.get("premise_conclusion_mappings", []):
        if mapping.get("cross_claim_role_assignment") is not True or mapping.get("premise_conclusion_roles_finalized") is not True:
            continue
        sid, tid = mapping["source_logical_claim_unit_id"], mapping["target_logical_claim_unit_id"]
        if sid not in units_by_id or tid not in units_by_id or sid == tid:
            raise LogicalIntelligenceError("Invalid finalized premise/conclusion edge.")
        eligible_edges.append({
            "logical_chain_edge_id":mapping["premise_conclusion_mapping_id"],
            "source_logical_claim_unit_id":sid, "target_logical_claim_unit_id":tid,
            "source_sentence_global_index":mapping["source_sentence_global_index"],
            "target_sentence_global_index":mapping["target_sentence_global_index"],
            "section_id":mapping["section_id"], "relation_type":"PREMISE_CONCLUSION",
            "relation_origin":"4.6.6G_FINALIZED", "relation_finalized":True,
            "causal_relation_inferred":False, "truth_assessed":False, "article_local_only":True,
        })

    edge_ids = [
        edge.get(
            "logical_chain_edge_id"''')
    out=(b'\xef\xbb\xbf' if bom else b'')+s.replace('\n','\r\n').encode('utf-8')
    compile(out,'candidate.py','exec')
    return out


def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={HOME/R1:R1_HASH,HOME/S04_REPORT:S04_HASH,HOME/S01_SOURCE:S01_HASH,ROOT/S06:S06_HASH,
        ROOT/S01_HELPER:"2b0f256811b75a6ba765c89a98c82ecaee7a818457d4603f91503ecf059fc32d",
        ROOT/S04_HELPER:"ab44a0d7c6c91c2587b16cdf521077a0231656989ef08e7fc868c329426ecb15",
        ROOT/S05_HELPER:"febf00440d44bb0a2aa32de25c1649ece77e079ef28eabda93c918d48d957231"}
    auth=json.loads(pin(HOME/S04_REPORT,S04_HASH))
    need(auth["status"]=="S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_PASSED" and auth["installed"] is True and auth["protected_inputs_preserved"] is True and not auth["errors"],"S04 authority")
    fixed.update({ROOT/k:v for k,v in auth["installed_fingerprints"].items()})
    with zipfile.ZipFile(HOME/R1) as z:
        pin(HOME/R1,R1_HASH);need(z.testzip() is None,"R1 archive integrity")
        r=json.loads(z.read("candidate_report.json"));data=z.read("candidate.py")
        need(r["status"]=="S05_R1_EVIDENCE_INTEGRITY_CANDIDATE_PASSED" and r["candidate_sha256"]==sha(data)==CANDIDATE and r["original_sha256"]==fixed[ROOT/(B+"logical_intelligence_v1.py")] and r["protected_inputs_preserved"] is True and len(r["runs"])==40 and sum(x["spans_preserved"] for x in r["runs"])==366 and len(r["controls"])==28 and all(x["rejected"] for x in r["controls"]),"R1 authority")
        for row in r["runs"]:need(sha(z.read("outputs/"+row["case"]+"/"+row["mode"]+".json"))==row["output_sha256"],"R1 output authority")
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
    downstream=runpy.run_path(str(ROOT/S06))
    ns={"__name__":"s05_r1_isolated_candidate","__file__":str(ROOT/(B+"logical_intelligence_v1.py"))}
    exec(compile(data,ns["__file__"],"exec"),ns)
    say("PASS | Exact R1, installed Reader/S01-S04/S06, vocabulary and model authority")
    # All historical inputs, report and output bytes are fingerprint-bound.
    fixed.update({
        HOME/"S05_CAPABILITY_BASELINE_EVIDENCE_20261224_020709_255446.zip":"47866f599e765f9c471b906eae81c1f8f7469b6d2f32419f1a47310ce7192a45",
        HOME/"S05_R2_SEMANTIC_CAPABILITY_EVIDENCE_20261224_123843_331390.zip":"f78a02e4109e3bc3bc4a5e48b09f0ed5764eee89cefa13c107b7f517f0c9041c",
        ROOT/"LC_S05_R1_EVIDENCE_INTEGRITY_CANDIDATE_QUALIFICATION.py":"61cb125643fbad92ee84891af8fb544f5ec11f6971c5d1157713c21e04d3fe86",
    })
    verify()
    h1=runpy.run_path(str(ROOT/"LC_S05_R1_EVIDENCE_INTEGRITY_CANDIDATE_QUALIFICATION.py"))
    old_ns=ns
    candidate=patch(data)
    need(sha(candidate)=="778f99dbf326f2e1ab14cdbfa400bc972bc80fd762b6da9cc34e5d4b8bcd8960","R3 candidate digest")
    ns={"__name__":"s05_r3_isolated_candidate","__file__":str(ROOT/(B+"logical_intelligence_v1.py"))}
    exec(compile(candidate,ns["__file__"],"exec"),ns)
    r2path=HOME/"S05_R2_SEMANTIC_CAPABILITY_EVIDENCE_20261224_123843_331390.zip"
    baselinepath=HOME/h1["BASE_ZIP"]
    outpath=HOME/("S05_R3_SEMANTIC_CORRECTION_CANDIDATE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    results=[];errors=[];controls=[];hashes={}
    def evaluate(source,old=None,expectations=None,body=None,case=None):
        before=enc(source)
        out,trace,error=h5["chain"](ns,source)
        need(error is None and out is not None,"S05 execution: "+str(error))
        need(enc(source)==before,"S04 evidence mutated")
        inspection=h5["inspect"](source,out,downstream)
        need(inspection["native_certified"] and inspection["exact_claim_inventory"] and inspection["article_identity_preserved"] and not inspection["claim_identity_or_text_mismatch_ids"] and not inspection["claim_absolute_span_missing_or_changed_ids"],"R1 evidence regression")
        units={u["logical_claim_unit_id"]:u for u in out["logical_claim_units"]}
        if body is not None:
            need(all(body[c["article_start_char"]:c["article_end_char"]]==c["text"] for c in units.values()),"Source body span mismatch")
        section_relations={v["logical_relation_id"]:v for sec in out["logical_sections"] for v in sec["adjacent_relations"]}
        for v in out["adjacent_relations"]:
            if "premise_resolution_status" in v:
                need(section_relations.get(v["logical_relation_id"])==v,"Section/article relation mismatch")
        for m in out["premise_conclusion_mappings"]:
            if not m.get("cross_claim_role_assignment"):continue
            a=units[m["source_logical_claim_unit_id"]];b=units[m["target_logical_claim_unit_id"]]
            need(a["article_id"]==b["article_id"]==out["article_id"] and a["section_id"]==b["section_id"]==m["section_id"] and a["sentence_global_index"]<b["sentence_global_index"],"Cross-mapping identity")
            need(m["premise"]["text"]==a["text"] and m["conclusion"]["text"] in b["text"] and m["source_article_start_char"]==a["article_start_char"] and m["source_article_end_char"]==a["article_end_char"] and m["target_article_start_char"]==b["article_start_char"] and m["target_article_end_char"]==b["article_end_char"],"Cross-mapping grounding")
            need(m["truth_assessed"] is False and m["causal_relation_inferred"] is False and m["antecedent_semantic_entailment_verified"] is False,"Unqualified inference")
            if m["mapping_scope"]=="CROSS_CLAIM_NON_ADJACENT_EXPLICIT":
                need(m["antecedent_resolution_status"]=="HEURISTIC_CANDIDATE" and m["premise_conclusion_roles_finalized"] is False and m["shared_reference_terms"] and m["premise_conclusion_mapping_id"] not in {e["logical_chain_edge_id"] for e in out["eligible_finalized_chain_edges"]},"Tentative antecedent promoted")
        if old is not None and expectations is None:
            for k in ("premise_conclusion_mappings","qualification_mappings","exception_mappings","conditional_mappings","intra_claim_support_clarification_contrast_mappings","cross_claim_support_clarification_contrast_mappings","eligible_finalized_chain_edges","logical_tension_candidates"):
                need({enc(v) for v in old[k]} <= {enc(v) for v in out[k]},"Previously approved artifact lost: "+k)
        count=inspection["source_claim_count"]
        if count:
            need(inspection["s06_intake_accepted"],"Nonempty S06 intake regression")
        else:
            need(not inspection["s06_intake_accepted"] and inspection["s06_intake_error"]["error"]=="Certified Logical Claim Units are required.","Unexpected zero-claim boundary")
            need(all(not out[k] for k in RELATIONS),"Fabricated empty intelligence")
        checks=assess(out,expectations or [])
        need(all(v["passed"] for v in checks),"Semantic expectation mismatch: "+str(checks))
        if case=="chain":
            wanted=[u["logical_claim_unit_id"] for u in out["logical_claim_units"]]
            need(any(c["logical_claim_unit_ids"]==wanted and c["relation_sequence"]==["PREMISE_CONCLUSION","PREMISE_CONCLUSION"] for c in out["logical_chains"]),"Chain endpoint/direction mismatch")
        if case=="nonadjacent":
            m=[m for m in out["premise_conclusion_mappings"] if m.get("cross_claim_role_assignment")]
            need(len(m)==1 and "warehouse has no spare batteries" in m[0]["premise"]["text"].lower() and m[0]["antecedent_resolution_status"]=="HEURISTIC_CANDIDATE","Wrong prior reference")
        return out,{"claims":count,"spans_preserved":count,"s06_accepted":inspection["s06_intake_accepted"],"checks":checks,"stage_trace":trace,"changed_top_level_keys":sorted(k for k in out if old is not None and old.get(k)!=out[k])}
    with zipfile.ZipFile(outpath,"x",compression=zipfile.ZIP_DEFLATED) as archive, zipfile.ZipFile(HOME/R1) as r1, zipfile.ZipFile(baselinepath) as base, zipfile.ZipFile(r2path) as r2zip:
        def save(name,value):
            raw=enc(value);hashes[name]=sha(raw);archive.writestr(name,raw)
        def run_case(group,name,source,old=None,expected=None,body=None):
            row={"group":group,"case":name}
            try:
                out,detail=evaluate(source,old,expected,body,name)
                row.update(detail,passed=True,output_sha256=sha(enc(out)))
                save(group+"/"+name+".json",{"source":source,"output":out,"expected":expected,"result":row})
                say(f'PASS | {group} | {name} | claims={row["claims"]} | S06={row["s06_accepted"]}')
            except Exception as ex:
                row.update(passed=False,error=repr(ex))
                errors.append({"group":group,"case":name,"error":repr(ex)})
                save(group+"/"+name+".json",{"source":source,"expected":expected,"result":row,"traceback":traceback.format_exc()})
                say("REVIEW | "+group+" | "+name+" | "+repr(ex))
            results.append(row)
        r2report=json.loads(r2zip.read("report.json"))
        need(r2report["status"]=="S05_R2_SEMANTIC_CAPABILITY_BASELINE_RECORDED" and r2report["candidate_sha256"]==CANDIDATE and len(r2report["fixtures"])==18 and sum(x["status"]=="SEMANTIC_MATCH" for x in r2report["fixtures"])==12 and not r2report["errors"],"R2 authority")
        for row in r["runs"]:
            key=row["case"]+"/"+row["mode"]+".json";raw=base.read("inputs/"+key);oldraw=r1.read("outputs/"+key)
            need(sha(raw)==row["input_sha256"] and sha(oldraw)==row["output_sha256"],"Prior replay input/output drift")
            run_case("r1_replay",key[:-5],json.loads(raw),json.loads(oldraw))
        for name,title,body,expected,zero in FIXTURES:
            member="fixtures/"+name+".json";raw=r2zip.read(member)
            need(sha(raw)==r2report["fixture_evidence_hashes"][member],"R2 evidence drift")
            fixture=json.loads(raw);need(fixture["body"]==body and fixture["expected"]==expected,"Fixture drift")
            run_case("r2_replay",name,fixture["section_evidence"],fixture["output"],expected,body)
        controls=h5["controls"](ns,json.loads(base.read("inputs/engineering/original_vocabulary.json")))+h1["extra_controls"](h5,ns,json.loads(base.read("inputs/engineering/original_vocabulary.json")),json.loads(base.read("inputs/command/native.json")))
        # Independently worded fresh native probes. No fabricated reader or S04 payloads.
        fresh=[
          ("fresh_conclusion","Power systems","The fuse is broken. Thus, the circuit cannot carry current.",[clause(PRE,"premise","fuse is broken","conclusion","circuit cannot carry current")]),
          ("fresh_contrast","Material selection","Aluminum is lightweight. However, steel is heavier.",[has(CROSS,{"relation_type":"CROSS_CLAIM_CONTRAST","source_claim_text":"aluminum is lightweight","target_claim_text":"steel is heavier"})]),
          ("fresh_metalinguistic","Language glossary","The phrase therefore appears in the dictionary. The conjunction because has a definition.",[empty(PRE)]),
          ("fresh_ambiguous","Inventory notes","The printer needs paper. The paper supply is low. The loading bay is closed. Therefore, the paper shipment will be delayed.",[empty(PRE)]),
          ("fresh_unique_prior","Maintenance notes","The factory has no spare filters. The wall is painted green. Hence, the filter replacement is delayed.",[has(PRE,{"premise.text":"factory has no spare filters","conclusion.text":"filter replacement is delayed","antecedent_resolution_status":"HEURISTIC_CANDIDATE","premise_conclusion_roles_finalized":False})]),
          ("fresh_neutral","Library notes","The archive contains manuscripts. The building has two entrances.",[empty(k) for k in RELATIONS]),
        ]
        for name,title,body,expected in fresh:
            try:
                reader=s01["synthetic"](struct,prod,"s05_r3_"+name,title,body)
                e=entity.run_entity_concept_intelligence_v1(reader)
                g=phrase.run_phrase_neighborhood_intelligence_v1(e)
                t=topic["run_topic_intent_intelligence_v1"](g,reader)
                source=h4["chain"](sections,t,g,e,reader)
                need(bool(h5["source_claims"](source)),"Upstream claims missing")
                save("native_inputs/"+name+".json",{"body":body,"reader":reader,"entity":e,"graph":g,"topic":t,"section_evidence":source})
                run_case("fresh_native",name,source,expected=expected,body=body)
            except Exception as ex:
                errors.append({"group":"fresh_native","case":name,"error":repr(ex)})
                results.append({"group":"fresh_native","case":name,"passed":False,"error":repr(ex)})
                say("REVIEW | fresh_native | "+name+" | "+repr(ex))
        verify()
        passed=(len(results)==64 and all(x["passed"] for x in results) and len(controls)==28 and all(x["rejected"] for x in controls))
        report={"status":"S05_R3_SEMANTIC_CORRECTION_CANDIDATE_PASSED" if passed else "S05_R3_REVIEW_REQUIRED","candidate_sha256":sha(candidate),"r1_sha256":R1_HASH,"r2_sha256":fixed[r2path],"results":results,"controls":controls,"errors":errors,"fixture_evidence_hashes":hashes,"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO","s06_zero_claim_blocker_preserved":True,"nonadjacent_reference_policy":"HEURISTIC_CANDIDATE_NOT_FINAL_CHAIN_EDGE"}
        archive.writestr("candidate.py",candidate);archive.writestr("candidate_report.json",enc(report))
    with zipfile.ZipFile(outpath) as archive:
        need(archive.testzip() is None and archive.read("candidate.py")==candidate and archive.read("candidate_report.json")==enc(report),"Evidence readback")
        for name,fp in hashes.items():need(sha(archive.read(name))==fp,"Evidence drift")
    verify()
    say("STATUS: "+report["status"])
    for group in ("r1_replay","r2_replay","fresh_native"):
        rows=[x for x in results if x["group"]==group];say(f'{group.upper()}: {sum(x["passed"] for x in rows)}/{len(rows)}')
    say(f'CONTROLS: {sum(x["rejected"] for x in controls)}/{len(controls)} | S06 ZERO-CLAIM BLOCKER: OPEN')
    say("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    say("EVIDENCE: "+str(outpath));say("EVIDENCE SHA256: "+sha(outpath.read_bytes()))
    return 0 if passed else 1

if __name__=="__main__":sys.exit(main())

"""S06 R3: reader-grounded candidate qualification, no application writes."""
import copy,hashlib,json,runpy,sys,zipfile
from pathlib import Path
from datetime import datetime
ROOT=Path.cwd().resolve(); HOME=Path.home()
S06="backend/server/semantic_intelligence/relational_intelligence_v1.py"
R2_SOURCE_HASH="d4a2000286af2c72965bfa3ae5072e4e52e6931410f3c80a3be2f99ffea5fe66"
R3_HASH="367b906fe17f1bee1c48a7f7578d1fea408029e36655322a936ed6b7cb339c8f"
R2="S06_R2_EVIDENCE_INTEGRITY_CANDIDATE_20261224_164815_251810.zip"
R2_HASH="ec61959f2494296bc69178f10e7cee0c28de4fdf6983461f91f3481787eca89b"
HELPER="LC_S06_R2_EVIDENCE_INTEGRITY_CANDIDATE_QUALIFICATION.py"
HELPER_HASH="e33183d64063a27848734f1f104a2a0b03b4c5e81029e0910507027b84b46700"
ARCHIVES={
 "base":("S06_CAPABILITY_BASELINE_EVIDENCE_20261224_154812_783666.zip","77de76db9cbbf85ed4058bd41a6f58f403f392ce775e9b756ea20b60e9728926"),
 "fresh":("S06_R1_SEMANTIC_CAPABILITY_EVIDENCE_20261224_161039_935285.zip","3e8449d1a618509bfcad2c5c7891619dda6c630324f83bd7e60d6abb869ea2ab"),
 "s01":("S01_R1_CANDIDATE_EVIDENCE_20261222_110126_815598.zip","e2a297ea25277a717e0bc0fe29db37d51d8df09805c43c3f1f208549c4e96356"),
 "s03":("S03_R1_CANDIDATE_EVIDENCE_20261224_004655_196942.zip","3296a676b1f1b77f1b236003030d7a0fe9d98517dac49b2d6cdeb9dda94f4fde"),
 "s05":("S05_R2_SEMANTIC_CAPABILITY_EVIDENCE_20261224_123843_331390.zip","f78a02e4109e3bc3bc4a5e48b09f0ed5764eee89cefa13c107b7f517f0c9041c"),
 "s05r3":("S05_R3_SEMANTIC_CORRECTION_CANDIDATE_20261224_130633_884422.zip","ee83b53d6a2ac405446dc572f434ce9a009159c605af47b7c6d0a3610835549e"),
 "r2":(R2,R2_HASH)}
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    data=p.read_bytes();need(sha(data)==h,"Fingerprint mismatch: "+str(p));return data

GRAMMAR='# Reader-grounded relational extraction. No reparse and no external lookup.\ndef _s06_reader_claims(logical, reader, body):\n    import hashlib\n    _s06_need(isinstance(reader, Mapping) and isinstance(body, str), "reader and canonical body required")\n    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()\n    for k in ("workspace_id", "document_id", "content_hash", "body_ref", "source_id", "source_type"):\n        _s06_need(reader.get(k) == logical.get(k), "reader identity mismatch: " + k)\n    _s06_need(digest == logical.get("content_hash"), "canonical body hash mismatch")\n    e = reader.get("article_linguistic_evidence")\n    _s06_need(isinstance(e, Mapping) and e.get("schema_version") == "semantic_article_linguistic_evidence_v2"\n              and e.get("status") == "READING_EVIDENCE_PREPARED", "reader evidence schema")\n    offsets = e.get("canonical_offset_evidence", {})\n    _s06_need(offsets.get("body_sha256") == digest and offsets.get("body_length") == len(body)\n              and offsets.get("coordinate_system") == "UNICODE_CODEPOINT_ZERO_BASED_END_EXCLUSIVE"\n              and e.get("evidence_provenance", {}).get("absolute_canonical_offsets_certified") is True, "reader offset authority")\n    sources = offsets.get("unit_sources", {})\n    _s06_need(isinstance(sources, Mapping), "reader source map missing")\n    arcs = {}\n    for edge in _s06_list(e, "grammatical_relationship_evidence"):\n        k=edge.get("unit_id"); row=(edge.get("dependent_token_index"),edge.get("head_token_index"),edge.get("observed_dependency"))\n        _s06_need(edge.get("semantic_relationship_validated") is False and row not in arcs.setdefault(k,set()), "invalid reader dependency arc")\n        arcs[k].add(row)\n    by_block = {}\n    seen = set()\n    for u in _s06_list(e, "linguistic_units"):\n        uid = u.get("unit_id")\n        _s06_need(isinstance(uid, str) and uid not in seen, "duplicate reader unit")\n        seen.add(uid)\n        if u.get("region") != "BODY":\n            continue\n        ranges = sources.get(uid)\n        _s06_need(isinstance(ranges, list) and len(ranges) == 1, "unsupported body offset map")\n        r = ranges[0]\n        a,b = r.get("start_char"),r.get("end_char")\n        _s06_need(r.get("source_kind") == "CANONICAL_BODY" and type(a) is int and type(b) is int\n                  and 0 <= a <= b <= len(body) and body[a:b] == u.get("text"), "reader body unit mismatch")\n        block = r.get("block_id")\n        _s06_need(isinstance(block, str) and block not in by_block, "duplicate body block")\n        tokens = _s06_list(u,"tokens")\n        ids = set()\n        prior = 0\n        for t in tokens:\n            i,head,s,f = (t.get(k) for k in ("token_index","head_index","start_char","end_char"))\n            _s06_need(type(i) is int and type(head) is int and i not in ids and type(s) is int and type(f) is int\n                      and prior <= s < f <= b-a and body[a+s:a+f] == t.get("text")\n                      and all(isinstance(t.get(k),str) and t[k] for k in ("lemma","pos","dependency")), "invalid reader token")\n            ids.add(i);prior=f\n        _s06_need(all(t["head_index"] in ids for t in tokens), "invalid dependency head")\n        _s06_need(arcs.get(uid,set()) == {(t["token_index"],t["head_index"],t["dependency"]) for t in tokens if t["head_index"] != t["token_index"]}, "reader dependency arc mismatch")\n        by_block[block] = (u,a,b,tokens)\n    import re\n    result = {}\n    for claim in logical["logical_claim_units"]:\n        a,b=claim["article_start_char"],claim["article_end_char"]\n        _s06_need(0 <= a < b <= len(body) and body[a:b] == claim["text"], "logical claim body mismatch")\n        entry = by_block.get(claim["block_id"])\n        _s06_need(entry is not None, "missing claim reader block")\n        u,s,f,tokens = entry\n        _s06_need(s <= a < b <= f and u.get("section_id") == claim["section_id"], "reader claim identity mismatch")\n        sent = [v for v in u["sentences"] if s+v["start_char"] == a and s+v["end_char"] == b]\n        status="EXACT_SENTENCE"\n        if not sent:\n            # Structural reader may remove a numbered-list prefix, while dependency NLP retains it.\n            sent=[v for v in u["sentences"] if s+v["start_char"] < a and s+v["end_char"] == b\n                  and re.fullmatch(r"\\s*\\d+[.)]\\s+", body[s+v["start_char"]:a])]\n            status="NUMBERED_LIST_PREFIX_OMITTED"\n        if not sent:\n            # Claim may truncate an NLP sentence at an ellipsis. Never infer across that boundary.\n            result[claim["logical_claim_unit_id"]]={"reader_dependency_tokens":[],"reader_dependency_status":"ABSTAIN_UNALIGNED_SENTENCE"}\n            continue\n        _s06_need(len(sent)==1 and body[s+sent[0]["start_char"]:s+sent[0]["end_char"]]==sent[0]["surface_text"], "reader sentence text mismatch")\n        selected = []\n        for t in tokens:\n            if s+t["start_char"] >= a and s+t["end_char"] <= b:\n                selected.append(dict(t, start_char=s+t["start_char"]-a,end_char=s+t["end_char"]-a))\n        selected_ids={v["token_index"] for v in selected}\n        if not selected or any(t["head_index"] not in selected_ids for t in selected):\n            result[claim["logical_claim_unit_id"]]={"reader_dependency_tokens":[],"reader_dependency_status":"ABSTAIN_CROSS_BOUNDARY_DEPENDENCY"}\n            continue\n        result[claim["logical_claim_unit_id"]]={"reader_dependency_tokens":selected,"reader_dependency_status":status}\n    return result\n\n\ndef _s06_reader_witness(unit):\n    import hashlib,json\n    record=[unit["canonical_claim_span_sha256"],unit["reader_dependency_status"],unit["reader_dependency_tokens"]]\n    return hashlib.sha256(json.dumps(record,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()\n\n\ndef _s06_grammar_signals(unit):\n    import re\n    text=unit["text"]\n    ts=unit["reader_dependency_tokens"]\n    by={t["token_index"]:t for t in ts}\n    children={i:[] for i in by}\n    for i,t in by.items():\n        if t["head_index"] != i:children[t["head_index"]].append(i)\n    def kids(i,deps):return [j for j in children[i] if by[j]["dependency"] in deps]\n    def lemma(i):return by[i]["lemma"].casefold()\n    def span(indices):\n        a=min(by[i]["start_char"] for i in indices);b=max(by[i]["end_char"] for i in indices)\n        return {"text":text[a:b],"article_start_char":unit["article_start_char"]+a,"article_end_char":unit["article_start_char"]+b,\n                "token_indices":sorted(indices)}\n    def phrase(i):\n        if by[i]["pos"] not in {"NOUN","PROPN","PRON","NUM"}:return None\n        if by[i]["pos"]=="PRON":return None # no unproven coreference\n        found={i};queue=[i]\n        while queue:\n            for j in kids(queue.pop(),{"det","compound","amod","nummod","poss","case","flat","fixed","quantmod"}):\n                if j not in found:found.add(j);queue.append(j)\n        p=span(found)\n        # Do not span unrelated intervening tokens.\n        if any(t["token_index"] not in found and p["article_start_char"] <= unit["article_start_char"]+t["start_char"]\n               < p["article_end_char"] for t in ts):return None\n        return p\n    def conjuncts(i):\n        # Only explicitly conjunctive \'and\'; exclude alternatives and ambiguous lists.\n        out=[i]\n        for j in kids(i,{"conj"}):\n            cc=kids(i,{"cc"})+kids(j,{"cc"})\n            if cc and all(lemma(k)=="and" for k in cc):out.append(j)\n            else:return []\n        return out\n    canon={"produce":"PRODUCES","provide":"PROVIDES","measure":"MEASURES","track":"TRACKS","use":"USES",\n           "include":"INCLUDES","contain":"CONTAINS","require":"REQUIRES","depend on":"DEPENDS_ON",\n           "associate with":"ASSOCIATED_WITH","relate to":"RELATED_TO","affect":"AFFECTS","influence":"INFLUENCES",\n           "represent":"REPRESENTS","indicate":"INDICATES","be":"IS_A_OR_ROLE","derive from":"DERIVED_FROM",\n           "base on":"BASED_ON","define as":"NAMED_OR_DEFINED_AS","call":"NAMED_OR_DEFINED_AS"}\n    signals=[]\n    for i,p in by.items():\n        v=lemma(i)\n        # Root or explicit coordinated finite predicate only; subordinate/reported assertions are deferred.\n        if p["pos"] not in {"VERB","AUX"} or p["dependency"] not in {"ROOT","conj"}:continue\n        if p["dependency"]=="conj" and by[p["head_index"]]["pos"] not in {"VERB","AUX"}:continue\n        if v in {"have","do"}:continue # underspecified auxiliary/possession\n        subjects=kids(i,{"nsubj","nsubjpass"})\n        objects=kids(i,{"dobj","obj"})\n        predicate=[i];voice="ACTIVE"\n        passive=bool(kids(i,{"nsubjpass","auxpass"}))\n        if v=="be":\n            objects=kids(i,{"attr"})\n            if not objects:continue\n        elif passive:\n            agents=kids(i,{"agent"})\n            if len(agents)==1:\n                ob=kids(agents[0],{"pobj","obj"})\n                subjects,objects=ob,subjects;voice="PASSIVE_AGENT"\n            else:\n                prep=kids(i,{"prep"})\n                known=[j for j in prep if v+" "+lemma(j) in canon]\n                if len(known)!=1:continue\n                predicate.append(known[0]);objects=kids(known[0],{"pobj","obj"});voice="PASSIVE_PREPOSITIONAL"\n        elif not objects:\n            prep=kids(i,{"prep"})\n            known=[j for j in prep if v+" "+lemma(j) in canon]\n            if len(known)!=1:continue\n            predicate.append(known[0]);objects=kids(known[0],{"pobj","obj"})\n        if len(subjects)!=1 or len(objects)!=1:continue\n        qual=[]\n        if any(t["dependency"]=="neg" or t["lemma"].casefold() in {"not","never","no","neither","nor"} for t in ts):qual.append("NEGATED")\n        if any(t.get("tag")=="MD" for t in ts):qual.append("MODAL")\n        if any(t["dependency"]=="mark" and t["lemma"].casefold() in {"if","unless","provided","assuming"} for t in ts):qual.append("CONDITIONAL")\n        if text.rstrip().endswith("?"):qual.append("QUESTION")\n        if any(t["lemma"].casefold() in {"word","term","phrase","expression"} for t in ts) and any(t["dependency"]=="appos" for t in ts):qual.append("METALINGUISTIC")\n        predicate_span=span(predicate)\n        key=" ".join(lemma(j) for j in predicate)\n        relation=canon.get(key)\n        if relation is None:\n            if not re.fullmatch(r"[a-z][a-z0-9_-]*",v):continue\n            relation="OPEN_PREDICATE:"+v\n        for si in conjuncts(subjects[0]):\n            for oi in conjuncts(objects[0]):\n                sub,obj=phrase(si),phrase(oi)\n                if sub is None or obj is None:continue\n                if sub["article_start_char"] == obj["article_start_char"]:continue\n                gs={"subject":sub,"predicate":predicate_span,"object":obj,"lemma":key,"voice":voice,"qualifiers":qual,\n                    "candidate_relation":relation,"predicate_token_index":i,"subject_head_index":si,"object_head_index":oi,\n                    "evidence_source":"CERTIFIED_READER_DEPENDENCIES"}\n                signals.append({"signal_type":"READER_DEPENDENCY_RELATION","matched_text":predicate_span["text"],\n                    "character_start":predicate_span["article_start_char"]-unit["article_start_char"],\n                    "character_end":predicate_span["article_end_char"]-unit["article_start_char"],\n                    "explicit_text_signal":True,"relation_inferred":False,"truth_assessed":False,"causal_reasoning_performed":False,\n                    "grammar_evidence":gs})\n    return signals\n\n\ndef _s06_validate_grammar_records(result, units):\n    # Validate duplicates, exact grammar evidence, and scope exclusions before downstream processing.\n    if result.get("patch") == "4.6.7C":\n        return\n    top={}\n    for u in units:\n        if "reader_dependency_tokens" not in u:continue\n        expected=_s06_grammar_signals(u)\n        _s06_need(u.get("relational_signals")==expected,"reader signal inventory mismatch")\n        if result.get("patch")=="4.6.7D":continue\n        candidates=_s06_list(u,"relational_candidates")\n        rejections=_s06_list(u,"relational_signal_rejections")\n        indices=[c.get("signal_index") for c in candidates+rejections]\n        _s06_need(all(type(i) is int for i in indices) and sorted(indices)==list(range(len(expected))),"reader candidate accounting")\n        for c in candidates:\n            i=c["signal_index"];g=expected[i]["grammar_evidence"]\n            _s06_need(not g["qualifiers"] and c.get("grammar_evidence")==g\n                      and c.get("subject_text")==g["subject"]["text"] and c.get("object_text")==g["object"]["text"]\n                      and c.get("candidate_relation")==g["candidate_relation"] and c.get("matched_text")==g["predicate"]["text"],"reader candidate mismatch")\n            cid=c.get("relational_candidate_id")\n            _s06_need(cid not in top,"duplicate reader candidate")\n            top[cid]=c\n        for c in rejections:\n            g=expected[c["signal_index"]]["grammar_evidence"]\n            _s06_need(bool(g["qualifiers"]) and c.get("grammar_evidence")==g,"reader qualification audit mismatch")\n    if top or any("reader_dependency_tokens" in u for u in units):\n        if result.get("patch")!="4.6.7D":\n            allrows=_s06_list(result,"relational_candidates")\n            _s06_need(len(allrows)==len(top) and all(top.get(c.get("relational_candidate_id"))==c for c in allrows),"top-level reader candidate inventory mismatch")\n\n\n\ndef run_reader_grounded_relational_intelligence_v1(logical, entity, reader, body):\n    """Explicit native entry point; reader/body binding is mandatory for this path."""\n    validate_relational_intelligence_intake_v1(logical)\n    stage=build_relational_claim_units_v1(logical, reader, body)\n    stage=interpret_relational_signals_v1(stage)\n    stage=extract_subject_relation_object_candidates_v1(stage)\n    stage=ground_relational_candidates_v1(stage,entity)\n    for fn in (normalize_relational_relations_v1,resolve_relational_directionality_v1,\n               validate_same_sentence_relations_v1,validate_cross_sentence_relations_v1,\n               assess_relational_confidence_evidence_v1,resolve_duplicate_redundant_relations_v1,\n               consolidate_article_relational_intelligence_v1,build_final_relational_intelligence_result_v1,\n               certify_relational_intelligence_v1):\n        stage=fn(stage)\n    return stage\n'
def candidate(data):
    need(sha(data)==R2_SOURCE_HASH,"R2 candidate mismatch")
    s=data.decode().replace("\r\n","\n")
    def change(a,b):
        nonlocal s
        need(s.count(a)==1,"Unexpected anchor: "+a[:100]);s=s.replace(a,b,1)
    change("def build_relational_claim_units_v1(\n    certified_logical_result: Mapping[str, Any],\n)", "def build_relational_claim_units_v1(\n    certified_logical_result: Mapping[str, Any],\n    reader_result=None, canonical_body=None,\n)")
    change("    logical_units = list(\n", "    reader_claims = (_s06_reader_claims(certified_logical_result, reader_result, canonical_body)\n                     if reader_result is not None or canonical_body is not None else None)\n    logical_units = list(\n")
    change('            "canonical_claim_span_sha256": _s06_span_identity(logical_unit, True),','            "canonical_claim_span_sha256": _s06_span_identity(logical_unit, True),\n            **(reader_claims[logical_unit["logical_claim_unit_id"]] if reader_claims is not None else {}),')
    change('        relational_units.append(\n            relational_unit\n        )','        if reader_claims is not None:\n            relational_unit["reader_dependency_sha256"] = _s06_reader_witness(relational_unit)\n        relational_units.append(\n            relational_unit\n        )')
    change('            _s06_need(unit.get("canonical_claim_span_sha256") == witness, "claim span witness mismatch")','            _s06_need(unit.get("canonical_claim_span_sha256") == witness, "claim span witness mismatch")\n            if any(k in unit for k in ("reader_dependency_tokens","reader_dependency_status","reader_dependency_sha256")):\n                _s06_need(all(k in unit for k in ("reader_dependency_tokens","reader_dependency_status","reader_dependency_sha256")) and unit["reader_dependency_sha256"] == _s06_reader_witness(unit), "reader claim witness mismatch")')
    change('        _s06_validate_spans(result, units, False)\n        return units','        _s06_validate_spans(result, units, False)\n        _s06_validate_grammar_records(result, units)\n        return units')
    start=s.index("        signals = []\n",s.index("def interpret_relational_signals_v1"))
    stop=s.index("        updated_state = dict(",start)
    chunk=s[start:stop]
    # preserve existing legacy signal computation exactly; replace records loop with generic construction
    idx=chunk.index("                signal_records.append")
    legacy=chunk[:idx]
    record=chunk[idx:].rstrip()
    pre="        if \"reader_dependency_tokens\" in unit:\n            signals = _s06_grammar_signals(unit)\n        else:\n"+ "".join("    "+line if line.strip() else line for line in legacy.splitlines(True))
    records="        for signal in signals:\n"+"\n".join(line[4:] for line in record.splitlines())+"\n\n"
    s=s[:start]+pre+records+s[stop:]
    change('            if reason is None:\n                if signal_type == "BASED_ON_OR_DERIVED_FROM":','''            grammar = None
            if "reader_dependency_tokens" in unit:
                grammar = signal["grammar_evidence"]
                reason = ("QUALIFIED_NOT_UNCONDITIONAL_" + "_".join(grammar["qualifiers"])
                          if grammar["qualifiers"] else None)
                subject_text = grammar["subject"]["text"]
                object_text = grammar["object"]["text"]
                candidate_relation = grammar["candidate_relation"]
                extraction_pattern = "CERTIFIED_READER_DEPENDENCY_ARGUMENTS"
            if reason is None and grammar is None:
                if signal_type == "BASED_ON_OR_DERIVED_FROM":''')
    change('                unit_rejections.append(\n                    rejection\n                )','                if grammar is not None:\n                    rejection["grammar_evidence"] = grammar\n                unit_rejections.append(\n                    rejection\n                )')
    change('            unit_candidates.append(\n                candidate\n            )','            if grammar is not None:\n                candidate["grammar_evidence"] = grammar\n            unit_candidates.append(\n                candidate\n            )')
    change('        if canonical_relation is None:\n            unsupported = dict(','''        if (canonical_relation is None and raw_relation.startswith("OPEN_PREDICATE:")
                and candidate.get("grammar_evidence", {}).get("candidate_relation") == raw_relation):
            canonical_relation = raw_relation
            relation_families[canonical_relation] = "OPEN_LEXICAL_RELATION"
        if canonical_relation is None:
            unsupported = dict(''')
    change('            if reason is None:\n                if not credible_span(subject_text):','            if reason is None and grammar is None:\n                if not credible_span(subject_text):')
    # retain exact grammar evidence even in consolidated relation rows
    s+="\n\n"+GRAMMAR
    out=s.replace("\n","\r\n").encode();compile(out,"<S06 R3>","exec");return out

def prior(name,z):
    p=name.split("/")
    g,k=p[1:3]
    if g=="r1_replay":
        if p[3]=="native.json":
            x=json.loads(z["s03"].read("native/"+k+".json"));return x["reader"],x["body"]
        return json.loads(z["s01"].read(k+"/reader.json")),z["s01"].read(k+"/body.txt").decode("utf-8")
    if g=="r2_replay":x=json.loads(z["s05"].read("fixtures/"+k))
    elif g=="fresh_native":x=json.loads(z["s05r3"].read("native_inputs/"+k))
    else:raise RuntimeError("Unexpected prior case "+name)
    return x["reader"],x["body"]

def qualify(z,h2,h1,h4,s07,archive=None):
    for k,v in z.items():need(v.testzip() is None,"Archive CRC: "+k)
    r=json.loads(z["r2"].read("report.json"));old_data=z["r2"].read("candidate.py")
    need(r["status"]=="S06_R2_EVIDENCE_INTEGRITY_CANDIDATE_PASSED" and r["candidate_sha256"]==R2_SOURCE_HASH
         and r["claim_spans"]==467 and len(r["controls"])==31 and len(r["cases"])==124
         and r["protected_inputs_preserved"] is True,"R2 authority mismatch")
    previous={row["case"]:row for row in r["cases"]}
    need(len(previous)==124 and set(z["r2"].namelist())=={"report.json","candidate.py"}|{"outputs/"+n for n in previous},"R2 inventory mismatch")
    proposed=candidate(old_data);need(sha(proposed)==R3_HASH,"Candidate fingerprint mismatch")
    legacy=h4["load"](old_data);ns=h4["load"](proposed)
    rows=[];matches=checks=scope=0;spans=0;abstentions=0;sample=None
    for group,status,count in (("base","S06_CAPABILITY_BASELINE_RECORDED",64),("fresh","S06_R1_SEMANTIC_CAPABILITY_BASELINE_RECORDED",60)):
        authority=h2["members"](z[group],status,count)
        for name in authority["fixture_evidence_hashes"]:
            x=json.loads(z[group].read(name));l,e=x["logical"],x["entity"]
            reader,body=prior(name,z) if group=="base" else (x["reader"],x["body"])
            before=enc([l,e,reader,body])
            old=z["r2"].read("outputs/"+name)
            need(sha(old)==previous[name]["output_sha256"],"R2 output mismatch")
            # Legacy API remains byte-identical. Grammar path is explicitly invoked, never a hidden fallback.
            replay=h4["pipeline"](ns,l,e)[-1]
            need(enc(replay)==old,"R2 compatibility replay mismatch: "+name)
            result=ns["run_reader_grounded_relational_intelligence_v1"](l,e,reader,body)
            count=h2["check_spans"](l,result,body);spans+=count
            need(enc([l,e,reader,body])==before,"Upstream mutated")
            need(h1["intake"](s07,result)["accepted"],"S07 intake rejected: "+name)
            units=result["relational_claim_units"]
            need(all("reader_dependency_tokens" in u and "reader_dependency_sha256" in u for u in units),"Unbound grammar claim")
            a=sum(u["reader_dependency_status"].startswith("ABSTAIN") for u in units);abstentions+=a
            for c in result["relational_candidates"]:
                g=c["grammar_evidence"]
                need(not g["qualifiers"],"Qualified assertion leaked")
                for key in ("subject","predicate","object"):
                    span=g[key];need(body[span["article_start_char"]:span["article_end_char"]]==span["text"],"Argument span mismatch")
            row={"case":name,"claims":count,"abstentions":a,"prior_candidates":len(json.loads(old)["relational_candidates"]),
                 "candidates":len(result["relational_candidates"]),"consolidated":len(result["consolidated_relations"]),
                 "s07_accepted":True,"legacy_output_preserved":True,"output_sha256":sha(enc(result))}
            if group=="fresh":
                obs=h1["observed"](l,result,body,x["expected"],x["kind"])
                need(obs["semantic_matches"]==obs["semantic_checks"] and not obs["claim_spans_missing_or_changed"]
                     and obs["claim_inventory_preserved"] and not obs["claim_identity_findings"],"Semantic review: "+name)
                matches+=obs["semantic_matches"];checks+=obs["semantic_checks"]
                row["semantic_checks"]=obs["checks"]
                if x["kind"] in ("negated","modal","conditional"):
                    qualified=[q for u in units for q in u.get("relational_signal_rejections",[]) if x["kind"].upper() in q.get("grammar_evidence",{}).get("qualifiers",[])]
                    need(bool(qualified) and not result["relational_candidates"],"Scope qualification failed: "+name)
                    scope+=1;row["scope_preserved"]=True
                if name=="fixtures/produce/original_vocabulary.json":sample=(l,e,reader,body)
            rows.append(row)
            if archive:archive.writestr("outputs/"+name,enc(result))
            print(f"PASS | {name} | candidates={row['prior_candidates']}->{row['candidates']} | claims={count} | abstain={a} | S07=True",flush=True)
    need(len(rows)==124 and spans==467 and matches==checks==60 and scope==6 and sample is not None,"Coverage gate")
    l,e,reader,body=sample;controls=[]
    def reject(label,func):
        try:func()
        except ns["RelationalIntelligenceError"]:
            controls.append(label);print("CONTROL | "+label+" | REJECTED",flush=True)
        else:raise RuntimeError("Invalid control accepted: "+label)
    run=ns["run_reader_grounded_relational_intelligence_v1"]
    reject("altered_body",lambda:run(l,e,reader,body+"!"))
    for key in ("workspace_id","document_id","content_hash","body_ref","source_id","source_type"):
        bad=copy.deepcopy(reader);bad[key]="tampered";reject("reader_"+key,lambda:run(l,e,bad,body))
    def mutate_reader(label,f):
        bad=copy.deepcopy(reader);f(bad["article_linguistic_evidence"]);reject(label,lambda:run(l,e,bad,body))
    mutate_reader("offset_coordinate",lambda a:a["canonical_offset_evidence"].update(coordinate_system="WRONG"))
    mutate_reader("offset_digest",lambda a:a["canonical_offset_evidence"].update(body_sha256="invalid"))
    mutate_reader("reader_certification",lambda a:a["evidence_provenance"].update(absolute_canonical_offsets_certified=False))
    def bodyunit(a):return next(u for u in a["linguistic_units"] if u["region"]=="BODY")
    mutate_reader("token_text",lambda a:bodyunit(a)["tokens"][0].update(text="wrong"))
    mutate_reader("token_head",lambda a:bodyunit(a)["tokens"][0].update(head_index=2))
    mutate_reader("token_offset",lambda a:bodyunit(a)["tokens"][0].update(start_char=1))
    mutate_reader("removed_dependency_arc",lambda a:a["grammatical_relationship_evidence"].pop())
    mutate_reader("duplicate_body_unit",lambda a:a["linguistic_units"].append(copy.deepcopy(bodyunit(a))))
    c=ns["build_relational_claim_units_v1"](l,reader,body)
    d=ns["interpret_relational_signals_v1"](c)
    f=ns["extract_subject_relation_object_candidates_v1"](d)
    def allcopies(stage):
        return stage["relational_claim_units"]+[u for section in stage["relational_sections"] for u in section["relational_claim_units"]]
    bad=copy.deepcopy(c)
    for u in allcopies(bad):u["reader_dependency_tokens"][0]["head_index"]=99
    reject("altered_dependency_witness",lambda:ns["interpret_relational_signals_v1"](bad))
    bad=copy.deepcopy(d)
    for u in allcopies(bad):u["relational_signals"]=[]
    reject("missing_signal_inventory",lambda:ns["extract_subject_relation_object_candidates_v1"](bad))
    bad=copy.deepcopy(f)
    for u in allcopies(bad):
        for v in u["relational_candidates"]:v["subject_text"]="electricity"
    for v in bad["relational_candidates"]:v["subject_text"]="electricity"
    reject("fabricated_subject",lambda:ns["ground_relational_candidates_v1"](bad,e))
    bad=copy.deepcopy(f);bad["relational_candidates"]=[]
    reject("missing_top_level_candidate",lambda:ns["ground_relational_candidates_v1"](bad,e))
    need(len(controls)==19,"Control coverage")
    summary={"status":"S06_R3_READER_GROUNDED_CANDIDATE_PASSED","candidate_sha256":R3_HASH,"cases":rows,
             "claim_spans":spans,"semantic_matches":matches,"semantic_checks":checks,"scope_checks":scope,
             "reader_boundary_abstentions":abstentions,"controls":controls,"protected_inputs_preserved":True,
             "semantic_certification_granted":False,"native_runtime_caller_integration_pending":True,
             "application_patches":0,"production_activation":"NO-GO"}
    return summary,proposed

def main():
    from contextlib import ExitStack
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={ROOT/HELPER:HELPER_HASH,**{HOME/n:h for n,h in ARCHIVES.values()}}
    def verify_fixed():
        for p,h in fixed.items():pin(p,h)
    verify_fixed();h2=runpy.run_path(str(ROOT/HELPER))
    fixed.update({ROOT/h2["R1"]:h2["R1_HASH"],ROOT/h2["R7"]:h2["R7_HASH"],ROOT/S06:h2["OLD"]});verify_fixed()
    h1=runpy.run_path(str(ROOT/h2["R1"]));h7=runpy.run_path(str(ROOT/h2["R7"]))
    sources,verify,h6,h4=h7["prepare"](True)
    fixed[ROOT/h1["S07"]]=h1["S07_HASH"];fixed[HOME/h1["R7"]]=h1["R7_HASH"];verify_fixed()
    authority=json.loads(pin(HOME/h1["R7"],h1["R7_HASH"]))
    need(authority["status"]=="S05_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and sources==authority["installed_fingerprints"],"R7 source authority")
    s07=runpy.run_path(str(ROOT/h1["S07"]))
    print("PASS | R2 authority, Reader evidence, installed sources, vocabulary and model files")
    output=HOME/("S06_R3_READER_GROUNDED_CANDIDATE_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with ExitStack() as stack:
        z={key:stack.enter_context(zipfile.ZipFile(HOME/name)) for key,(name,_) in ARCHIVES.items()}
        need(json.loads(z["base"].read("report.json"))["installed_fingerprints"]==sources,"Baseline source authority")
        out=stack.enter_context(zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED))
        summary,proposed=qualify(z,h2,h1,h4,s07,out)
        verify();verify_fixed()
        out.writestr("candidate.py",proposed);out.writestr("report.json",enc(summary))
    with zipfile.ZipFile(output) as z:
        need(z.testzip() is None and len(z.namelist())==126 and sha(z.read("candidate.py"))==R3_HASH,"Evidence archive integrity")
        for row in summary["cases"]:need(sha(z.read("outputs/"+row["case"]))==row["output_sha256"],"Evidence output integrity")
    print("STATUS:",summary["status"])
    print("GRAMMAR REPLAY: 124/124 | LEGACY COMPATIBILITY: 124/124 | CLAIM SPANS: 467/467")
    print("SEMANTIC CHECKS: 60/60 | ADDITIONAL SCOPE CHECKS: 6/6 | S07: 124/124")
    print("CONTROLS:",len(summary["controls"]),"| READER BOUNDARY ABSTENTIONS:",summary["reader_boundary_abstentions"])
    print("FRESH NATIVE QUALIFICATION AND CALLER INTEGRATION: PENDING")
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",output);print("EVIDENCE SHA256:",sha(output.read_bytes()))
if __name__=="__main__":main()

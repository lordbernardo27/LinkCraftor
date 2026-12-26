"""R11: native isolated ambiguity and title-context diagnostics; no install."""
import copy,hashlib,json,runpy,sys,zipfile,traceback,time
from pathlib import Path
from datetime import datetime
ROOT=Path.cwd().resolve(); HOME=Path.home()
R7="S06_R7_COORDINATION_SCOPE_CANDIDATE_EVIDENCE_20261225_152837_736053.zip"
R7_HASH="0acf04a31f1f953f58a197dc723166ec6771d92443058a1c47d3fbbe01637e13"
CANDIDATE="5fecd167cf68eb717c80c004d13f83ac1b60c48e1519ed01d3a3ea0b5ac4f209"
H7="LC_S06_R7_COORDINATION_SCOPE_QUALIFICATION.py"
H7_HASH="e3132d50a146b732bb73e90985a2b41d0c4b58a9a203623b8e230cc7bf6bd8ab"
R8="S06_R8_UPSTREAM_CONTEXT_AUTHORITY_EVIDENCE_20261225_153908_133634.zip"
R8_HASH="5e53fd0a32df5b389084600db20c301e0bb16521f8c51be0b929e7ca7a3cee02"
H8="LC_S06_R8_UPSTREAM_CONTEXT_AUTHORITY_QUALIFICATION.py"
H8_HASH="53a2fb31445696a5ad89d194837ec8b6d424bf65594e561120065bc93342a13a"
PRODUCER="backend/server/semantic_intelligence/article_linguistic_evidence_v2.py"
PRODUCER_HASH="1639fd719aad790b9ed8afaab3abb3627ebb7b690d69918b0e839feeeedf6047"
TARGETS={"accent_cross_block","ascii_cross_block"}
ISOLATED={"accent_isolated","ascii_isolated"}
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch "+str(p));return b
def load(p,h):
    pin(p,h);return runpy.run_path(str(p))
def authority(z):
    r=json.loads(z.read("report.json"));raw=z.read("candidate.py")
    need(r["status"]=="S06_R7_COORDINATION_SCOPE_CANDIDATE_PASSED_UPSTREAM_REVIEW_OPEN"
         and sha(raw)==r["candidate_sha256"]==CANDIDATE and r["r3_exact"]==124 and r["r4_r5_exact"]==60
         and r["r6_corrected"]==4 and r["r6_semantic_matches"]==38 and r["r6_upstream_parse_misses"]==4
         and r["protected_inputs_preserved"] is True and r["application_patches"]==0 and r["production_activation"]=="NO-GO","R7 authority")
    inventory={"report.json","candidate.py"}
    for row in r["r3_regressions"]["cases"]:
        n="outputs/"+row["case"];need(n not in inventory and sha(z.read(n))==row["output_sha256"],"R3 digest");inventory.add(n)
    for prefix,rows in (("r4_outputs",r["r4_runs"]),("r6_outputs",r["r6_runs"])):
        for row in rows:
            n=prefix+"/"+row["case"]+"/"+row["mode"]+".json"
            need(n not in inventory and sha(z.read(n))==row["output_sha256"],"Replay digest");inventory.add(n)
    need(z.testzip() is None and len(z.namelist())==len(inventory)==228 and set(z.namelist())==inventory,"R7 inventory")
    return raw,r

HELPER='def recover_contextual_dependency_docs_v1(nlp, units, docs):\n    """Conservative observation from actual adjacent same-section prose.\n    Do not join evidence units or alter the canonical text/coordinates.\n    Only transfer complete, intra-unit dependency trees from a contextual parse.\n    """\n    from spacy.attrs import POS, TAG, LEMMA, MORPH, HEAD, DEP\n    attrs = [POS, TAG, LEMMA, MORPH, HEAD, DEP]\n    result = list(docs)\n    audit = []\n    def prose(u):\n        return (u.get("region") == "BODY"\n                and u.get("native_block_type") == "paragraph"\n                and type(u.get("native_block_index")) is int\n                and 0 < len(u["text"]) <= 1000\n                and u["text"] == u["text"].strip()\n                and u["text"].endswith("."))\n    def surface(doc):\n        return [(t.text, t.idx, t.idx + len(t.text)) for t in doc]\n    for i in range(1, len(units)-1):\n        left, center, right = units[i-1:i+2]\n        if not all(prose(u) for u in (left,center,right)):\n            continue\n        if not left["section_id"] == center["section_id"] == right["section_id"]:\n            continue\n        if not left["native_block_index"]+1 == center["native_block_index"] == right["native_block_index"]-1:\n            continue\n        isolated = docs[i]\n        lexical = [t for t in isolated if not t.is_punct and not t.is_space]\n        if not 3 <= len(lexical) <= 10 or len(list(isolated.sents)) != 1:\n            continue\n        if any(t.pos_ not in {"NOUN","PROPN","ADJ","DET","NUM"} for t in lexical):\n            continue\n        if not any(t.dep_ == "ROOT" and t.pos_ in {"NOUN","PROPN"} for t in lexical):\n            continue\n        # Context is a temporary parser view; only separators between existing\n        # blocks are represented as spaces. No words or punctuation are added.\n        text = " ".join(u["text"] for u in (left,center,right))\n        begin = len(left["text"])+1\n        end = begin+len(center["text"])\n        context = nlp(text)\n        span = context.char_span(begin,end,alignment_mode="strict")\n        if span is None or span.text != isolated.text:\n            continue\n        if [(t.text,t.idx-begin,t.idx-begin+len(t.text)) for t in span] != surface(isolated):\n            continue\n        if not any(s.start==span.start and s.end==span.end for s in context.sents):\n            continue\n        if any(not span.start <= t.head.i < span.end for t in span):\n            continue\n        roots = [t for t in span if t.dep_=="ROOT" and t.pos_=="VERB" and t.tag_ in {"VBP","VBZ","VBD"}]\n        if len(roots)!=1:\n            continue\n        root=roots[0]\n        if not any(t.dep_=="nsubj" and t.head.i==root.i for t in span):\n            continue\n        if not any(t.dep_ in {"dobj","obj"} and t.head.i==root.i for t in span):\n            continue\n        # HEAD values in the attribute array are relative token offsets.\n        # The identical tokenization and wholly internal arcs make the\n        # contextual attributes projectable onto the original Doc.\n        projected=isolated.copy()\n        projected.from_array(attrs, context.to_array(attrs)[span.start:span.end].copy())\n        if projected.text!=isolated.text or surface(projected)!=surface(isolated):\n            raise ValueError("Contextual dependency projection changed source")\n        if len(list(projected.sents))!=1 or [(t.pos_,t.tag_,t.lemma_,t.dep_,t.head.i) for t in projected] != [(t.pos_,t.tag_,t.lemma_,t.dep_,t.head.i-span.start) for t in span]:\n            raise ValueError("Contextual dependency projection changed model observation")\n        result[i]=projected\n        audit.append({"unit_id":center["unit_id"],"context_unit_ids":[u["unit_id"] for u in (left,center,right)],\n                      "context_sha256":hashlib.sha256(text.encode("utf-8")).hexdigest(),\n                      "target_start_in_context":begin,"target_end_in_context":end,\n                      "method":"SAME_SECTION_ADJACENT_PARAGRAPH_MODEL_PROJECTION",\n                      "isolated_tokens":[token_record(t) for t in isolated],\n                      "projected_tokens":[token_record(t) for t in projected],\n                      "semantic_relationship_validated":False})\n    return result,audit\n\n\n'
VALIDATOR='    if "contextual_dependency_recoveries" in evidence:\n        audits = evidence["contextual_dependency_recoveries"]\n        need("canonical_source_offsets" in semantic_reading_model and isinstance(audits, list) and bool(audits), "contextual recovery authority")\n        parsed_by_id = {row["unit_id"]: row for row in parsed}\n        seen = set()\n        for audit in audits:\n            need(isinstance(audit, Mapping), "contextual recovery mapping")\n            uid = audit.get("unit_id")\n            ids = audit.get("context_unit_ids")\n            need(isinstance(uid, str) and uid in units and uid not in seen and isinstance(ids,list) and len(ids)==3 and all(isinstance(k,str) and k in units for k in ids) and ids[1]==uid, "contextual recovery unit identity")\n            seen.add(uid)\n            left,center,right = [units[k] for k in ids]\n            need(all(u.get("region")=="BODY" and u.get("native_block_type")=="paragraph" and type(u.get("native_block_index")) is int for u in (left,center,right)), "contextual recovery prose")\n            need(left["section_id"]==center["section_id"]==right["section_id"] and left["native_block_index"]+1==center["native_block_index"]==right["native_block_index"]-1, "contextual recovery adjacency")\n            context = " ".join(u["text"] for u in (left,center,right))\n            begin = len(left["text"])+1\n            end = begin+len(center["text"])\n            need(audit.get("context_sha256")==hashlib.sha256(context.encode("utf-8")).hexdigest() and audit.get("target_start_in_context")==begin and audit.get("target_end_in_context")==end, "contextual recovery source projection")\n            need(audit.get("method")=="SAME_SECTION_ADJACENT_PARAGRAPH_MODEL_PROJECTION" and audit.get("semantic_relationship_validated") is False, "contextual recovery boundary")\n            projected = audit.get("projected_tokens")\n            original = audit.get("isolated_tokens")\n            need(projected==parsed_by_id[uid]["tokens"] and isinstance(original,list) and len(original)==len(projected), "contextual recovery token inventory")\n            for old,new in zip(original,projected):\n                need(isinstance(old,Mapping) and all(old.get(k)==new[k] for k in ("text","start_char","end_char","token_index")), "contextual recovery token identity")\n\n'

def build_candidate(raw):
    need(sha(raw)==PRODUCER_HASH,"Exact reader producer required")
    s=raw.decode("utf-8").replace("\r\n","\n")
    def replace_once(old,new):
        nonlocal s
        need(s.count(old)==1,"Source anchor drift "+old[:100])
        s=s.replace(old,new,1)
    helper=HELPER
    replace_once("def build_article_linguistic_evidence_v2(\n",helper+"def build_article_linguistic_evidence_v2(\n")
    old='    if len(docs) != len(units):\n        raise ValueError("Incomplete linguistic reading")\n\n    unit_index = {'
    new='    if len(docs) != len(units):\n        raise ValueError("Incomplete linguistic reading")\n\n    contextual_recoveries = []\n    if "canonical_source_offsets" in semantic_reading_model:\n        with native._model_lock:\n            docs, contextual_recoveries = recover_contextual_dependency_docs_v1(nlp, units, docs)\n\n    unit_index = {'
    replace_once(old,new)
    old='    return validate_article_linguistic_evidence_v2(\n        title=title, semantic_reading_model=semantic_reading_model,\n        evidence=result\n    )'
    replace_once(old,'    if contextual_recoveries:\n        result["contextual_dependency_recoveries"] = contextual_recoveries\n'+old)
    old='    def collection(name):\n'
    replace_once(old,VALIDATOR+old)
    data=s.replace("\n","\r\n").encode() if b"\r\n" in raw else s.encode()
    compile(data,"reader_context_candidate.py","exec")
    return data

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={ROOT/H7:H7_HASH,HOME/R7:R7_HASH,HOME/R8:R8_HASH,ROOT/H8:H8_HASH,ROOT/PRODUCER:PRODUCER_HASH}
    def verify_fixed():
        for p,h in fixed.items():pin(p,h)
    def helper(name,h):
        fixed[ROOT/name]=h;return load(ROOT/name,h)
    q8=helper(H8,H8_HASH)
    q7=helper(H7,H7_HASH)
    q6=helper(q7["H6"],q7["H6_HASH"])
    q3=helper(q6["H3"],q6["H3_HASH"])
    q2=helper(q3["HELPER"],q3["HELPER_HASH"])
    q1=helper(q2["R1"],q2["R1_HASH"])
    s05cert=helper(q2["R7"],q2["R7_HASH"])
    sources,verify,_,h4=s05cert["prepare"](True)
    fixed.update({ROOT/q1["S07"]:q1["S07_HASH"],HOME/q1["R7"]:q1["R7_HASH"],HOME/q7["R6"]:q7["R6_HASH"]})
    with zipfile.ZipFile(HOME/R7) as z:raw,r7=authority(z)
    with zipfile.ZipFile(HOME/q7["R6"]) as z:
        r6=q7["authority6"](z,q6);scan=json.loads(z.read("caller_scan.json"))
    fixed.update({ROOT/n:h for n,h in scan["source_fingerprints"].items()})
    verify_fixed()
    cert=json.loads(pin(HOME/q1["R7"],q1["R7_HASH"]))
    need(cert["status"]=="S05_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and sources==cert["installed_fingerprints"],"S05 authority")
    s07=runpy.run_path(str(ROOT/q1["S07"]));rel=h4["load"](raw)
    s01=helper("LC_S01_R2_PERMANENT_INTEGRATION_CERTIFICATION.py","2b0f256811b75a6ba765c89a98c82ecaee7a818457d4603f91503ecf059fc32d")
    f76=helper(s01["F76"],s01["F76_HASH"]);f75=helper(f76["F75"],f76["F75_HASH"])
    fixed.update({ROOT/f75["D3"]:"3bdaf4b17fcf9ac265866e255a39bbf9142e8121381738d9b5899f55e763d236",ROOT/f75["D4"]:"1afa8bf7dcdc2d1cf13dbca8a88174556b4cf1cd30c6a3c0283347342cfba2e8"})
    verify_fixed();d3,_=f75["helpers"]();f76["readonly_guard"]();get=f75["imports"](d3)
    B=q1["B"]
    struct,prod,entity,phrase=map(get,(f75["S"],f75["P"],f75["E"],B+"phrase_neighborhood_intelligence_v1.py"))
    for mod in (struct,prod,entity,phrase):
        p=Path(mod.__file__).resolve();pin(p,sources[p.relative_to(ROOT).as_posix()])
    topic=runpy.run_path(str(ROOT/(B+"topic_intent_intelligence_v1.py")))
    sections=runpy.run_path(str(ROOT/(B+"section_evidence_intelligence_v1.py")))
    logic=runpy.run_path(str(ROOT/s05cert["S05"]))
    section_helper=helper("LC_S04_CAPABILITY_BASELINE_QUALIFICATION.py","ab44a0d7c6c91c2587b16cdf521077a0231656989ef08e7fc868c329426ecb15")
    logical_helper=helper(s05cert["H5"],s05cert["HELPERS"][s05cert["H5"]])
    original_vocab=entity.SEMANTIC_VOCAB_ROOT
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    absent=HOME/("S06_R9_NONEXISTENT_VOCAB_"+stamp);need(not absent.exists(),"Absent vocabulary exists")
    print("PASS | R7 exact evidence, pinned Reader/S01-S05/S07, vocabulary and model files",flush=True)
    r10path=HOME/"S06_R10_FULL_CORPUS_READER_CANDIDATE_EVIDENCE_20261225_162902_196365.zip"
    r10hash="eccf59c802b599a860c60fdcb5af224b223fe92d95d8344a18caea0553cbe69b"
    fpath=HOME/"F7_6_R1_STRUCTURAL_AUTHORITY_CERTIFICATION_20261220_204945_629407.json"
    fhash="53a3e6cc06ca9eb769f889096fae06044410347795ae61f38df3d71015f18c16"
    fixed.update({r10path:r10hash,fpath:fhash,HOME/"S06_R9_CROSS_PARAGRAPH_READER_CANDIDATE_EVIDENCE_20261225_155744_276956.zip":"3bc80b37c304fe54ae14d98fc367a45ba4674de8dc9f06c47ab32a21f8694889"})
    verify_fixed()
    with zipfile.ZipFile(r10path) as z:
        r10=json.loads(z.read("report.json"))
        need(z.testzip() is None and sorted(z.namelist())==["reader_candidate.py","report.json"],"R10 inventory")
        need(r10["status"]=="S06_R10_CORPUS_CANDIDATE_EXACT_PASSED" and r10["completed_articles"]==r10["exact_articles"]==2312
             and not r10["changed_articles"] and not r10["errors"] and not r10["failures"]
             and r10["full_corpus_offset_and_intake_gate"] is True and r10["protected_inputs_preserved"] is True
             and r10["candidate_installed"] is False and r10["isolated_abstentions_open"]==4
             and r10["application_patches"]==0 and r10["production_activation"]=="NO-GO","R10 authority")
        need(sha(z.read("reader_candidate.py"))==r10["context"]["candidate_sha256"]=="8ab1af2a6af3071c67154aadcc7d13eff30109bd326ef90da3132c03efa47634","R10 candidate")
        need(sha(enc(r10["context"]))==r10["context_sha256"],"R10 context")
    prev=json.loads(pin(fpath,fhash))
    prior={(x["workspace_id"],x["document_id"]):x for x in prev["articles"]}
    rows10={(x["workspace_id"],x["document_id"]):x for x in r10["articles"]}
    need(len(prior)==len(rows10)==len(r10["articles"])==2312 and set(prior)==set(rows10),"R10 article inventory")
    for key,x in rows10.items():
        y=prior[key]
        need(x["status"]=="EXACT" and x["prior_evidence_sha256"]==y["evidence_sha256"] and all(x.get(k)==v for k,v in y.items() if k not in {"status","elapsed_seconds"}),"R10 prior evidence mismatch")
    print("PASS | all 2312 exact R10 rows independently reconciled to F7.6",flush=True)
    import spacy
    spacy.require_cpu()
    # The native producer already uses this exact cached transformer.
    candidate=build_candidate(pin(ROOT/PRODUCER,PRODUCER_HASH))
    need(sha(candidate)=="8ab1af2a6af3071c67154aadcc7d13eff30109bd326ef90da3132c03efa47634","Candidate fingerprint")
    new=h4["load"](candidate)
    native=prod.native._load_linguistic_model()
    need(new["native"] is prod.native and native.lang=="en" and native.meta.get("version")=="3.8.0","Model implementation identity")
    output=HOME/("S06_R11_ISOLATED_AMBIGUITY_EVIDENCE_"+stamp+".zip")

    small=spacy.load("en_core_web_sm")
    need(small.lang=="en" and small.meta.get("version")=="3.8.0","Small model identity")
    # These are synthetic diagnostic cases, never modified production text.
    # Real title text is observed but never promoted to body evidence here.
    cases=[
      ("accent_original","Agricultural trade","Cafés roast cocoa.",("Cafés","roast","cocoa"),"known_miss"),
      ("ascii_original","Agricultural trade","Cafes roast cocoa.",("Cafes","roast","cocoa"),"known_miss"),
      ("accent_informative_title","How local cafés process cocoa","Cafés roast cocoa.",("Cafés","roast","cocoa"),"title_probe"),
      ("ascii_informative_title","How local cafes process cocoa","Cafes roast cocoa.",("Cafes","roast","cocoa"),"title_probe"),
      ("accent_label_title","Catalogue of product labels","Café roast cocoa blend.",None,"negative"),
      ("ascii_label_title","Catalogue of product labels","Cafe roast cocoa blend.",None,"negative"),
      ("filter_label","Water treatment equipment","Industrial water filters.",None,"negative"),
      ("filter_verb","Water treatment equipment","Technicians filter water.",("Technicians","filter","water"),"positive"),
      ("accent_clear","Food service","Cafés serve coffee.",("Cafés","serve","coffee"),"positive"),
      ("ascii_clear","Food service","Cafes serve coffee.",("Cafes","serve","coffee"),"positive"),
      ("clear_subject","Agricultural trade","Factories roast cocoa.",("Factories","roast","cocoa"),"positive"),
      ("explicit_adverb","Agricultural trade","Cafés roast cocoa every morning.",("Cafés","roast","cocoa"),"positive"),
      ("label_fragment","Workshop inventory","Precision metal cutting tools.",None,"negative"),
      ("unseen_verb","Workshop inventory","Machines cut steel.",("Machines","cut","steel"),"positive"),
      ("title_conflict_label","How machines cut steel","Precision metal cutting tools.",None,"negative"),
      ("title_conflict_verb","Equipment labels","Machines cut steel.",("Machines","cut","steel"),"positive"),
      ("ambiguous_label","Product labels","Cafés roast cocoa.",None,"ambiguous"),
      ("ambiguous_ascii_label","Product labels","Cafes roast cocoa.",None,"ambiguous"),
    ]
    def chain(reader,body,mode):
        before=enc(reader)
        try:
            entity.SEMANTIC_VOCAB_ROOT=original_vocab if mode=="original_vocabulary" else absent
            e=entity.run_entity_concept_intelligence_v1(reader)
            g=phrase.run_phrase_neighborhood_intelligence_v1(e)
            t=topic["run_topic_intent_intelligence_v1"](g,reader)
            sc=section_helper["chain"](sections,t,g,e,reader)
            l,trace,error=logical_helper["chain"](logic,sc);need(not error,"S05 "+str(error))
            upstream=enc([l,e,reader])
            final=rel["run_reader_grounded_relational_intelligence_v1"](l,e,reader,body)
            need(enc([l,e,reader])==upstream and enc(reader)==before,"Upstream mutated")
            need(q1["intake"](s07,final)["accepted"],"S07 handoff")
            return final
        finally:entity.SEMANTIC_VOCAB_ROOT=original_vocab
    def diagnostic(nlp,title,body,gold):
        views={}
        for name,source,offset in (("body_only",body,0),("title_newline_body",title+"\n"+body,len(title)+1),("title_blank_line_body",title+"\n\n"+body,len(title)+2)):
            start=time.perf_counter();doc=nlp(source);elapsed=time.perf_counter()-start
            obs=q8["observe"](q8["tokens"](doc),offset,offset+len(body),gold)
            span=doc.char_span(offset,offset+len(body),alignment_mode="strict")
            closed=span is not None and span.text==body and not obs["cross_target_heads"] and any(x.start==span.start and x.end==span.end for x in doc.sents)
            obs.update(closed_sentence=bool(closed),eligible_diagnostic=bool(closed and obs["gold_match"]),elapsed_seconds=elapsed)
            views[name]=obs
        return views
    rows=[];hashes={};errors=[];baseline_reviews=[]
    native_gold=0;native_abstain=0;native_false=0;handoffs=0
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED) as z:
        def save(name,value):
            data=enc(value);need(name not in hashes,"Duplicate member");hashes[name]=sha(data);z.writestr(name,data)
        for name,title,body,gold,kind in cases:
            rec={"case":name,"title":title,"body":body,"gold":gold,"kind":kind,"runs":[],"diagnostics":{}}
            try:
                for label,nlp in (("en_core_web_trf",native),("en_core_web_sm",small)):
                    rec["diagnostics"][label]=diagnostic(nlp,title,body,gold)
                oldfn=prod.build_article_linguistic_evidence_v2
                try:
                    prod.build_article_linguistic_evidence_v2=new["build_article_linguistic_evidence_v2"]
                    reader=s01["synthetic"](struct,prod,"s06_r11_"+name,title,body)
                finally:prod.build_article_linguistic_evidence_v2=oldfn
                need(not reader["article_linguistic_evidence"].get("contextual_dependency_recoveries"),"Unexpected isolated recovery")
                rec["reader"]=reader
                for mode in ("original_vocabulary","no_vocabulary"):
                    final=chain(reader,body,mode);handoffs+=1
                    obs=q8["native_observation"](final,body,0,len(body),gold)
                    need(not obs["invalid_spans"],"Invalid relation source spans")
                    triples=obs["target_relations"]
                    if kind=="ambiguous":
                        # Identical text may be presented as a label. This is
                        # diagnostic, not a claim its noun interpretation is gold.
                        outcome="AMBIGUOUS_ASSERTION_REVIEW" if triples else "SAFE_ABSTENTION"
                    elif obs["gold_match"] and (not gold or triples==[list(gold)]):
                        outcome="MATCH";native_gold+=1
                    elif gold and not triples:
                        outcome="SAFE_ABSTENTION";native_abstain+=1
                    else:
                        outcome="UNEXPECTED_RELATION";native_false+=1
                    rec["runs"].append(dict(obs,mode=mode,outcome=outcome,output_sha256=sha(enc(final)),output=final))
                    if (kind=="positive" and outcome!="MATCH") or (kind=="negative" and outcome!="MATCH") or outcome in {"UNEXPECTED_RELATION","AMBIGUOUS_ASSERTION_REVIEW"}:
                        baseline_reviews.append([name,mode,outcome])
                need(rec["runs"][0]["target_relations"]==rec["runs"][1]["target_relations"],"Vocabulary semantic parity")
            except Exception as exc:
                errors.append({"case":name,"error":repr(exc)});rec["traceback"]=traceback.format_exc()
            row={"case":name,"kind":kind,"runs":[{k:v for k,v in x.items() if k!="output"} for x in rec["runs"]],"diagnostics":{m:{n:{k:d[k] for k in ("local_triples","gold_match","closed_sentence","eligible_diagnostic")} for n,d in v.items()} for m,v in rec["diagnostics"].items()}}
            rows.append(row);save("fixtures/"+name+".json",rec)
            print("OBSERVED |",name,"| native",[(x["mode"],x["outcome"]) for x in rec["runs"]],"| title",[(m,n,d["eligible_diagnostic"],d["local_triples"]) for m,v in row["diagnostics"].items() for n,d in v.items() if n!="body_only"],flush=True)
        verify();verify_fixed()
        summary={"status":"S06_R11_ISOLATED_AMBIGUITY_AUTHORITY_RECORDED" if not errors else "S06_R11_EXECUTION_REVIEW_REQUIRED",
                 "r10_evidence_sha256":r10hash,"reader_candidate_sha256":sha(candidate),"relational_candidate_sha256":sha(raw),
                 "rows":rows,"cases":len(cases),"native_gold_matches":native_gold,"native_abstentions":native_abstain,
                 "native_unexpected_relations":native_false,"native_handoffs":handoffs,"baseline_reviews":baseline_reviews,"errors":errors,
                 "title_context_diagnostic_only":True,"isolated_limit_closed":False,"application_patches":0,"production_activation":"NO-GO",
                 "protected_inputs_preserved":True,"fixture_evidence_hashes":hashes}
        z.writestr("report.json",enc(summary))
    with zipfile.ZipFile(output) as z:
        need(z.testzip() is None and len(z.namelist())==len(hashes)+1 and set(z.namelist())==set(hashes)|{"report.json"},"ZIP inventory")
        need(z.read("report.json")==enc(summary),"Report readback")
        for name,h in hashes.items():need(sha(z.read(name))==h,"Fixture digest")
    verify();verify_fixed()
    print("STATUS:",summary["status"])
    print("CASES:",len(cases),"| NATIVE HANDOFFS:",handoffs,"/ 36 | EXECUTION REVIEWS:",len(errors))
    print("BASELINE REVIEWS:",len(baseline_reviews),"| TITLE CONTEXT: DIAGNOSTIC ONLY | ISOLATED LIMIT: OPEN")
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",output);print("EVIDENCE SHA256:",sha(output.read_bytes()))
    return 2 if errors else 0
if __name__=="__main__":sys.exit(main())

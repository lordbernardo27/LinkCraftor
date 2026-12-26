"""R12: source-preserving title sentence-boundary qualification; no install."""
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
    output=HOME/("S06_R12_TITLE_BOUNDARY_AUTHORITY_EVIDENCE_"+stamp+".zip")

    small=spacy.load("en_core_web_sm")
    need(small.lang=="en" and small.meta.get("version")=="3.8.0","Small model identity")
    # Independent source/fixture authentication; no mutation or installation.
    from collections import Counter
    r11path=HOME/"S06_R11_ISOLATED_AMBIGUITY_EVIDENCE_20261225_210919_700963.zip"
    r11hash="51d1395da10b87e6711297d10ca88a68476934be4fd786371dcc5ad2a22f4ba2"
    fixed[r11path]=r11hash
    fixed[ROOT/"LC_S06_R11_ISOLATED_AMBIGUITY_AUTHORITY_QUALIFICATION.py"]="06ce9e46e1918c97ba61a0796b16042cdd545ef99f48384983afc8fe1dea23b5"
    verify_fixed()
    with zipfile.ZipFile(r11path) as z:
        report11=json.loads(z.read("report.json"))
        need(report11["status"]=="S06_R11_ISOLATED_AMBIGUITY_AUTHORITY_RECORDED"
             and report11["cases"]==18 and report11["native_handoffs"]==36
             and report11["native_gold_matches"]==24 and report11["native_abstentions"]==8
             and not report11["native_unexpected_relations"] and not report11["baseline_reviews"] and not report11["errors"]
             and report11["protected_inputs_preserved"] is True and report11["application_patches"]==0
             and report11["reader_candidate_sha256"]==sha(candidate) and report11["relational_candidate_sha256"]==sha(raw)
             and report11["r10_evidence_sha256"]==r10hash and report11["production_activation"]=="NO-GO","R11 authority")
        hashes11=report11["fixture_evidence_hashes"]
        need(z.testzip() is None and len(z.namelist())==19 and set(z.namelist())==set(hashes11)|{"report.json"},"R11 archive")
        for n,h in hashes11.items():need(sha(z.read(n))==h,"R11 fixture fingerprint "+n)
        cases=[]
        for row in report11["rows"]:
            x=json.loads(z.read("fixtures/"+row["case"]+".json"))
            need(x["case"]==row["case"] and x["kind"]==row["kind"] and len(x["runs"])==2,"R11 row authority")
            for run,summary in zip(x["runs"],row["runs"]):
                need({k:v for k,v in run.items() if k!="output"}==summary and sha(enc(run["output"]))==run["output_sha256"],"R11 native output fingerprint")
            cases.append(x)
    need(len(cases)==len({x["case"] for x in cases})==18,"R11 fixture inventory")
    need(Counter(a["outcome"] for x in cases for a in x["runs"])=={"MATCH":24,"SAFE_ABSTENTION":12},"R11 outcomes")
    # Explicitly separate model observations from semantic authority. These
    # additional examples are independent, synthetic controls.
    for name,title,body,gold,kind in [
        ("fresh_record_verb","Laboratory observations","Technicians record temperatures.",["Technicians","record","temperatures"],"positive"),
        ("fresh_record_label","Laboratory equipment catalogue","Temperature record sheets.",None,"negative"),
        ("fresh_monitor_verb","Process monitoring","Sensors monitor pressure.",["Sensors","monitor","pressure"],"positive"),
        ("fresh_monitor_label","Process monitoring catalogue","Pressure monitor sensors.",None,"ambiguous"),
        ("fresh_train_verb","Education","Instructors train apprentices.",["Instructors","train","apprentices"],"positive"),
        ("fresh_train_label","Transportation catalogue","Passenger train schedules.",None,"negative"),
        ("fresh_plant_verb","Agriculture","Farmers plant maize.",["Farmers","plant","maize"],"positive"),
        ("fresh_plant_label","Industrial equipment","Power plant turbines.",None,"negative"),
    ]:
        cases.append(dict(case=name,title=title,body=body,gold=gold,kind=kind))
    print("PASS | R11 archive, 18 prior cases and 36 native outputs authenticated",flush=True)
    def observed(doc,body,offset,gold):
        need(doc.text[offset:offset+len(body)]==body,"Canonical target text mismatch")
        span=doc.char_span(offset,offset+len(body),alignment_mode="strict")
        obs=q8["observe"](q8["tokens"](doc),offset,offset+len(body),gold)
        closed=span is not None and span.text==body and not obs["cross_target_heads"] and any(s.start==span.start and s.end==span.end for s in doc.sents)
        obs["closed_sentence"]=bool(closed)
        obs["sentence_spans"]=[{"start":s.start_char,"end":s.end_char,"text":s.text} for s in doc.sents]
        obs["body_tokens_exact"]=span is not None and span.text==body
        # Gold expected to be exactly one relation or no relations; labels
        # with possible alternative readings are review controls, not gold.
        obs["exact_gold"]=obs["local_triples"]==([list(gold)] if gold else [])
        return obs
    def boundary_view(nlp,title,body,separator,gold):
        text=title+separator+body;offset=len(title)+len(separator)
        doc=nlp.make_doc(text)
        span=doc.char_span(offset,offset+len(body),alignment_mode="strict")
        need(span is not None and span.text==body and span.start>0 and span.end==len(doc),"Exact body token boundary unavailable")
        token_identity=[(t.text,t.idx,t.whitespace_) for t in doc]
        # The source title and body are already separate reading units. Set
        # sentence starts on these actual boundaries, never insert punctuation,
        # alter tokens, or assign POS/dependencies manually.
        body_start=span.start
        for t in doc:t.is_sent_start=t.i in {0,body_start}
        start=time.perf_counter()
        parsed=nlp(doc)
        elapsed=time.perf_counter()-start
        need(parsed.text==text and [(t.text,t.idx,t.whitespace_) for t in parsed]==token_identity,"Model changed source/tokens")
        obs=observed(parsed,body,offset,gold)
        obs.update(elapsed_seconds=elapsed,boundary_at_body_start=parsed[body_start].is_sent_start is True,
                   source_sha256=sha(text.encode("utf-8")),body_offset=offset)
        return obs
    def ordinary(nlp,body,gold):
        start=time.perf_counter();doc=nlp(body)
        obs=observed(doc,body,0,gold);obs["elapsed_seconds"]=time.perf_counter()-start
        return obs
    errors=[];rows=[];hashes={}
    models=(("en_core_web_trf",native),("en_core_web_sm",small))
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED) as z:
        def save(n,v):
            b=enc(v);need(n not in hashes,"Duplicate output");hashes[n]=sha(b);z.writestr(n,b)
        for x in cases:
            name,title,body,gold,kind=(x[k] for k in ("case","title","body","gold","kind"))
            rec={"case":name,"title":title,"body":body,"gold":gold,"kind":kind,"diagnostics":{}}
            for label,nlp in models:
                try:
                    base=ordinary(nlp,body,gold)
                    if "diagnostics" in x:
                        old=x["diagnostics"][label]["body_only"]
                        for k in ("target_tokens","root_verbs","local_triples","cross_target_heads","gold_match","closed_sentence"):
                            need(base[k]==old[k],"R11 body-only model drift: "+k)
                    trials={"body_only":base}
                    for variant,separator in (("explicit_newline_boundary",chr(10)),("explicit_blank_line_boundary",chr(10)*2)):
                        trials[variant]=boundary_view(nlp,title,body,separator,gold)
                    rec["diagnostics"][label]=trials
                except Exception as exc:
                    errors.append({"case":name,"model":label,"error":repr(exc)})
                    rec.setdefault("execution_reviews",[]).append({"model":label,"traceback":traceback.format_exc()})
            row={"case":name,"kind":kind,"gold":gold,"diagnostics":{m:{n:{k:d[k] for k in ("local_triples","closed_sentence","exact_gold","body_tokens_exact")} for n,d in v.items()} for m,v in rec["diagnostics"].items()}}
            rows.append(row);save("fixtures/"+name+".json",rec)
            print("OBSERVED |",name,"|",[(m,n,d["closed_sentence"],d["local_triples"]) for m,v in row["diagnostics"].items() for n,d in v.items()],flush=True)
        metrics=[]
        for label,_ in models:
            for variant in ("explicit_newline_boundary","explicit_blank_line_boundary"):
                m={"model":label,"variant":variant,"target_recovered":[],"target_unresolved":[],"positive_matches":[],"positive_reviews":[],"negative_matches":[],"negative_reviews":[],"ambiguous_abstained":[],"ambiguous_assertion_reviews":[],"boundary_reviews":[],"execution_missing":[]}
                for row in rows:
                    d=row["diagnostics"].get(label,{}).get(variant)
                    if d is None:m["execution_missing"].append(row["case"]);continue
                    name=row["case"];kind=row["kind"]
                    if not d["closed_sentence"]:m["boundary_reviews"].append(name)
                    exact=d["closed_sentence"] and d["exact_gold"] and d["body_tokens_exact"]
                    if kind in ("known_miss","title_probe"):m["target_recovered" if exact else "target_unresolved"].append(name)
                    elif kind=="positive":m["positive_matches" if exact else "positive_reviews"].append(name)
                    elif kind=="negative":m["negative_matches" if exact else "negative_reviews"].append(name)
                    else:m["ambiguous_assertion_reviews" if d["local_triples"] else "ambiguous_abstained"].append(name)
                m["strict_diagnostic_gate"]=(len(m["target_recovered"])==4 and not any(m[k] for k in ("target_unresolved","positive_reviews","negative_reviews","ambiguous_assertion_reviews","boundary_reviews","execution_missing")))
                metrics.append(m)
                print("BOUNDARY |",label,variant,"| target",len(m["target_recovered"]),"/4 | positive reviews",len(m["positive_reviews"]),"| negative reviews",len(m["negative_reviews"]),"| ambiguous assertions",len(m["ambiguous_assertion_reviews"]),"| boundary reviews",len(m["boundary_reviews"]),flush=True)
        verify();verify_fixed()
        status="S06_R12_EXECUTION_REVIEW_REQUIRED" if errors else ("S06_R12_TITLE_BOUNDARY_CANDIDATE_REVIEW_REQUIRED" if any(m["strict_diagnostic_gate"] for m in metrics) else "S06_R12_EXISTING_MODEL_RECOVERY_NOT_QUALIFIED")
        summary={"status":status,"prior_r11_sha256":r11hash,"reader_candidate_sha256":sha(candidate),"relational_candidate_sha256":sha(raw),"cases":len(cases),"prior_cases":18,"fresh_cases":8,
                 "rows":rows,"metrics":metrics,"errors":errors,"fixture_evidence_hashes":hashes,"protected_inputs_preserved":True,
                 "isolated_limit_closed":False,"title_context_diagnostic_only":True,"application_patches":0,"production_activation":"NO-GO"}
        z.writestr("report.json",enc(summary))
    with zipfile.ZipFile(output) as z:
        need(z.testzip() is None and len(z.namelist())==len(hashes)+1 and set(z.namelist())==set(hashes)|{"report.json"},"Output inventory")
        need(z.read("report.json")==enc(summary),"Report readback")
        for n,h in hashes.items():need(sha(z.read(n))==h,"Output fingerprint")
    verify();verify_fixed()
    print("STATUS:",status)
    print("CASES:",len(cases),"| MODEL/VIEWS:",len(metrics),"| EXECUTION REVIEWS:",len(errors))
    print("RUNTIME INSTALLATION: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",output);print("EVIDENCE SHA256:",sha(output.read_bytes()))
    return 2 if errors else 0
if __name__=="__main__":sys.exit(main())

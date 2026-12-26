"""R9: qualify an isolated cross-paragraph reader candidate; no install."""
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
    import spacy
    spacy.require_cpu()
    # The native producer already uses this exact cached transformer.
    candidate=build_candidate(pin(ROOT/PRODUCER,PRODUCER_HASH))
    need(sha(candidate)=="8ab1af2a6af3071c67154aadcc7d13eff30109bd326ef90da3132c03efa47634","Candidate fingerprint")
    new=h4["load"](candidate)
    native=prod.native._load_linguistic_model()
    need(new["native"] is prod.native and native.lang=="en" and native.meta.get("version")=="3.8.0","Model implementation identity")
    output=HOME/("S06_R9_CROSS_PARAGRAPH_READER_CANDIDATE_EVIDENCE_"+stamp+".zip")
    # Authenticate every fixture before executing it.
    with zipfile.ZipFile(HOME/R8) as z8:
        r8=json.loads(z8.read("report.json"))
        hashes=r8["fixture_evidence_hashes"]
        need(r8["status"]=="S06_R8_UPSTREAM_CONTEXT_AUTHORITY_RECORDED" and r8["r7_evidence_sha256"]==R7_HASH
             and r8["candidate_sha256"]==CANDIDATE and r8["native_matches"]==24 and r8["native_reviews"]==8
             and r8["execution_reviews"]==0 and r8["protected_inputs_preserved"] is True and r8["application_patches"]==0
             and r8["production_activation"]=="NO-GO","R8 authority")
        need(z8.testzip() is None and len(z8.namelist())==17 and set(z8.namelist())==set(hashes)|{"report.json"},"R8 inventory")
        for key,h in hashes.items():need(sha(z8.read(key))==h,"R8 digest "+key)
        cases8={name:json.loads(z8.read("fixtures/"+name+".json")) for name,*_ in q8["CASES"]}
    with zipfile.ZipFile(HOME/q7["R6"]) as z6:
        fixtures6={(name,mode):json.loads(z6.read("fixtures/"+name+"/"+mode+".json")) for name,*_ in q6["P"] for mode in ("original_vocabulary","no_vocabulary")}
    print("PASS | R8 exact fixture inventory and candidate source fingerprint",flush=True)
    def build(reader):
        model=reader["semantic_reading_model"]
        # Title is obtained from the exact certified reading unit.
        title=reader["article_linguistic_evidence"]["reading_units"][0]["text"]
        before=enc(model)
        baseline=prod.build_article_linguistic_evidence_v2(title=title,semantic_reading_model=model)
        candidate_ev=new["build_article_linguistic_evidence_v2"](title=title,semantic_reading_model=model)
        need(enc(model)==before,"Reading model changed")
        need(baseline==reader["article_linguistic_evidence"],"Installed reader replay differs from authority")
        for field in ("reading_units","heading_mappings","blank_blocks","canonical_offset_evidence"):
            need(baseline[field]==candidate_ev[field],"Canonical source changed "+field)
        audits=candidate_ev.get("contextual_dependency_recoveries",[])
        changed={a["unit_id"] for a in audits}
        need(len(changed)==len(audits),"Duplicate recovery")
        old_units={u["unit_id"]:u for u in baseline["linguistic_units"]}
        new_units={u["unit_id"]:u for u in candidate_ev["linguistic_units"]}
        need(set(old_units)==set(new_units),"Unit inventory")
        need({uid for uid in old_units if old_units[uid]!=new_units[uid]}==changed,"Unexplained linguistic unit change")
        c=copy.deepcopy(reader);c["article_linguistic_evidence"]=candidate_ev
        return c,audits
    def chain(reader,body,mode):
        before=enc(reader)
        try:
            entity.SEMANTIC_VOCAB_ROOT=original_vocab if mode=="original_vocabulary" else absent
            e=entity.run_entity_concept_intelligence_v1(reader)
            g=phrase.run_phrase_neighborhood_intelligence_v1(e)
            t=topic["run_topic_intent_intelligence_v1"](g,reader)
            sc=section_helper["chain"](sections,t,g,e,reader)
            l,trace,error=logical_helper["chain"](logic,sc);need(not error,"S05 "+str(error))
            upstream=enc([l,e,reader]);final=rel["run_reader_grounded_relational_intelligence_v1"](l,e,reader,body)
            need(enc([l,e,reader])==upstream and enc(reader)==before,"Upstream mutated")
            need(q1["intake"](s07,final)["accepted"],"S07 handoff")
            return l,final
        finally:entity.SEMANTIC_VOCAB_ROOT=original_vocab
    def outside(result,a,b):
        triples=[]
        for c in result["relational_candidates"]:
            if c.get("relation_validated") is not True or c.get("is_representative_relation") is not True:continue
            g=c["grammar_evidence"]
            if not a<=g["predicate"]["article_start_char"]<b:
                triples.append(tuple((g[k]["article_start_char"],g[k]["article_end_char"],g[k]["text"]) for k in ("subject","predicate","object")))
        return sorted(triples)
    rows=[];digests={};controls=[];review_count=0
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED) as out,zipfile.ZipFile(HOME/R7) as z7:
        def save(name,value):
            data=enc(value);need(name not in digests,"Duplicate member");digests[name]=sha(data);out.writestr(name,data)
        for case,x in cases8.items():
            row={"group":"R8","case":case,"runs":[]};record={"case":case}
            try:
                reader,audits=build(x["reader"]);record["reader"]=reader;row["recoveries"]=len(audits)
                need((len(audits)==1 if case in TARGETS else not audits),"Unexpected contextual recovery count")
                if case not in TARGETS:need(reader==x["reader"],"Unchanged reader must remain exact")
                a,b=x["target_span"]
                if case in TARGETS:
                    uid=audits[0]["unit_id"]
                    unit=next(u for u in reader["article_linguistic_evidence"]["reading_units"] if u["unit_id"]==uid)
                    need(unit["text"]==x["target"],"Recovered wrong unit")
                    title=reader["article_linguistic_evidence"]["reading_units"][0]["text"]
                    for kind in ("wrong_hash","missing_context_unit","changed_projected_token"):
                        bad=copy.deepcopy(reader["article_linguistic_evidence"]);au=bad["contextual_dependency_recoveries"][0]
                        if kind=="wrong_hash":au["context_sha256"]="0"*64
                        elif kind=="missing_context_unit":au["context_unit_ids"].pop()
                        else:au["projected_tokens"][0]["text"]="INVALID"
                        try:new["validate_article_linguistic_evidence_v2"](title=title,semantic_reading_model=reader["semantic_reading_model"],evidence=bad)
                        except ValueError:controls.append({"case":case,"name":kind,"rejected":True})
                        else:raise RuntimeError("Context audit tamper accepted "+kind)
                    # Boundary eligibility tests use in-memory copies only; no
                    # fabricated unit is passed into the actual reader pipeline.
                    units=reader["article_linguistic_evidence"]["reading_units"]
                    docs=list(native.pipe([u["text"] for u in units],batch_size=8,n_process=1))
                    idx=next(j for j,u in enumerate(units) if u["unit_id"]==uid)
                    for kind in ("different_section","heading","nonadjacent"):
                        altered=copy.deepcopy(units)
                        if kind=="different_section":altered[idx-1]["section_id"]="NEGATIVE_CONTROL"
                        elif kind=="heading":altered[idx-1]["region"]="HEADING"
                        else:altered[idx-1]["native_block_index"]-=1
                        result,found=new["recover_contextual_dependency_docs_v1"](native,altered,docs)
                        need(not found and all(a is b for a,b in zip(result,docs)),"Boundary recovery accepted "+kind)
                        controls.append({"case":case,"name":kind,"rejected":True})
                for old in x["native_runs"]:
                    mode=old["mode"];l,final=chain(reader,x["body"],mode)
                    obs=q8["native_observation"](final,x["body"],a,b,x["expected"])
                    need(not obs["invalid_spans"],"Invalid canonical relation span")
                    if case in TARGETS:
                        need(obs["gold_match"] and obs["target_relations"]==[x["expected"]] and outside(final,a,b)==outside(old["output"],a,b),"Target correction or outside relation regression")
                        status="RECOVERED"
                    else:
                        need(final==old["output"],"Unmodified R8 output changed")
                        status="UPSTREAM_ABSTENTION" if case in ISOLATED else "EXACT"
                        need(obs["gold_match"]==(case not in ISOLATED),"Unexpected R8 semantic result")
                    row["runs"].append(dict(obs,mode=mode,status=status,output_sha256=sha(enc(final))))
                    record[mode]={"logical":l,"output":final}
                row["status"]="PASS"
            except Exception as exc:
                row.update(status="REVIEW",error=repr(exc));record["traceback"]=traceback.format_exc();review_count+=1
            rows.append(row);record["observation"]=row;save("r8/"+case+".json",record)
            print(row["status"],"| R8",case,"| recoveries=",row.get("recoveries"),"| runs",[(r["mode"],r["status"]) for r in row["runs"]],row.get("error",""),flush=True)
        # Rebuild reader evidence and replay every previous R6 case through exact R7.
        for name,*_ in q6["P"]:
            row={"group":"R6","case":name,"runs":[]};record={}
            try:
                first=fixtures6[(name,"original_vocabulary")]
                reader,audits=build(first["reader"])
                need(not audits and reader==first["reader"],"R6 reader regression")
                for mode in ("original_vocabulary","no_vocabulary"):
                    x=fixtures6[(name,mode)];need(x["reader"]==first["reader"],"R6 mode reader identity")
                    l,final=chain(reader,x["body"],mode)
                    prior=json.loads(z7.read("r6_outputs/"+name+"/"+mode+".json"))
                    need(final==prior,"R6 output regression")
                    row["runs"].append({"mode":mode,"status":"EXACT","output_sha256":sha(enc(final))})
                    record[mode]=final
                row["status"]="PASS"
            except Exception as exc:
                row.update(status="REVIEW",error=repr(exc));record["traceback"]=traceback.format_exc();review_count+=1
            rows.append(row);record["observation"]=row;save("r6/"+name+".json",record)
            print(row["status"],"| R6",name,row.get("error",""),flush=True)
        # Four genuine article snapshots from the exact S01 qualification.
        realfile,realhash=q3["ARCHIVES"]["s01"]
        fixed[HOME/realfile]=realhash;pin(HOME/realfile,realhash)
        with zipfile.ZipFile(HOME/realfile) as z:
            names=sorted(n for n in z.namelist() if n.startswith("uucd_") and n.endswith("/reader.json"))
            need(len(names)==4,"Real article authority inventory")
            for name in names:
                row={"group":"REAL_READER","case":name,"runs":[]};record={}
                try:
                    r=json.loads(z.read(name));newreader,audits=build(r)
                    row["recoveries"]=len(audits)
                    need(not audits and newreader==r,"Real article reader change requires dedicated review")
                    row["status"]="PASS"
                except Exception as exc:
                    row.update(status="REVIEW",error=repr(exc));record["traceback"]=traceback.format_exc();review_count+=1
                rows.append(row);record["observation"]=row;save("real/"+name,record)
                print(row["status"],"| ACTUAL READER",name,row.get("error",""),flush=True)
        verify();verify_fixed()
        recovered=sum(v["status"]=="RECOVERED" for r in rows for v in r["runs"])
        abstained=sum(v["status"]=="UPSTREAM_ABSTENTION" for r in rows for v in r["runs"])
        passed=review_count==0 and recovered==4 and abstained==4 and len(controls)==12 and len(rows)==41
        summary={"status":"S06_R9_CROSS_PARAGRAPH_READER_CANDIDATE_PASSED_ISOLATED_LIMIT_OPEN" if passed else "S06_R9_TARGETED_REVIEW_REQUIRED",
                 "r8_evidence_sha256":R8_HASH,"r7_candidate_sha256":CANDIDATE,"reader_candidate_sha256":sha(candidate),"reader_original_sha256":PRODUCER_HASH,
                 "rows":rows,"controls":controls,"recovered_runs":recovered,"isolated_abstentions":abstained,"reviews":review_count,
                 "reader_full_corpus_requalification_pending":True,"caller_integration_pending":True,"protected_inputs_preserved":True,
                 "fixture_evidence_hashes":digests,"application_patches":0,"production_activation":"NO-GO"}
        out.writestr("reader_candidate.py",candidate);out.writestr("report.json",enc(summary))
    with zipfile.ZipFile(output) as z:
        need(z.testzip() is None and set(z.namelist())==set(digests)|{"reader_candidate.py","report.json"} and len(z.namelist())==len(digests)+2,"ZIP inventory")
        need(z.read("reader_candidate.py")==candidate and z.read("report.json")==enc(summary),"Candidate/report readback")
        for n,h in digests.items():need(sha(z.read(n))==h,"Evidence readback "+n)
    verify();verify_fixed()
    print("STATUS:",summary["status"])
    print("R8 TARGET RECOVERED:",recovered,"/4 | ISOLATED ABSTENTIONS:",abstained,"/4 | REAL READER CASES: 4 | REVIEW:",review_count)
    print("CONTROLS:",len(controls),"/12 | APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",output);print("EVIDENCE SHA256:",sha(output.read_bytes()))
    return 0 if passed else 2
if __name__=="__main__":sys.exit(main())

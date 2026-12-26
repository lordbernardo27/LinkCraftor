"""R13: actual canonical reader to S06 chain qualification and current caller authority. No installation or runtime dispatch."""
import hashlib,json,runpy,sys,zipfile,traceback,os,time
from pathlib import Path
from datetime import datetime
ROOT=Path.cwd().resolve(); HOME=Path.home()
R9="S06_R9_CROSS_PARAGRAPH_READER_CANDIDATE_EVIDENCE_20261225_155744_276956.zip"
R9_HASH="3bc80b37c304fe54ae14d98fc367a45ba4674de8dc9f06c47ab32a21f8694889"
CANDIDATE_HASH="8ab1af2a6af3071c67154aadcc7d13eff30109bd326ef90da3132c03efa47634"
PROD="backend/server/semantic_intelligence/article_linguistic_evidence_v2.py"
OLD_HASH="1639fd719aad790b9ed8afaab3abb3627ebb7b690d69918b0e839feeeedf6047"
F76="LC_F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION.py"
F76_HASH="717c1864dd64bb4e924194850fe96a0fc3da29c96623f772c4ffaf0d499537bb"
F76R1="LC_F7_6_R1_STRUCTURAL_AUTHORITY_CERTIFICATION.py"
F76R1_HASH="a0096c09665e5005194a3cfd23d4f735f18dfa13e3a5434a39daf0ab1c8aa12d"
F76_REPORT="F7_6_R1_STRUCTURAL_AUTHORITY_CERTIFICATION_20261220_204945_629407.json"
F76_REPORT_HASH="53a3e6cc06ca9eb769f889096fae06044410347795ae61f38df3d71015f18c16"
S05="LC_S05_R7_PERMANENT_INTEGRATION_CERTIFICATION.py"
S05_HASH="666d8a42a8c33a7bc4acec631f14574b567819d703697ab5c957566bc513acb7"
S05_REPORT="S05_R7_PERMANENT_INTEGRATION_CERTIFICATION_20261224_144127_197183.json"
S05_REPORT_HASH="49c13f8e49970e80f7d9848e704b3ce07c0165d707867f9cbe9358dc1adad0ea"
MANIFEST="F7_QUALIFIED_CORPUS_EXECUTION_MANIFEST_20261215_222701_573161.json"
MANIFEST_HASH="3a1519b864b18a1bcfcb436294b02bb3dd14f8283bd17a23e96355bc30b60b37"
N=2312
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def dig(x):return sha(enc(x))
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file "+str(p));b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch "+str(p));return b
def say(s):print(s,flush=True)
def authority(z):
    r=json.loads(z.read("report.json"));b=z.read("reader_candidate.py")
    need(r["status"]=="S06_R9_CROSS_PARAGRAPH_READER_CANDIDATE_PASSED_ISOLATED_LIMIT_OPEN"
         and r["reader_candidate_sha256"]==sha(b)==CANDIDATE_HASH and r["reader_original_sha256"]==OLD_HASH
         and r["recovered_runs"]==4 and r["isolated_abstentions"]==4 and r["reviews"]==0
         and len(r["rows"])==41 and all(x["status"]=="PASS" for x in r["rows"])
         and len(r["controls"])==12 and all(x["rejected"] is True for x in r["controls"])
         and r["application_patches"]==0 and r["protected_inputs_preserved"] is True and r["production_activation"]=="NO-GO","R9 authority")
    hashes=r["fixture_evidence_hashes"]
    need(z.testzip() is None and len(z.namelist())==43 and set(z.namelist())==set(hashes)|{"reader_candidate.py","report.json"},"R9 archive inventory")
    for n,h in hashes.items():need(sha(z.read(n))==h,"R9 archive digest "+n)
    need(sum(x["group"]=="R8" for x in r["rows"])==16 and sum(x["group"]=="R6" for x in r["rows"])==21 and sum(x["group"]=="REAL_READER" for x in r["rows"])==4,"R9 coverage")
    return b,r
def prepare_runner(source,installed):
    # Historical F7.5 report must first be checked against its own historical
    # installed inventory. Only the later certified source state is substituted
    # at the existing physical verification gate.
    old=b'    for p,h in fixed.items(): pinned(p,h)\n    say("PASS | F7.5, five installed candidates, prior native sources and corpus authority")'
    new=b'    for rel,h in CURRENT_SOURCES.items():\n        fixed[safe_relative(rel)]=h\n        if rel in installed: installed[rel]=h\n'+old
    need(source.count(old)==1,"Exact F7.6 authority anchor drift")
    ns={"__file__":str(ROOT/F76),"__name__":"r10_f76_readonly","CURRENT_SOURCES":installed}
    exec(compile(source.replace(old,new,1),str(ROOT/F76),"exec"),ns)
    return ns
def changed_proof(old,new,model):
    for field in ("reading_units","heading_mappings","blank_blocks","canonical_offset_evidence"):
        need(old[field]==new[field],"Canonical source changed: "+field)
    audits=new.get("contextual_dependency_recoveries")
    need(isinstance(audits,list) and bool(audits),"Changed digest without contextual recovery")
    old_units={u["unit_id"]:u for u in old["linguistic_units"]}
    new_units={u["unit_id"]:u for u in new["linguistic_units"]}
    need(set(old_units)==set(new_units),"Unit inventory changed")
    changed={a["unit_id"] for a in audits}
    need(len(changed)==len(audits) and changed=={uid for uid in old_units if old_units[uid]!=new_units[uid]},"Unexplained reader unit change")
    for a in audits:
        uid=a["unit_id"]
        need(a["isolated_tokens"]==old_units[uid]["tokens"] and a["projected_tokens"]==new_units[uid]["tokens"],"Model observation provenance mismatch")
        need(old_units[uid]["sentences"]==new_units[uid]["sentences"] and old_units[uid]["text"]==new_units[uid]["text"],"Sentence/source changed")
    return {"recoveries":audits,"old_evidence":old,"candidate_evidence":new,"semantic_reading_model":model}
def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    need(not HOME.resolve().is_relative_to(ROOT),"Evidence home outside project required")
    fixed={HOME/R9:R9_HASH,ROOT/F76:F76_HASH,ROOT/F76R1:F76R1_HASH,HOME/F76_REPORT:F76_REPORT_HASH,ROOT/S05:S05_HASH,HOME/S05_REPORT:S05_REPORT_HASH,HOME/MANIFEST:MANIFEST_HASH}
    for p,h in fixed.items():pin(p,h)
    prior=json.loads(pin(HOME/F76_REPORT,F76_REPORT_HASH))
    need(prior["status"]=="F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION_PASSED" and prior["passed_documents"]==N and not prior["failed_documents"] and not prior["errors"] and prior["protected_inputs_preserved"] is True and prior["absolute_canonical_linguistic_offsets_certified"] is True,"F7.6 final authority")
    oldrows={(r["workspace_id"],r["document_id"]):r for r in prior["articles"]}
    need(len(oldrows)==len(prior["articles"])==N,"F7.6 article inventory")
    s05cert=json.loads(pin(HOME/S05_REPORT,S05_REPORT_HASH))
    need(s05cert["status"]=="S05_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and s05cert["installed"] is True and s05cert["protected_inputs_preserved"] is True and not s05cert["errors"],"S05 authority")
    s05=runpy.run_path(str(ROOT/S05))
    installed,verify_current,_,_=s05["prepare"](True)
    need(installed==s05cert["installed_fingerprints"] and installed[PROD]==OLD_HASH,"Current source authority")
    with zipfile.ZipFile(HOME/R9) as z:raw,r9=authority(z)
    r1=runpy.run_path(str(ROOT/F76R1));_,_,oldctx,_=r1["authorities"]()
    ns=prepare_runner(pin(ROOT/F76,F76_HASH),installed)
    q,prod,reader,entity,repo,docs,physical,ctx,check_imports=ns["prepare"]()
    need(len(docs)==N and ctx["model_files"]==oldctx["model_files"] and ctx["packages"]==oldctx["packages"],"Qualified package/model authority drift")
    need(set(oldrows)=={(m["workspace_id"],m["document_id"]) for m in docs},"Corpus identity drift")
    for m in docs:
        row=oldrows[(m["workspace_id"],m["document_id"])]
        need(row["record_sha256"]==m["record_sha256"] and row["body_sha256"]==m["body_file_sha256"] and row["canonical_offsets_verified"] is True,"Prior record/body mismatch")
    for p,h in physical.items():
        if p in fixed:need(fixed[p]==h,"Authority collision")
        fixed[p]=h
    def verify_all():
        for p,h in fixed.items():ns["pinned"](p,h)
        verify_current()
        need(ns["packages"]()==ctx["packages"] and ns["model_files"]()==ctx["model_files"],"Package/model drift")
    verify_all()
    # R12 rejected title-assisted recovery; only approved R9 and R7 bytes
    # are eligible here. No title-based modification or new model is loaded.
    r12path=HOME/"S06_R12_TITLE_BOUNDARY_AUTHORITY_EVIDENCE_20261225_214046_373646.zip"
    r12hash="7750d2de305964b994e98f35cbd9f2842044fbf55761ab64af090eb80fe9f858"
    r10path=HOME/"S06_R10_FULL_CORPUS_READER_CANDIDATE_EVIDENCE_20261225_162902_196365.zip"
    r10hash="eccf59c802b599a860c60fdcb5af224b223fe92d95d8344a18caea0553cbe69b"
    r7path=HOME/"S06_R7_COORDINATION_SCOPE_CANDIDATE_EVIDENCE_20261225_152837_736053.zip"
    r7hash="0acf04a31f1f953f58a197dc723166ec6771d92443058a1c47d3fbbe01637e13"
    r6path=HOME/"S06_R6_CONTEXTUAL_BOUNDARY_EVIDENCE_20261225_145337_827031.zip"
    r6hash="97428ae36b6b1a9caff6e391bbf37681dc15b09df9a86fc75d35ad6dc839808d"
    h9path=ROOT/"LC_S06_R9_CROSS_PARAGRAPH_READER_CANDIDATE_QUALIFICATION.py"
    h9hash="0ac508e4b3629be6f59f943c0e9cd7ac55f7b21186f16686aa09ef228d7f11a7"
    h6path=ROOT/"LC_S06_R6_CONTEXTUAL_BOUNDARY_QUALIFICATION.py"
    h6hash="9c865fd5653f32e6f51090641599ccdf887e18d8bfcba1f49929350c3ff05ac7"
    fixed.update({r12path:r12hash,r10path:r10hash,r7path:r7hash,r6path:r6hash,h9path:h9hash,h6path:h6hash})
    verify_all()
    with zipfile.ZipFile(r12path) as z:
        r12=json.loads(z.read("report.json"))
        need(r12["status"]=="S06_R12_EXISTING_MODEL_RECOVERY_NOT_QUALIFIED" and r12["cases"]==26
             and r12["prior_cases"]==18 and r12["fresh_cases"]==8 and not r12["errors"]
             and r12["reader_candidate_sha256"]==CANDIDATE_HASH and r12["relational_candidate_sha256"]=="5fecd167cf68eb717c80c004d13f83ac1b60c48e1519ed01d3a3ea0b5ac4f209"
             and r12["title_context_diagnostic_only"] is True and r12["isolated_limit_closed"] is False
             and r12["protected_inputs_preserved"] is True and r12["application_patches"]==0 and r12["production_activation"]=="NO-GO","R12 authority")
        hashes=r12["fixture_evidence_hashes"]
        need(z.testzip() is None and len(z.namelist())==27 and set(z.namelist())==set(hashes)|{"report.json"},"R12 inventory")
        for n,h in hashes.items():need(sha(z.read(n))==h,"R12 fixture fingerprint")
        need(len(r12["metrics"])==4 and all(not x["strict_diagnostic_gate"] and len(x["target_unresolved"])==4 and not x["target_recovered"] and not x["boundary_reviews"] and not x["execution_missing"] for x in r12["metrics"]),"R12 outcome")
        need(all(len(x["positive_matches"])==11 and not x["negative_reviews"] and not x["ambiguous_assertion_reviews"] for x in r12["metrics"] if x["model"]=="en_core_web_trf"),"Transformer controls")
    with zipfile.ZipFile(r10path) as z:
        r10=json.loads(z.read("report.json"))
        need(z.testzip() is None and sorted(z.namelist())==["reader_candidate.py","report.json"] and z.read("reader_candidate.py")==raw,"R10 archive/candidate")
        need(r10["status"]=="S06_R10_CORPUS_CANDIDATE_EXACT_PASSED" and r10["completed_articles"]==r10["exact_articles"]==N and not r10["changed_articles"] and not r10["errors"] and not r10["failures"]
             and r10["full_corpus_offset_and_intake_gate"] is True and r10["protected_inputs_preserved"] is True and r10["candidate_installed"] is False
             and dig(r10["context"])==r10["context_sha256"],"R10 authority")
        rr={(x["workspace_id"],x["document_id"]):x for x in r10["articles"]}
        need(len(rr)==len(r10["articles"])==N and set(rr)==set(oldrows),"R10 identity")
        for k,v in rr.items():
            y=oldrows[k]
            need(v["status"]=="EXACT" and v["prior_evidence_sha256"]==y["evidence_sha256"] and all(v.get(a)==b for a,b in y.items() if a not in {"status","elapsed_seconds"}),"R10 exact row")
    h9=runpy.run_path(str(h9path));h6=runpy.run_path(str(h6path))
    with zipfile.ZipFile(r7path) as z:
        relraw,r7=h9["authority"](z)
        need(r7["candidate_sha256"]==r12["relational_candidate_sha256"],"Relational source authority")
    with zipfile.ZipFile(r6path) as z:
        oldscan=json.loads(z.read("caller_scan.json"))
    say("PASS | R12 diagnostic authority; R9/R7 candidates and all R10 article proofs reconciled")

    # Refresh actual backend source references using the previously verified
    # R6 scanner, extending it to the named reader and upstream entrypoints.
    # Static evidence is not treated as proof of execution or registration.
    import ast,re,importlib,gzip,tracemalloc
    S="backend/server/semantic_intelligence/"
    relevant={*h6["SYMBOLS"],*h6["MARKERS"],"run_reader_grounded_relational_intelligence_v1",
            "read_semantic_ready_article_v1","semantic_intelligence_runtime_reader_v1","SEMANTIC_RUNTIME_READING_COMPLETE",
            "run_entity_concept_intelligence_v1","entity_concept_intelligence_v1","run_phrase_neighborhood_intelligence_v1","phrase_neighborhood_intelligence_v1",
            "run_topic_intent_intelligence_v1","topic_intent_intelligence_v1","build_section_evidence_units_v1","section_evidence_intelligence_v1",
            "logical_intelligence_v1","certify_logical_intelligence_v1","causal_intelligence_v1","validate_causal_intelligence_intake_v1",
            "certified_logical_intelligence_result_v1","4.6.7","4.6.6","4.6.8"}
    # These paths were observed in the R6 source inventory, not assumed.
    registries={"backend/server/runtime/"+n for n in (
        "runtime_service_registry.py","universal_runtime_registration.py","universal_runtime_infrastructure.py",
        "universal_runtime_kernel.py","universal_runtime_worker_service_registration.py",
        "universal_runtime_worker_service.py","universal_runtime_worker_v1.py","execution_engine/runtime_handler_execution.py",
        "uucd_runtime_handoff_registration_v1.py","canonical_uucd_execution_adapter_v1.py")}
    need(registries<=set(oldscan["source_fingerprints"]),"Observed registry inventory mismatch")
    relevant.add("semantic_intelligence_runtime_reader_result_v1")
    def inventory(capture):
        mapping={};hits={};parse=[];sources={}
        pattern=re.compile(r"(?<![A-Za-z0-9_])(?:"+"|".join(re.escape(k) for k in sorted(relevant,key=len,reverse=True))+r")(?![A-Za-z0-9_])")
        for current,dirs,files in os.walk(ROOT/"backend",followlinks=False):
            dirs[:]=sorted(d for d in dirs if d not in {"data","__pycache__",".git",".venv","node_modules","backups","runtime_backups"} and not (Path(current)/d).is_symlink())
            for name in sorted(files):
                p=Path(current)/name
                if p.suffix!=".py" or p.is_symlink():continue
                relative=p.relative_to(ROOT).as_posix();b=p.read_bytes();mapping[relative]=sha(b)
                if not capture:continue
                try:tree=ast.parse(b,filename=relative)
                except (SyntaxError,ValueError) as exc:
                    parse.append({"path":relative,"error":str(exc),"sha256":sha(b),"prior_parse_error":any(x["path"]==relative for x in oldscan["parse_errors"])})
                    continue
                refs=[]
                for node in ast.walk(tree):
                    vals=[];kind=type(node).__name__
                    if isinstance(node,ast.Name):vals=[node.id]
                    elif isinstance(node,ast.Attribute):vals=[node.attr]
                    elif isinstance(node,ast.alias):vals=[node.name]
                    elif isinstance(node,ast.ImportFrom) and node.module:vals=[node.module]
                    elif isinstance(node,ast.Constant) and isinstance(node.value,str):vals=[node.value]
                    elif isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):vals=[node.name]
                    for v in vals:
                        matches=sorted(set(pattern.findall(v)))
                        if matches:refs.append({"line":getattr(node,"lineno",None),"kind":kind,"symbols":matches})
                if refs or relative in registries:
                    hits[relative]=refs;sources[relative]=b
        need(bool(mapping),"Empty backend inventory")
        return mapping,hits,parse,sources
    before_scan,hits,parse_review,caller_sources=inventory(True)
    need(registries<=set(caller_sources),"Current observed registry unavailable")
    known=oldscan["source_fingerprints"]
    delta={"added":sorted(set(before_scan)-set(known)),"removed":sorted(set(known)-set(before_scan)),
           "changed":sorted(k for k in set(before_scan)&set(known) if before_scan[k]!=known[k])}
    # The exact S06 module is not an external caller. Definitions, imports,
    # strings, and actual call expressions are kept distinct.
    relpath=s05["S06"];entry="run_reader_grounded_relational_intelligence_v1"
    external_entry_references=[p for p,v in hits.items() if p!=relpath and any(entry in x["symbols"] for x in v)]
    say("CALLER AUTHORITY | Python files="+str(len(before_scan))+" | captured="+str(len(caller_sources))+" | external new-entry references="+str(len(external_entry_references))+" | parse reviews="+str(len(parse_review)))

    # Invoke the real reader against authoritative canonical repository rows;
    # substitute only accepted R9 producer in memory, then call installed
    # S01-S05 stages and proposed R7 S06, with the actual S07 intake validator.
    mod=lambda path:importlib.import_module(path[:-3].replace("/","."))
    phrase=mod(S+"phrase_neighborhood_intelligence_v1.py")
    need(Path(phrase.__file__).resolve()==(ROOT/(S+"phrase_neighborhood_intelligence_v1.py")).resolve(),"Phrase source path")
    topic=runpy.run_path(str(ROOT/(S+"topic_intent_intelligence_v1.py")))
    sections=runpy.run_path(str(ROOT/(S+"section_evidence_intelligence_v1.py")))
    logic=runpy.run_path(str(ROOT/s05["S05"]))
    s07path=S+"causal_intelligence_v1.py";s07hash="7c7615e9695e5aba9551cdde82d507aaeadde8d62abd75d769e9f7079490aecb"
    fixed[ROOT/s07path]=s07hash;pin(ROOT/s07path,s07hash)
    s07=runpy.run_path(str(ROOT/s07path))
    h4=runpy.run_path(str(ROOT/s05["H4"]))
    rel=h4["load"](relraw)
    section_helper=runpy.run_path(str(ROOT/"LC_S04_CAPABILITY_BASELINE_QUALIFICATION.py"))
    logical_helper=runpy.run_path(str(ROOT/s05["H5"]))
    c={"__name__":"s06_r13_isolated_reader_candidate","__file__":str(ROOT/PROD)}
    exec(compile(raw,str(ROOT/PROD),"exec"),c)
    need(c["native"] is prod.native,"Native producer module identity")
    original_producer=prod.build_article_linguistic_evidence_v2
    original_reader=reader.read_semantic_ready_article_v1
    original_vocab=entity.SEMANTIC_VOCAB_ROOT
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    absent=HOME/("S06_R13_NONEXISTENT_VOCAB_"+stamp);need(not absent.exists(),"Absent vocabulary path exists")
    ids={x["case"].split("/")[0] for x in r9["rows"] if x["group"]=="REAL_READER"}
    targetdocs=[m for m in docs if m["document_id"] in ids]
    need(len(ids)==len(targetdocs)==4,"R9 real article identity")
    result=HOME/("S06_R13_NATIVE_CHAIN_AND_CALLER_AUTHORITY_EVIDENCE_"+stamp+".zip")
    rows=[];errors=[];hashes={}
    with zipfile.ZipFile(result,"x",compression=zipfile.ZIP_DEFLATED) as out,zipfile.ZipFile(r7path) as z7:
        def save(n,v):
            b=v if isinstance(v,bytes) else enc(v);need(n not in hashes,"Duplicate output");hashes[n]=sha(b);out.writestr(n,b)
        save("caller_scan.json",{"source_fingerprints":before_scan,"references":hits,"parse_reviews":parse_review,"inventory_delta_from_R6":delta,"external_new_entry_references":external_entry_references,
             "scope":"backend Python source; static reference evidence only","runtime_dispatch_proven":False})
        for path,b in caller_sources.items():save("caller_sources/"+path,b)
        for m in targetdocs:
            did=m["document_id"];key=(m["workspace_id"],did)
            try:
                captured=[]
                def capture_reader(*args,**kwargs):
                    v=original_reader(*args,**kwargs);captured.append(v);return v
                try:
                    prod.build_article_linguistic_evidence_v2=c["build_article_linguistic_evidence_v2"]
                    reader.read_semantic_ready_article_v1=capture_reader
                    qualified=ns["qualify"](q,prod,reader,entity,repo,m)
                finally:
                    reader.read_semantic_ready_article_v1=original_reader
                    prod.build_article_linguistic_evidence_v2=original_producer
                need(len(captured)==1,"Native canonical reader invocation count")
                actual=captured[0];body=pin(ROOT/m["body_ref"],m["body_file_sha256"]).decode("utf-8")
                need(sha(body.encode("utf-8"))==m["content_hash"] and qualified["evidence_sha256"]==rr[key]["evidence_sha256"]==dig(actual["article_linguistic_evidence"]),"Canonical native reader evidence differs")
                need(not actual["article_linguistic_evidence"].get("contextual_dependency_recoveries"),"Unexpected recovery on unchanged corpus article")
                check_imports();save("cases/"+did+"/reader.json",actual)
            except Exception as exc:
                errors.append({"case":did,"stage":"reader","error":repr(exc),"traceback":traceback.format_exc()});say("REVIEW | "+did+" | "+repr(exc));continue
            for mode in ("original_vocabulary","no_vocabulary"):
                label=did+"/"+mode;stage="S01"
                try:
                    entity.SEMANTIC_VOCAB_ROOT=original_vocab if mode=="original_vocabulary" else absent
                    readhash=dig(actual)
                    e=entity.run_entity_concept_intelligence_v1(actual)
                    stage="S02";e_hash=dig(e);g=phrase.run_phrase_neighborhood_intelligence_v1(e)
                    stage="S03";g_hash=dig(g);t=topic["run_topic_intent_intelligence_v1"](g,actual)
                    stage="S04";t_hash=dig(t);sc=section_helper["chain"](sections,t,g,e,actual)
                    stage="S05";sc_hash=dig(sc);l,trace,error=logical_helper["chain"](logic,sc);need(not error,"S05 "+str(error))
                    need((dig(actual),dig(e),dig(g),dig(t),dig(sc))==(readhash,e_hash,g_hash,t_hash,sc_hash),"Upstream native evidence changed")
                    stage="S06";l_hash=dig(l);start=time.perf_counter()
                    final=rel[entry](l,e,actual,body);elapsed=time.perf_counter()-start
                    need((dig(l),dig(e),dig(actual))==(l_hash,e_hash,readhash),"S06 changed upstream")
                    stage="S07 intake";b=enc(final)
                    receipt=s07["validate_causal_intelligence_intake_v1"](final)
                    need(enc(final)==b,"S07 changed S06")
                    need(final["status"]=="RELATIONAL_INTELLIGENCE_CERTIFIED" and final["next_stage"]=="causal_intelligence","S06 result contract")
                    need(final["article_identity"]["document_id"]==did and final["article_identity"]["content_hash"]==m["content_hash"],"S06 identity")
                    need(all(final["relational_boundaries"].get(k) is False for k in ("truth_verified","truth_assessment_performed","causal_reasoning_performed","external_authority_checked","new_relation_inference_performed","linking_decisions_performed","semantic_memory_write_performed","persistence_performed")),"S06 semantic boundaries")
                    stage="R7 comparison";expected=z7.read("outputs/cases/r1_replay/"+label+".json")
                    exact=b==expected
                    # Native outputs may differ from prior saved-input replays;
                    # retain both outputs for review instead of auto-approving.
                    stage="resource observation"
                    peak=None
                    if mode=="original_vocabulary":
                        tracemalloc.start()
                        try:measured=rel[entry](l,e,actual,body);_,peak=tracemalloc.get_traced_memory()
                        finally:tracemalloc.stop()
                        need(enc(measured)==b and (dig(l),dig(e),dig(actual))==(l_hash,e_hash,readhash),"Measured output changed")
                        del measured
                    compressed=gzip.compress(b,compresslevel=6,mtime=0);need(gzip.decompress(compressed)==b,"Lossless resource check")
                    row={"case":label,"status":"EXACT" if exact else "NATIVE_DELTA_REVIEW","reader_evidence_sha256":qualified["evidence_sha256"],
                         "upstream_sha256":{"S01":e_hash,"S02":g_hash,"S03":t_hash,"S04":sc_hash,"S05":l_hash},"output_sha256":sha(b),"prior_R7_sha256":sha(expected),
                         "S07_intake_accepted":True,"S06_build_seconds":elapsed,"json_bytes":len(b),"gzip_bytes":len(compressed),"S06_build_traced_peak_bytes":peak,"native_runtime_dispatch_invoked":False}
                    rows.append(row);save("cases/"+label+".json",{"row":row,"output":final,"S07_intake":receipt})
                    if not exact:save("prior/"+label+".json",expected)
                    check_imports();say(row["status"]+" | "+label+" | S07 accepted | S06 "+format(elapsed,".4f")+"s")
                except Exception as exc:
                    errors.append({"case":label,"stage":stage,"error":repr(exc),"traceback":traceback.format_exc()})
                    say("REVIEW | "+label+" | "+stage+" | "+repr(exc))
                finally:entity.SEMANTIC_VOCAB_ROOT=original_vocab
        verify_all()
        need(inventory(False)[0]==before_scan,"Backend source inventory changed during qualification")
        exact_count=sum(r["status"]=="EXACT" for r in rows)
        status="S06_R13_NATIVE_CHAIN_AND_CALLER_AUTHORITY_RECORDED" if exact_count==8 and not errors else "S06_R13_NATIVE_CHAIN_TARGETED_REVIEW_REQUIRED"
        summary={"status":status,"reader_candidate_sha256":sha(raw),"relational_candidate_sha256":sha(relraw),"r12_sha256":r12hash,"r10_sha256":r10hash,"r7_sha256":r7hash,
                 "runs":rows,"exact_runs":exact_count,"errors":errors,"actual_articles":4,"native_runtime_dispatch_certified":False,"candidate_installed":False,
                 "caller_authority_captured":True,"external_new_entry_references":external_entry_references,"parse_reviews":parse_review,
                 "isolated_model_limitation_preserved":True,"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO","member_sha256":hashes}
        out.writestr("report.json",enc(summary))
    with zipfile.ZipFile(result) as z:
        need(z.testzip() is None and len(z.namelist())==len(hashes)+1 and set(z.namelist())==set(hashes)|{"report.json"},"Evidence inventory")
        for n,h in hashes.items():need(sha(z.read(n))==h,"Evidence readback")
        need(z.read("report.json")==enc(summary),"Report readback")
    verify_all();need(inventory(False)[0]==before_scan,"Backend source inventory changed")
    say("STATUS: "+status)
    say("REAL ARTICLE RUNS: "+str(len(rows))+"/8 | EXACT: "+str(exact_count)+" | ERRORS: "+str(len(errors)))
    say("CALLER AUTHORITY CAPTURED | PRODUCTION DISPATCH NOT CERTIFIED | APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    say("EVIDENCE: "+str(result));say("EVIDENCE SHA256: "+sha(result.read_bytes()))
    return 0 if status=="S06_R13_NATIVE_CHAIN_AND_CALLER_AUTHORITY_RECORDED" else 2
if __name__=="__main__":sys.exit(main())

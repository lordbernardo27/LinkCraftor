"""R14: S06 resource efficiency and deterministic regression only. No installation or dispatch."""
import hashlib,json,runpy,sys,zipfile,traceback,time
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
    h9=runpy.run_path(str(h9path))
    with zipfile.ZipFile(r7path) as z:
        relraw,r7=h9["authority"](z)
        need(r7["candidate_sha256"]==r12["relational_candidate_sha256"],"Relational source authority")
    say("PASS | R12 diagnostic authority; R9/R7 candidates and all R10 article proofs reconciled")

    # Load only the intelligence chain; no caller scan or runtime registry.
    import importlib,gzip,tracemalloc
    S="backend/server/semantic_intelligence/"
    entry="run_reader_grounded_relational_intelligence_v1"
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
    section_helper_path=ROOT/"LC_S04_CAPABILITY_BASELINE_QUALIFICATION.py"
    fixed[section_helper_path]="ab44a0d7c6c91c2587b16cdf521077a0231656989ef08e7fc868c329426ecb15"
    pin(section_helper_path,fixed[section_helper_path])
    section_helper=runpy.run_path(str(section_helper_path))
    logical_helper=runpy.run_path(str(ROOT/s05["H5"]))
    c={"__name__":"s06_r13_isolated_reader_candidate","__file__":str(ROOT/PROD)}
    exec(compile(raw,str(ROOT/PROD),"exec"),c)
    need(c["native"] is prod.native,"Native producer module identity")
    original_producer=prod.build_article_linguistic_evidence_v2
    original_vocab=entity.SEMANTIC_VOCAB_ROOT
    import statistics,gc
    r13path=HOME/"S06_R13_NATIVE_CHAIN_AND_CALLER_AUTHORITY_EVIDENCE_20261225_223029_196962.zip"
    r13hash="86406e4ce41e34ac2fbf7a630669a870a3ecea00e568f4b62852e1a083d93e75"
    fixed[r13path]=r13hash
    pin(r13path,r13hash)
    with zipfile.ZipFile(r13path) as z:
        r13=json.loads(z.read("report.json"))
        need(r13["status"]=="S06_R13_NATIVE_CHAIN_AND_CALLER_AUTHORITY_RECORDED" and r13["exact_runs"]==8 and not r13["errors"]
             and r13["candidate_installed"] is False and r13["protected_inputs_preserved"] is True
             and r13["reader_candidate_sha256"]==sha(raw) and r13["relational_candidate_sha256"]==sha(relraw),"R13 authority")
        mh=r13["member_sha256"]
        need(z.testzip() is None and len(z.namelist())==len(mh)+1 and set(z.namelist())==set(mh)|{"report.json"},"R13 inventory")
        for n,h in mh.items():need(sha(z.read(n))==h,"R13 member "+n)
        need(len(r13["runs"])==8 and len({row["case"] for row in r13["runs"]})==8
             and all(row["status"]=="EXACT" and row["S07_intake_accepted"] is True
                     and row["output_sha256"]==row["prior_R7_sha256"] for row in r13["runs"]),
             "R13 exact intelligence run authority")
    say("PASS | R13 exact intelligence evidence and protected inputs verified")

    # Use the same tested native synthetic reader and four-clause stress
    # vocabulary from S05 R5. S06 is measured independently of S01-S05.
    synt="LC_S01_R1_CANDIDATE_QUALIFICATION.py"
    fixed[ROOT/synt]="d6334d5785037e878d8e31cea4ea2ae35c7ed9ab09a82c17bf33ff9fe3f27257"
    pin(ROOT/synt,fixed[ROOT/synt]);s01=runpy.run_path(str(ROOT/synt))
    struct=mod(q["S"])
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    absent=HOME/("S06_R14_NONEXISTENT_VOCAB_"+stamp);need(not absent.exists(),"Absent vocabulary exists")
    result=HOME/("S06_R14_RESOURCE_EFFICIENCY_EVIDENCE_"+stamp+".zip")
    cases=[];stress=[];errors=[];hashes={}
    docs_by_id={m["document_id"]:m for m in docs if m["document_id"] in {x["case"].split("/")[0] for x in r13["runs"]}}
    need(len(docs_by_id)==4,"Real article inventory")
    def measure(actual,body,mode,expected=None,prior=None):
        entity.SEMANTIC_VOCAB_ROOT=original_vocab if mode=="original_vocabulary" else absent
        try:
            start=time.perf_counter();readhash=dig(actual)
            e=entity.run_entity_concept_intelligence_v1(actual);eh=dig(e)
            g=phrase.run_phrase_neighborhood_intelligence_v1(e);gh=dig(g)
            t=topic["run_topic_intent_intelligence_v1"](g,actual);th=dig(t)
            sc=section_helper["chain"](sections,t,g,e,actual);sh=dig(sc)
            l,trace,error=logical_helper["chain"](logic,sc);need(not error,"S05 "+str(error))
            lh=dig(l)
            need((dig(actual),dig(e),dig(g),dig(t),dig(sc))==(readhash,eh,gh,th,sh),"Upstream changed")
            upstream={"S01":eh,"S02":gh,"S03":th,"S04":sh,"S05":lh}
            if prior:need(upstream==prior["upstream_sha256"],"R13 upstream not exact")
            upstream_seconds=time.perf_counter()-start
            del g,t,sc,trace
            durations=[];output=None
            for _ in range(3):
                start=time.perf_counter()
                trial=rel[entry](l,e,actual,body)
                durations.append(time.perf_counter()-start)
                b=enc(trial)
                if output is None:output=b
                need(b==output,"S06 nondeterministic output")
                del trial
            if expected is not None:need(output==expected,"R13 output not exact")
            gc.collect()
            tracemalloc.start()
            try:
                final=rel[entry](l,e,actual,body)
                _,peak=tracemalloc.get_traced_memory()
            finally:tracemalloc.stop()
            need(enc(final)==output,"Measured output changed")
            need((dig(l),dig(e),dig(actual))==(lh,eh,readhash),"S06 upstream changed")
            receipt=s07["validate_causal_intelligence_intake_v1"](final)
            need(enc(final)==output and final["status"]=="RELATIONAL_INTELLIGENCE_CERTIFIED","S07 intake/result")
            need(final["article_identity"]["document_id"]==actual["document_id"] and final["article_identity"]["content_hash"]==sha(body.encode("utf-8")),"Identity")
            summary=final["article_relational_summary"]
            candidates=final["relational_candidates"]
            need(summary["candidate_accounting_valid"] is True and summary["total_candidate_count"]==len(candidates),"Candidate accounting")
            for row in candidates:
                for key in ("subject","predicate","object"):
                    span=row["grammar_evidence"][key]
                    a,b=span["article_start_char"],span["article_end_char"]
                    need(type(a) is int and type(b) is int and 0<=a<b<=len(body) and body[a:b]==span["text"],"Relation span")
            compressed=gzip.compress(output,compresslevel=6,mtime=0)
            need(gzip.decompress(compressed)==output,"Gzip roundtrip")
            m={"upstream_seconds_excluding_reader":upstream_seconds,"s06_median_build_seconds":statistics.median(durations),
               "s06_trials_seconds":durations,"s06_build_traced_peak_bytes":peak,"json_bytes":len(output),"gzip_bytes":len(compressed),
               "gzip_reduction_percent":100*(1-len(compressed)/len(output)),
               "logical_claims":l["logical_claim_unit_count"],"candidate_count":len(candidates),"representative_count":len(final["representative_relational_candidates"]),
               "output_sha256":sha(output),"s07_intake_accepted":True,"roundtrip_exact":True,"repeat_exact":True}
            return m,final
        finally:entity.SEMANTIC_VOCAB_ROOT=original_vocab
    def show(label,m):
        say("PASS | "+label+" | claims="+str(m["logical_claims"])+" | relations="+str(m["candidate_count"])+" | median="+format(m["s06_median_build_seconds"],".4f")+"s | JSON="+format(m["json_bytes"]/1048576,".2f")+" MiB | gzip="+format(m["gzip_bytes"]/1048576,".2f")+" MiB | reduction="+format(m["gzip_reduction_percent"],".2f")+"% | peak="+format(m["s06_build_traced_peak_bytes"]/1048576,".2f")+" MiB")
    with zipfile.ZipFile(result,"x",compression=zipfile.ZIP_DEFLATED) as out,zipfile.ZipFile(r13path) as old:
        def save(n,v):
            b=v if isinstance(v,bytes) else enc(v);need(n not in hashes,"Duplicate evidence");hashes[n]=sha(b);out.writestr(n,b)
        for row in r13["runs"]:
            label=row["case"];did,mode=label.split("/")
            try:
                actual=json.loads(old.read("cases/"+did+"/reader.json"))
                doc=docs_by_id[did];body=pin(ROOT/doc["body_ref"],doc["body_file_sha256"]).decode("utf-8")
                expected=enc(json.loads(old.read("cases/"+label+".json"))["output"])
                need(sha(expected)==row["output_sha256"] and dig(actual["article_linguistic_evidence"])==row["reader_evidence_sha256"],"R13 case authority")
                m,final=measure(actual,body,mode,expected,row);m.update(case=label,exact_R13=True)
                cases.append(m);save("actual/"+label+".json",m);show(label,m)
                del final
                check_imports()
            except Exception as exc:
                errors.append({"case":label,"error":repr(exc),"traceback":traceback.format_exc()});say("REVIEW | "+label+" | "+repr(exc))
        for n in (25,50,100,200):
            label="dense_"+str(n)
            try:
                body=" ".join(("The motor powers the conveyor.","The controller records the output.","The sensor measures the temperature.","The fan cools the enclosure.")[i%4] for i in range(n))
                # Isolated in-memory candidate; restore module even on error.
                begin=time.perf_counter()
                try:
                    prod.build_article_linguistic_evidence_v2=c["build_article_linguistic_evidence_v2"]
                    actual=s01["synthetic"](struct,prod,"s06_r14_"+label,"Equipment operation",body)
                finally:prod.build_article_linguistic_evidence_v2=original_producer
                reader_seconds=time.perf_counter()-begin
                m,final=measure(actual,body,"no_vocabulary")
                need(m["logical_claims"]==n and m["candidate_count"]>0,"Stress coverage incomplete")
                m.update(case=label,requested_sentences=n,reader_seconds=reader_seconds)
                stress.append(m);save("stress/"+label+".json",{"body":body,"measurement":m,"output":final});show(label,m)
                del final,actual;gc.collect()
                check_imports()
            except Exception as exc:
                errors.append({"case":label,"error":repr(exc),"traceback":traceback.format_exc()});say("REVIEW | "+label+" | "+repr(exc))
        verify_all()
        status="S06_R14_RESOURCE_EFFICIENCY_BASELINE_RECORDED" if len(cases)==8 and len(stress)==4 and not errors else "S06_R14_TARGETED_REVIEW_REQUIRED"
        report={"status":status,"r13_sha256":r13hash,"real_replays":cases,"stress_measurements":stress,"errors":errors,
                "reader_candidate_sha256":sha(raw),"relational_candidate_sha256":sha(relraw),"member_sha256":hashes,
                "measurement_scope":"S06 stage build only; median of 3 untraced runs; separate traced Python allocation peak; gzip in memory, not production persistence","protected_inputs_preserved":True,"application_patches":0,"candidate_installed":False,"production_activation":"NO-GO"}
        out.writestr("report.json",enc(report))
    with zipfile.ZipFile(result) as z:
        need(z.testzip() is None and set(z.namelist())==set(hashes)|{"report.json"} and len(z.namelist())==len(hashes)+1,"Archive inventory")
        for n,h in hashes.items():need(sha(z.read(n))==h,"Evidence readback")
        need(z.read("report.json")==enc(report),"Report readback")
    verify_all()
    say("STATUS: "+status)
    say("EXACT REAL REPLAYS: "+str(len(cases))+"/8 | STRESS: "+str(len(stress))+"/4 | ERRORS: "+str(len(errors)))
    say("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    say("EVIDENCE: "+str(result));say("EVIDENCE SHA256: "+sha(result.read_bytes()))
    return 0 if status.endswith("BASELINE_RECORDED") else 2
if __name__=="__main__":sys.exit(main())

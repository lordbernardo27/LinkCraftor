"""Read-only, resumable F7.6 corpus requalification of the exact R9 reader.
Semantic changes are separately retained for review, not automatically approved.
"""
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
    context={"schema":"s06_r10_candidate_corpus_v1","r9_sha256":R9_HASH,"candidate_sha256":CANDIDATE_HASH,
             "f76_report_sha256":F76_REPORT_HASH,"s05_report_sha256":S05_REPORT_HASH,"qualification_sha256":sha(Path(__file__).read_bytes()),
             "native_context_sha256":dig(ctx),"protected_inputs_sha256":dig({str(p):h for p,h in fixed.items()})}
    runid=dig(context);cp=HOME/("LINKCRAFTOR_S06_R10_CHECKPOINTS_"+runid[:24])
    cp.mkdir(exist_ok=True);need(not cp.resolve().is_relative_to(ROOT),"Checkpoint boundary")
    import msvcrt
    lock=(cp/"execution.lock").open("a+b");lock.seek(0,os.SEEK_END)
    if lock.tell()==0:lock.write(b"0");lock.flush()
    lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    write=ns["write"];load=ns["load"]
    if (cp/"context.json").exists():need(load(cp/"context.json")==context,"Checkpoint context")
    else:write(cp/"context.json",context)
    # Exact candidate is loaded in a separate namespace; only the runtime
    # producer function reference is substituted in this qualification process.
    candidate={"__name__":"s06_r10_isolated_reader_candidate","__file__":str(ROOT/PROD)}
    exec(compile(raw,str(ROOT/PROD),"exec"),candidate)
    need(candidate["native"] is prod.native,"Native model namespace differs")
    original=prod.build_article_linguistic_evidence_v2
    capture={}
    def invoke(*,title,semantic_reading_model):
        need(not capture,"Producer invoked more than once")
        e=candidate["build_article_linguistic_evidence_v2"](title=title,semantic_reading_model=semantic_reading_model)
        capture.update(title=title,model=semantic_reading_model,evidence=e)
        return e
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    result=HOME/("S06_R10_FULL_CORPUS_READER_CANDIDATE_EVIDENCE_"+stamp+".zip")
    rows=[];failures=[];errors=[];resumed=0;interrupted=False;preserved=False
    say("PASS | R9 authority, current installation, 2312 physical corpus records and bodies")
    say("CHECKPOINT DIRECTORY: "+str(cp))
    prod.build_article_linguistic_evidence_v2=invoke
    try:
        for i,m in enumerate(docs,1):
            key=(m["workspace_id"],m["document_id"]);prior_row=oldrows[key]
            p=cp/("%04d.json"%i);proof_path=cp/("%04d.changed.json"%i)
            if p.exists():
                cached=load(p);row=cached["result"]
                need(cached["context_sha256"]==runid and cached["result_sha256"]==dig(row)
                     and row["document_id"]==m["document_id"] and row["workspace_id"]==m["workspace_id"]
                     and row["record_sha256"]==m["record_sha256"] and row["body_sha256"]==m["body_file_sha256"]
                     and row["prior_evidence_sha256"]==prior_row["evidence_sha256"]
                     and row["status"] in {"EXACT","CHANGED_REVIEW"},"Checkpoint authority")
                if row["status"]=="CHANGED_REVIEW":pin(proof_path,row["proof_sha256"])
                else:need(row["evidence_sha256"]==row["prior_evidence_sha256"],"Exact checkpoint mismatch")
                rows.append(row);resumed+=1
                if i%100==0:say(f"RESUMED | {i}/{N}")
                continue
            capture.clear()
            try:
                row=ns["qualify"](q,prod,reader,entity,repo,m);check_imports()
                need(capture and row["evidence_sha256"]==dig(capture["evidence"]),"Candidate invocation/evidence digest")
                row["prior_evidence_sha256"]=prior_row["evidence_sha256"]
                if row["evidence_sha256"]==prior_row["evidence_sha256"]:
                    need(not capture["evidence"].get("contextual_dependency_recoveries"),"Unexpected exact-output recovery")
                    row["status"]="EXACT"
                else:
                    baseline=original(title=capture["title"],semantic_reading_model=capture["model"])
                    need(dig(baseline)==prior_row["evidence_sha256"],"Baseline reproducibility mismatch")
                    proof=changed_proof(baseline,capture["evidence"],capture["model"])
                    # Verified original content for independent semantic review.
                    body=pin(ROOT/m["body_ref"],m["body_file_sha256"]).decode("utf-8")
                    need(sha(body.encode("utf-8"))==m["content_hash"],"Review body hash")
                    proof.update(document_id=m["document_id"],workspace_id=m["workspace_id"],body=body,title=capture["title"])
                    write(proof_path,proof)
                    row.update(status="CHANGED_REVIEW",recoveries=len(proof["recoveries"]),proof_sha256=ns["filehash"](proof_path))
                write(p,{"context_sha256":runid,"result_sha256":dig(row),"result":row})
                rows.append(row)
                say(f'{row["status"]} | {i}/{N} | {m["document_id"]} | {row["elapsed_seconds"]}s')
            except (KeyboardInterrupt,ns["GlobalIntegrityError"]):raise
            except Exception as exc:
                failures.append({"index":i,"document_id":m["document_id"],"workspace_id":m["workspace_id"],"error":repr(exc),"traceback":traceback.format_exc()})
                say(f'REVIEW | {i}/{N} | {m["document_id"]} | {exc!r}')
            finally:capture.clear()
    except KeyboardInterrupt:interrupted=True;say("INTERRUPTED | completed checkpoints retained")
    except Exception as exc:errors.append({"error":repr(exc),"traceback":traceback.format_exc()})
    finally:
        prod.build_article_linguistic_evidence_v2=original
        try:verify_all();preserved=True
        except Exception as exc:errors.append({"error":repr(exc),"traceback":traceback.format_exc()})
    changed=[r for r in rows if r["status"]=="CHANGED_REVIEW"]
    exact=sum(r["status"]=="EXACT" for r in rows)
    complete=len(rows)==N and len({(r["workspace_id"],r["document_id"]) for r in rows})==N and not failures and not errors and preserved and not interrupted
    status=("S06_R10_CORPUS_CANDIDATE_EXACT_PASSED" if complete and not changed else
            "S06_R10_CORPUS_DELTA_REVIEW_REQUIRED" if complete else "S06_R10_CORPUS_INCOMPLETE_RESUMABLE")
    report={"status":status,"context":context,"context_sha256":runid,"manifest_documents":N,"exact_articles":exact,"changed_articles":len(changed),
            "completed_articles":len(rows),"resumed":resumed,"failures":failures,"errors":errors,"interrupted":interrupted,"articles":rows,
            "protected_inputs_preserved":preserved,"candidate_installed":False,"full_corpus_offset_and_intake_gate":complete,
            "semantic_delta_review_required":bool(changed),"isolated_abstentions_open":4,"application_patches":0,"production_activation":"NO-GO"}
    index={(m["workspace_id"],m["document_id"]):i for i,m in enumerate(docs,1)}
    with zipfile.ZipFile(result,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for r in changed:
            i=index[(r["workspace_id"],r["document_id"])]
            z.writestr(f"changed/{i:04d}.json",pin(cp/("%04d.changed.json"%i),r["proof_sha256"]))
        z.writestr("reader_candidate.py",raw);z.writestr("report.json",enc(report))
    with zipfile.ZipFile(result) as z:
        need(z.testzip() is None and len(z.namelist())==len(changed)+2 and z.read("report.json")==enc(report) and sha(z.read("reader_candidate.py"))==CANDIDATE_HASH,"Archive readback")
    say(f"STATUS: {status}\nCOMPLETED: {len(rows)}/{N} | EXACT: {exact} | CHANGED: {len(changed)} | FAILURES: {len(failures)} | ERRORS: {len(errors)} | RESUMED: {resumed}\nEVIDENCE: {result}\nEVIDENCE SHA256: {ns['filehash'](result)}\nAPPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    return 0 if complete and not changed else 2
if __name__=="__main__":sys.exit(main())

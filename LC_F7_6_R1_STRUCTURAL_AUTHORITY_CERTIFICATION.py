"""F7.6 R1: guarded structural correction and complete corpus reconciliation."""
import base64,zlib,copy,hashlib,json,os,runpy,sys,subprocess,tempfile,traceback
from pathlib import Path
from datetime import datetime
from collections import Counter

CANDIDATE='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'

ROOT=Path.cwd().resolve()
HOME=Path.home()
S="backend/server/stores/semantic_article_reader.py"
OLD="3fb851a70721afec1c4f6c1ad8bdc76a1cc58481b16c46326cb06a8747df120b"
NEW="2857aa3f3132485f01b9441d0af0a8fb833521ba0e645d1cb2613f08363d1d38"
F76="LC_F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION.py"
F76_HASH="717c1864dd64bb4e924194850fe96a0fc3da29c96623f772c4ffaf0d499537bb"
REPORT="F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION_20261219_205558_959548.json"
REPORT_HASH="9dc6f157c004d230650eb2d3d0d5b21590db9004c0c13fa13538727b1989bc23"
MANIFEST="F7_QUALIFIED_CORPUS_EXECUTION_MANIFEST_20261215_222701_573161.json"
MANIFEST_HASH="3a1519b864b18a1bcfcb436294b02bb3dd14f8283bd17a23e96355bc30b60b37"
CTX="931074c25d5c2dd9fbd99c554efe2645764e2181d2f0fc414037355d2ec46c68"
KINDS={"p":"paragraph","li":"list_item","blockquote":"quote"}

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def say(msg): print(msg,flush=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def pinned(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing regular file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def canonical(o): return json.dumps(o,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def digest(o): return sha(canonical(o))
def atomic(p,b):
    fd,t=tempfile.mkstemp(prefix=".f76r1_",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f: f.write(b);f.flush();os.fsync(f.fileno())
        os.replace(t,p)
    finally:
        if os.path.exists(t): os.unlink(t)
def load(p): return json.loads(p.read_bytes())

def authorities():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project Python with -B required")
    prior=json.loads(pinned(HOME/REPORT,REPORT_HASH))
    need(prior["status"]=="F7_6_TARGETED_REVIEW_REQUIRED" and prior["passed_documents"]==2304 and len(prior["articles"])==2304 and len(prior["failed_documents"])==8 and not prior["errors"] and prior["protected_inputs_preserved"] is True and prior["context_sha256"]==CTX,"Prior report authority")
    need(all(x["error"]=="Canonical UUCD structural authority" for x in prior["failed_documents"]),"Unexpected prior failures")
    cp=HOME/("LINKCRAFTOR_F7_6_CHECKPOINTS_"+CTX[:24])
    need(cp.resolve()==Path(prior["checkpoint_directory"]).resolve(),"Checkpoint path authority")
    context=load(cp/"context.json");need(digest(context)==CTX,"Original checkpoint context")
    need(context["root"]==str(ROOT) and context["qualification_script_sha256"]==F76_HASH and context["installed"][S]==OLD and context["protected_inputs"][str(ROOT/S)]==OLD,"Original installation context")
    docs=json.loads(pinned(HOME/MANIFEST,MANIFEST_HASH))["qualified_documents"]
    need(len(docs)==2312,"Corpus authority")
    return prior,cp,context,docs

def get_old_runner():
    raw=pinned(ROOT/F76,F76_HASH)
    ns={"__file__":str(ROOT/F76),"__name__":"f76_authority"}
    exec(compile(raw,str(ROOT/F76),"exec"),ns)
    return ns

def structure_fn(data):
    ns={"__name__":"f76_structural_comparison"}
    exec(compile(data,S,"exec"),ns)
    return ns["read_semantic_article_v1"]

def structural_comparison(prior,cp,docs,runner,old,new):
    old_fn=structure_fn(old);new_fn=structure_fn(new)
    passed={r["document_id"]:r for r in prior["articles"]}
    failed={r["document_id"]:r for r in prior["failed_documents"]}
    need(len(passed)==2304 and len(failed)==8 and not (passed.keys()&failed.keys()),"Prior inventory")
    reused=[];targets=[]
    for i,m in enumerate(docs,1):
        did=m["document_id"];rp=ROOT/m["record_path"];bp=ROOT/m["body_ref"]
        r=json.loads(pinned(rp,m["record_sha256"]));body=pinned(bp,m["body_file_sha256"]).decode("utf-8")
        need(sha(body.encode())==m["content_hash"] and all(r.get(k)==m[k] for k in runner["IDENTITY"]+("title",)),"Article identity")
        args=dict(article_id=did,title=r["title"],source_url=r.get("canonical_url"),canonical_structure=r.get("structure"),canonical_h1=r.get("h1"))
        a=old_fn(body,**args);b=new_fn(body,**args)
        if did in passed:
            # Ignore only the explicitly volatile structural creation timestamp.
            a.pop("created_at");b.pop("created_at")
            need(a==b and b["structure_source"]=="canonical_uucd","Regression in prior passing model: "+did)
            row=runner["checkpoint"](cp/("%04d.json"%i),CTX,m)
            need(row==passed[did],"Checkpoint/report mismatch: "+did)
            reused.append(row)
        else:
            need(did in failed and failed[did]["index"]==i,"Unexpected target identity")
            need(not (cp/("%04d.json"%i)).exists(),"Unexpected target checkpoint")
            blocks=r["structure"]["blocks"]
            need(a["structure_source"]=="line_classifier" and b["structure_source"]=="canonical_uucd" and b["validation"]["valid"] and b["statistics"]["headings"]==0 and [x["text"] for x in b["blocks"]]==[x["text"] for x in blocks] and [x["block_type"] for x in b["blocks"]]==[KINDS[x["block_type"]] for x in blocks],"Target canonical structure: "+did)
            for mutation in ("hash","index","count","text","type","word"):
                bad=copy.deepcopy(args);s=bad["canonical_structure"];block=s["blocks"][0]
                if mutation=="hash": block["text_sha256"]="0"*64
                elif mutation=="index": block["block_index"]=999
                elif mutation=="count": s["block_count"]+=1
                elif mutation=="text": block["text"]+=" altered"
                elif mutation=="type": block["tag"]="h2"
                elif mutation=="word": s["content_word_count"]+=1
                try: new_fn(body,**bad)
                except ValueError: pass
                else: raise RuntimeError("Corrupt structure accepted: "+mutation)
            targets.append(m);say("PASS | corrected structure and six negative controls | "+did)
        if i%250==0: say(f"STRUCTURAL EQUIVALENCE | {i}/2312")
    need(len(reused)==2304 and len(targets)==8,"Full comparison coverage")
    say("PASS | 2304 unchanged complete structural models and exact checkpoints")
    return reused,targets

def child(backup,result):
    prior,cp,oldctx,docs=authorities()
    old=pinned(backup,OLD);new=pinned(ROOT/S,NEW)
    raw=pinned(ROOT/F76,F76_HASH)
    # Retain every F7.6 authority/guard; change only the verified installed
    # structural-reader fingerprint AFTER the historical F7.5 authority checks.
    anchor=b"    for rel,h in installed.items(): fixed[ROOT/rel]=h"
    need(raw.count(anchor)==1,"Exact F7.6 prepare anchor")
    altered=raw.replace(anchor,b"    installed["+repr(S).encode()+b"]="+repr(NEW).encode()+b"\n"+anchor)
    ns={"__file__":str(ROOT/F76),"__name__":"f76_r1_authority"}
    exec(compile(altered,str(ROOT/F76),"exec"),ns)
    q,prod,reader,entity,repo,actual_docs,fixed,ctx,check_imports=ns["prepare"]()
    expected=copy.deepcopy(oldctx)
    expected["installed"][S]=NEW
    expected["protected_inputs"][str(ROOT/S)]=NEW
    need(ctx==expected and actual_docs==docs,"Original environment/corpus changed beyond approved reader correction")
    reused,targets=structural_comparison(prior,cp,docs,ns,old,new)
    newrows=[]
    for m in targets:
        row=ns["qualify"](q,prod,reader,entity,repo,m);check_imports()
        newrows.append(row);say("PASS | fresh native target and entity intake | "+m["document_id"])
    # Fresh native end-to-end controls: one of each source type and one
    # additional long article. Compare exact linguistic evidence digests.
    prior_by_id={r["document_id"]:r for r in reused}
    controls=[]
    for kind in ("website","uploaded_document"):
        controls.append(next(m for m in docs if m["document_id"] in prior_by_id and m["source_type"]==kind))
    extra=max((m for m in docs if m["document_id"] in prior_by_id and m not in controls),key=lambda m:m["word_count"])
    controls.append(extra)
    fresh=[]
    for m in controls:
        row=ns["qualify"](q,prod,reader,entity,repo,m);check_imports()
        a=prior_by_id[m["document_id"]]
        need(all(row[k]==a[k] for k in a if k!="elapsed_seconds"),"Fresh control differs: "+m["document_id"])
        fresh.append(row["document_id"]);say("PASS | fresh native evidence identical | "+m["document_id"])
    for p,h in fixed.items(): ns["pinned"](p,h)
    need(ns["packages"]()==ctx["packages"] and ns["model_files"]()==ctx["model_files"],"Environment changed during regression")
    # Recheck the original checkpoint and report authority after execution.
    prior2,_,ctx2,_=authorities();need(prior2==prior and ctx2==oldctx,"Original authority changed")
    for i,m in enumerate(docs,1):
        if m["document_id"] in prior_by_id:
            need(ns["checkpoint"](cp/("%04d.json"%i),CTX,m)==prior_by_id[m["document_id"]],"Checkpoint changed")
    total=Counter();types=Counter();rows={r["document_id"]:r for r in reused+newrows}
    need(len(rows)==2312,"Incomplete corpus")
    for r in rows.values(): total.update(r["span_counts"]);types[r["source_type"]]+=1
    payload={"status":"F7_6_R1_NATIVE_REGRESSION_PASSED","articles":[rows[m["document_id"]] for m in docs],
             "reused_verified_equivalent_documents":2304,"fresh_target_executions":8,"fresh_control_documents":fresh,
             "structural_comparison_documents":2312,"negative_controls_passed":48,"span_totals":dict(total),
             "source_type_counts":dict(types),"prior_report_sha256":REPORT_HASH,"prior_context_sha256":CTX,
             "qualified_context_sha256":digest(ctx),"installed_fingerprints":ctx["installed"],"protected_inputs_preserved":True}
    atomic(result,canonical(payload))

def main():
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out=HOME/("F7_6_R1_STRUCTURAL_AUTHORITY_CERTIFICATION_"+stamp+".json")
    backup_dir=HOME/("LINKCRAFTOR_F7_6_R1_BACKUP_"+stamp)
    backup=backup_dir/"semantic_article_reader.py"
    state={"status":"F7_6_R1_REVIEW_REQUIRED","errors":[],"rollback_completed":False,"application_source_patches":0,
           "production_activation":"NO-GO","production_jobs_submitted":0,"worker_execution_invoked":False,"full_26_layer_runtime_certification":False}
    changed=False
    try:
        prior,cp,ctx,docs=authorities()
        runner=get_old_runner()
        import msvcrt
        # Lock the original checkpoint namespace throughout reconciliation.
        lock=(cp/"execution.lock").open("r+b")
        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        for p,h in ctx["protected_inputs"].items(): runner["pinned"](Path(p),h)
        old=pinned(ROOT/S,OLD)
        candidate=zlib.decompress(base64.b64decode(CANDIDATE))
        need(sha(candidate)==NEW,"Candidate fingerprint")
        compile(candidate,S,"exec")
        need(runner["packages"]()==ctx["packages"] and runner["model_files"]()==ctx["model_files"],"Original model/package authority")
        need(sys.version==ctx["python"] and runner["filehash"](Path(sys.executable))==ctx["python_executable_sha256"],"Python authority")
        say("PASS | exact original context, all protected inputs and model files")
        # Prove corpus equivalence before any installation.
        structural_comparison(prior,cp,docs,runner,old,candidate)
        backup_dir.mkdir()
        with backup.open("xb") as f: f.write(old);f.flush();os.fsync(f.fileno())
        pinned(backup,OLD)
        atomic(backup_dir/"rollback_manifest.json",canonical({"path":S,"original_sha256":OLD,"candidate_sha256":NEW,"prior_report_sha256":REPORT_HASH}))
        state["backup_directory"]=str(backup_dir)
        pinned(ROOT/S,OLD)
        atomic(ROOT/S,candidate);changed=True
        pinned(ROOT/S,NEW);say("PASS | one candidate installed with exact backup")
        result=backup_dir/"native_regression.json"
        subprocess.run([sys.executable,"-B","-u",str(Path(__file__).resolve()),"--installed",str(backup),str(result)],cwd=ROOT,check=True)
        payload=load(result)
        need(payload["status"]=="F7_6_R1_NATIVE_REGRESSION_PASSED" and len(payload["articles"])==2312 and payload["reused_verified_equivalent_documents"]==2304 and payload["fresh_target_executions"]==8 and len(payload["fresh_control_documents"])==3 and payload["negative_controls_passed"]==48,"Native regression authority")
        for p,h in ctx["protected_inputs"].items(): runner["pinned"](Path(p),NEW if Path(p)==ROOT/S else h)
        state.update(payload)
        state.update(status="F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION_PASSED",passed_documents=2312,failed_documents=[],manifest_documents=2312,
                     full_2312_article_linguistic_reproduction_certified=True,absolute_canonical_linguistic_offsets_certified=True,
                     application_source_patches=1,qualification_method="2304 exact prior checkpoint results with whole structural model equivalence; 8 fresh native targets; 3 fresh native controls")
    except BaseException as ex:
        state["errors"].append({"error":str(ex),"traceback":traceback.format_exc()});say(traceback.format_exc())
        if changed:
            try:
                pinned(ROOT/S,NEW);atomic(ROOT/S,pinned(backup,OLD));pinned(ROOT/S,OLD)
                state["rollback_completed"]=True;say("PASS | original reader restored")
            except BaseException as re:
                state["errors"].append({"error":"ROLLBACK FAILED: "+str(re)});say(str(re))
    atomic(out,canonical(state))
    say("\nSTATUS: "+state["status"])
    say("PASS: "+str(state.get("passed_documents",0))+"/2312")
    say("ERRORS: "+str(len(state["errors"])))
    say("ROLLBACK COMPLETED: "+str(state["rollback_completed"]))
    say("REPORT: "+str(out));say("REPORT SHA256: "+sha(out.read_bytes()))
    say("PRODUCTION ACTIVATION: NO-GO")
    return 0 if not state["errors"] else 1

if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="--installed":
        child(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        need(len(sys.argv)==1,"Unexpected arguments")
        sys.exit(main())

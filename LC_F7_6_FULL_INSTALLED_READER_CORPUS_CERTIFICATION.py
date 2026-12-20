"""F7.6: read-only, resumable native reader and canonical offset certification."""
import argparse, hashlib, importlib, importlib.metadata as metadata, json, os, re
import runpy, sys, time, traceback, tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT=Path.cwd().resolve()
HOME=Path.home()
F75="LC_F7_5_ABSOLUTE_OFFSETS_QUALIFICATION.py"
F75_HASH="e5a56419b484c8c11281159411ef45e942cc817cf1097bfc9b6daea2ab4b5fba"
RECOVERY="F7_5_R1_INSTALLED_QUALIFICATION_RECOVERY_20261219_170023_677033.json"
RECOVERY_HASH="64a448a5ae71323af95559d7f9be435aa152d443b6a12ea803aa0842895807f5"
N=2312
IDENTITY=("workspace_id","source_type","source_id","document_id","content_hash","body_ref")

class GlobalIntegrityError(RuntimeError): pass

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def say(s): print(s,flush=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def canonical(x): return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("utf-8")
def digest(x): return sha(canonical(x))
def filehash(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()
def pinned(p,h):
    need(p.is_file() and not p.is_symlink() and filehash(p)==h,"Fingerprint mismatch: "+str(p))
def load(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def write(p,data):
    fd,tmp=tempfile.mkstemp(prefix=".f76_",suffix=".tmp",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f: f.write(canonical(data));f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def safe_relative(rel):
    p=ROOT/rel
    need(not Path(rel).is_absolute() and p.resolve().is_relative_to(ROOT)
         and not p.is_symlink(),"Unsafe evidence path: "+rel)
    return p

def packages():
    result={}
    for d in metadata.distributions():
        name=d.metadata.get("Name")
        if name:
            name=re.sub(r"[-_.]+","-",name).lower()
            need(name not in result or result[name]==d.version,"Conflicting package versions: "+name)
            result[name]=d.version
    return result

def model_files():
    d=metadata.distribution("en-core-web-trf")
    files={}
    for rel in d.files or []:
        name=str(rel).replace("\\","/")
        if name.startswith("en_core_web_trf/") and "__pycache__" not in name and not name.endswith(".pyc"):
            p=Path(d.locate_file(rel))
            need(p.is_file() and not p.is_symlink(),"Model package file missing: "+name)
            files[name]=filehash(p)
    need(len(files)>5,"Model package inventory unavailable")
    return files

def readonly_guard():
    # Prevent this Python process from modifying the application repository.
    def protected(value):
        if isinstance(value,(str,bytes,os.PathLike)):
            try: return Path(os.fsdecode(value)).resolve().is_relative_to(ROOT)
            except (OSError,ValueError): return False
        return False
    def audit(event,args):
        if event=="open":
            path,mode,flags=args
            if isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_APPEND|os.O_CREAT|os.O_TRUNC):
                if protected(path): raise PermissionError("F7.6 read-only application boundary: "+str(path))
        elif event in {"os.remove","os.rmdir","os.mkdir","os.chmod","os.utime","os.truncate","os.chown"}:
            if args and protected(args[0]): raise PermissionError("F7.6 read-only application boundary: "+event)
        elif event in {"os.rename","os.link","os.symlink"}:
            if any(protected(a) for a in args[:2]): raise PermissionError("F7.6 read-only application boundary: "+event)
    sys.addaudithook(audit)

def prepare():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve(),"Use exact project virtual environment")
    need(sys.dont_write_bytecode,"Run Python with -B")
    pinned(ROOT/F75,F75_HASH);pinned(HOME/RECOVERY,RECOVERY_HASH)
    q=runpy.run_path(str(ROOT/F75))
    installed={k:b for k,(a,b) in q["EXPECTED"].items()}
    rec=load(HOME/RECOVERY);rows=rec["articles"]
    need(rec["status"]=="F7_5_ABSOLUTE_OFFSETS_QUALIFICATION_PASSED" and rec["absolute_offsets_sample_qualification"] is True
         and rec["errors"]==[] and rec["installed_fingerprints"]==installed
         and len(rows)==24 and {x["name"] for x in rows}=={"CANONICAL_%02d"%i for i in range(1,25)}
         and all(x["absolute_offsets_verified"] is True for x in rows)
         and {x["name"] for x in rows if x["consumer_chain_completed"]}=={"CANONICAL_12","CANONICAL_13","CANONICAL_16","CANONICAL_18"},"F7.5 report authority")
    d3,d4=q["helpers"]()
    d4["validate_backup"](ROOT,Path(rec["backup_directory"]).resolve())
    fixed,_,docs=q["protection"](d3)
    fixed[ROOT/F75]=F75_HASH;fixed[HOME/RECOVERY]=RECOVERY_HASH
    for rel,h in installed.items(): fixed[ROOT/rel]=h
    scope=load(HOME/q["SCOPE"])
    # Prior source authority plus explicitly qualified later replacements.
    for key in ("observed_native_source_fingerprints","installed_isolation_fingerprints","preserved_reader_fingerprints"):
        for rel,h in scope[key].items():
            path=safe_relative(rel)
            if path not in fixed: fixed[path]=h
    for p,h in fixed.items(): pinned(p,h)
    say("PASS | F7.5, five installed candidates, prior native sources and corpus authority")
    document_list=list(docs.values())
    need(len(document_list)==N,"Corpus count mismatch")
    need(len({m["record_path"] for m in document_list})==N and len({m["body_ref"] for m in document_list})==N,"Duplicate physical record/body path")
    for m in document_list:
        for rel,key in ((m["record_path"],"record_sha256"),(m["body_ref"],"body_file_sha256")):
            p=safe_relative(rel)
            if p in fixed: need(fixed[p]==m[key],"Conflicting corpus authority")
            fixed[p]=m[key]
    say("Verifying all 2,312 records and all 2,312 physical bodies...")
    for p,h in fixed.items(): pinned(p,h)
    say("PASS | Full physical corpus fingerprints")
    readonly_guard()
    get=q["imports"](d3)
    struct,native,prod,reader,entity=map(get,(q["S"],q["N"],q["P"],q["R"],q["E"]))
    repo=importlib.import_module(d3["REPOSITORY"])
    lifecycle=importlib.import_module("backend.server.stores.source_lifecycle_control")
    for workspace in sorted({m["workspace_id"] for m in document_list}):
        p=Path(lifecycle.lifecycle_control_path(workspace)).resolve()
        need(p.is_relative_to(ROOT) and p.is_file(),"Lifecycle registry unavailable: "+workspace)
        fixed[p]=filehash(p)
    # Pin exact package versions used by the qualified transformer.
    versions=packages()
    critical=("spacy","en-core-web-trf","torch","thinc","numpy","spacy-curated-transformers",
              "curated-transformers","curated-tokenizers","srsly","cymem","preshed","blis")
    for name in critical:
        need(versions.get(name)==scope["application_packages"].get(name) and name in versions,"Reader package version mismatch: "+name)
    model=model_files()
    say("PASS | Qualified linguistic model package versions and physical model files captured")
    native._load_linguistic_model()
    q["synthetic"](struct,native,prod)
    def check_imports():
        for name,mod in tuple(sys.modules.items()):
            if name=="backend" or name.startswith("backend."):
                file=getattr(mod,"__file__",None)
                if file:
                    path=Path(file).resolve()
                    if not path.is_relative_to(ROOT) or path not in fixed:
                        raise GlobalIntegrityError("Unqualified native backend dependency: "+str(path))
                    try: pinned(path,fixed[path])
                    except RuntimeError as ex: raise GlobalIntegrityError(str(ex)) from ex
    check_imports()
    ctx={"schema":"f76_context_v1","root":str(ROOT),"qualification_script_sha256":filehash(Path(__file__)),
         "manifest_sha256":fixed[HOME/q["MANIFEST"]],"authority_sha256":RECOVERY_HASH,
         "installed":installed,"protected_inputs":{str(p):h for p,h in fixed.items()},
         "packages":versions,"model_files":model,"python":sys.version,"python_executable_sha256":filehash(Path(sys.executable))}
    return q,prod,reader,entity,repo,document_list,fixed,ctx,check_imports

def iter_spans(e):
    for u in e["linguistic_units"]:
        for r in u["tokens"]: yield u["unit_id"],r,"text","tokens"
        for r in u["sentences"]: yield u["unit_id"],r,"surface_text","sentences"
    for k in ("candidate_concept_evidence","cross_context_anchor_observations","named_entity_grammatical_observations"):
        for rows in e[k].values():
            for r in rows: yield r["unit_id"],r,"surface_text",k
    for k in ("qualified_expression_evidence","named_entity_observations"):
        for r in e[k]: yield r["unit_id"],r,"surface_text",k
    for row in e["named_title_occurrence_observations"]:
        for r in [row["title_evidence"]]+row["body_evidence"]+row["entity_evidence"]:
            yield r["unit_id"],r,"surface_text","named_title_spans"
    for k in ("imperative_sentences","informative_sentence_observations"):
        for r in e["content_observations"][k]:
            yield r["unit_id"],r,"surface_text",k
            for obj in r.get("objects",[]): yield r["unit_id"],obj,"surface_text","statement_objects"

def verify_spans(prod,body,title,model,e):
    sources={"CANONICAL_BODY":body,"CANONICAL_TITLE":title}
    sections={x["section_id"]:x["section_title"] for x in model["sections"]}
    counts=Counter()
    for uid,row,field,kind in iter_spans(e):
        a,z=row["start_char"],row["end_char"]
        locs=prod.resolve_canonical_linguistic_span_v1(e,uid,a,z)
        need(bool(locs),"Missing projected span")
        for loc in locs:
            source=sections[loc["section_id"]] if loc["source_kind"]=="STRUCTURAL_SECTION_TITLE" else sources[loc["source_kind"]]
            start,end=loc["start_char"],loc["end_char"]
            need(type(start) is int and type(end) is int and 0<=start<end<=len(source) and source[start:end]==row[field],
                 "Canonical span mismatch: "+kind+" / "+uid)
            counts["resolved_"+loc["source_kind"]]+=1
        counts[kind]+=1
    return dict(counts)

def qualify(q,prod,reader,entity,repo,m):
    started=time.perf_counter()
    rp=ROOT/m["record_path"];bp=ROOT/m["body_ref"]
    pinned(rp,m["record_sha256"]);pinned(bp,m["body_file_sha256"])
    record=load(rp)
    need(all(record.get(k)==m[k] for k in IDENTITY+("title",)),"Canonical manifest-record identity mismatch")
    v=repo.verify_body(project_root=ROOT,workspace_id=m["workspace_id"],body_ref=m["body_ref"],
                       expected_content_hash=m["content_hash"],expected_body_length=record["body_length"],
                       expected_body_word_count=record["body_word_count"],return_verified_snapshot=True)
    body=v["verified_body_snapshot"]
    need(v["verification_status"]=="VERIFIED" and isinstance(body,str) and sha(body.encode("utf-8"))==m["content_hash"],
         "Exact native physical body verification")
    actual=reader.read_semantic_ready_article_v1(record,project_root=ROOT)
    need(actual["status"]=="SEMANTIC_RUNTIME_READING_COMPLETE" and all(actual.get(k)==m[k] for k in IDENTITY),"Native reader identity")
    need(actual["body_verification"]["verification_status"]=="VERIFIED" and actual["semantic_readiness"]["eligible"] is True,"Native readiness/body contract")
    need(all(actual.get(k) is False for k in ("semantic_understanding_completed","entity_concept_intelligence_performed",
         "phrase_neighborhood_intelligence_performed","reasoning_performed","learning_performed","memory_written","raw_uucd_body_used")),"Reader responsibility boundary")
    need(actual["final_domain_topic_reconciliation"]["final_primary_topic"] is None,"Premature topic interpretation")
    model=actual["semantic_reading_model"];e=actual["article_linguistic_evidence"]
    need(model["validation"]["valid"] is True and model["article"]["article_id"]==m["document_id"],"Native structure validity")
    need(model["structure_source"]=="canonical_uucd","Canonical UUCD structural authority")
    nonblank=[i for i,line in enumerate(body.splitlines()) if line.strip()]
    need([x["source_line_index"] for x in model["blocks"]]==nonblank,"Physical nonblank line coverage")
    need(e["evidence_provenance"]["absolute_canonical_offsets_certified"] is True,"Missing canonical offset certification")
    prod.validate_article_linguistic_evidence_v2(title=record["title"].strip(),semantic_reading_model=model,evidence=e)
    q["independent"](body,record["title"],model,e["reading_units"],e["canonical_offset_evidence"])
    counts=verify_spans(prod,body,record["title"],model,e)
    need(counts.get("tokens",0)==e["evidence_provenance"]["token_count"] and counts.get("sentences",0)==e["evidence_provenance"]["sentence_count"],"Linguistic inventory counts")
    intake=entity.validate_entity_concept_intake_v1(actual)
    need(intake["status"]=="ENTITY_CONCEPT_INTAKE_ACCEPTED" and intake["canonical_structure_verified"] is True
         and intake["document_id"]==m["document_id"] and intake["content_hash"]==m["content_hash"],"Actual entity intake contract")
    pinned(rp,m["record_sha256"]);pinned(bp,m["body_file_sha256"])
    return {"status":"PASS","document_id":m["document_id"],"workspace_id":m["workspace_id"],
            "source_type":m["source_type"],"record_sha256":m["record_sha256"],"body_sha256":m["body_file_sha256"],
            "evidence_sha256":digest(e),"native_reader_executed":True,"canonical_offsets_verified":True,
            "entity_intake_validated":True,"structure_source":model["structure_source"],
            "provenance":e["evidence_provenance"],"span_counts":counts,"elapsed_seconds":round(time.perf_counter()-started,3)}

def checkpoint(path,run_id,m):
    if not path.exists(): return None
    packed=load(path);row=packed["result"]
    need(packed["context_sha256"]==run_id and packed["result_sha256"]==digest(row),"Checkpoint integrity: "+str(path))
    need(row["status"]=="PASS" and row["document_id"]==m["document_id"] and row["workspace_id"]==m["workspace_id"]
         and row["record_sha256"]==m["record_sha256"] and row["body_sha256"]==m["body_file_sha256"]
         and all(row[k] is True for k in ("native_reader_executed","canonical_offsets_verified","entity_intake_validated")),"Checkpoint identity/qualification: "+str(path))
    return row

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--limit",type=int,default=0,help="Optional cap on new executions; 0 runs all.")
    args=parser.parse_args();need(args.limit>=0,"Invalid limit")
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    output=HOME/("F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION_"+stamp+".json")
    rows=[];errors=[];failed=[];resumed=0;executed=0;interrupted=False;context=None
    fixed={};checkpoint_dir=None;preservation=False
    try:
        q,prod,reader,entity,repo,docs,fixed,context,check_imports=prepare()
        run_id=digest(context)
        checkpoint_dir=HOME/("LINKCRAFTOR_F7_6_CHECKPOINTS_"+run_id[:24])
        need(not checkpoint_dir.resolve().is_relative_to(ROOT),"Checkpoint directory must be outside application")
        checkpoint_dir.mkdir(exist_ok=True)
        # OS-level lock releases on process exit, including interruption.
        import msvcrt
        lock=(checkpoint_dir/"execution.lock").open("a+b")
        lock.seek(0,os.SEEK_END)
        if lock.tell()==0: lock.write(b"0");lock.flush()
        lock.seek(0)
        try: msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError: raise RuntimeError("Another F7.6 execution is using this checkpoint directory")
        ctxfile=checkpoint_dir/"context.json"
        if ctxfile.exists(): need(load(ctxfile)==context,"Checkpoint context mismatch")
        else: write(ctxfile,context)
        say("CHECKPOINT DIRECTORY: "+str(checkpoint_dir))
        say("CORPUS: "+str(N)+" | production jobs: 0")
        for index,m in enumerate(docs,1):
            path=checkpoint_dir/("%04d.json"%index)
            cached=checkpoint(path,run_id,m)
            if cached is not None:
                rows.append(cached);resumed+=1;continue
            if args.limit and executed>=args.limit: continue
            try:
                row=qualify(q,prod,reader,entity,repo,m)
                check_imports()
                write(path,{"context_sha256":run_id,"result_sha256":digest(row),"result":row})
                rows.append(row);executed+=1
                say(f"PASS | {index}/{N} | {m['document_id']} | {row['elapsed_seconds']}s | tokens={row['provenance']['token_count']}")
            except (KeyboardInterrupt,GlobalIntegrityError): raise
            except Exception as ex:
                executed+=1
                failed.append({"index":index,"document_id":m["document_id"],"workspace_id":m["workspace_id"],
                               "error":str(ex),"exception_type":type(ex).__name__,"traceback":traceback.format_exc()})
                say(f"FAIL | {index}/{N} | {m['document_id']} | {type(ex).__name__}: {ex}")
            if index%100==0: say(f"PROGRESS | passed={len(rows)} failed={len(failed)} resumed={resumed}")
    except KeyboardInterrupt:
        interrupted=True;say("INTERRUPTED | completed checkpoints retained")
    except Exception as ex:
        errors.append({"error":str(ex),"traceback":traceback.format_exc()});say(traceback.format_exc())
    finally:
        if context is not None:
            try:
                for p,h in fixed.items(): pinned(p,h)
                need(packages()==context["packages"] and model_files()==context["model_files"],"Package/model changed during execution")
                preservation=True;say("PASS | All corpus, authority, lifecycle and pinned source inputs preserved")
            except Exception as ex:
                errors.append({"error":str(ex),"traceback":traceback.format_exc()})
                say(traceback.format_exc())
    total=Counter();types=Counter()
    for row in rows:
        total.update(row["span_counts"]);types[row["source_type"]]+=1
    complete=len(rows)==N and len({(r["workspace_id"],r["document_id"]) for r in rows})==N
    passed=complete and not errors and not failed and preservation and not interrupted
    status=("F7_6_FULL_INSTALLED_READER_CORPUS_CERTIFICATION_PASSED" if passed else
            "F7_6_INTERRUPTED_RESUMABLE" if interrupted else
            "F7_6_TARGETED_REVIEW_REQUIRED" if errors or failed else "F7_6_PARTIAL_RESUMABLE")
    result={"status":status,"manifest_documents":N,"passed_documents":len(rows),"failed_documents":failed,"errors":errors,
            "new_executions":executed,"reused_verified_checkpoints":resumed,"source_type_counts":dict(types),
            "span_totals":dict(total),"articles":rows,"protected_inputs_preserved":preservation,
            "context_sha256":digest(context) if context else None,"checkpoint_directory":str(checkpoint_dir) if checkpoint_dir else None,
            "full_2312_article_linguistic_reproduction_certified":passed,"absolute_canonical_linguistic_offsets_certified":passed,
            "full_26_layer_runtime_certification":False,"application_source_patches":0,"production_jobs_submitted":0,
            "worker_execution_invoked":False,"production_activation":"NO-GO"}
    write(output,result)
    say(f"\nSTATUS: {status}\nPASS: {len(rows)}/{N}\nFAIL: {len(failed)}\nERRORS: {len(errors)}\nRESUMED: {resumed}\nREPORT: {output}\nREPORT SHA256: {filehash(output)}\nPRODUCTION ACTIVATION: NO-GO")
    return 0 if passed else 1

if __name__=="__main__": sys.exit(main())

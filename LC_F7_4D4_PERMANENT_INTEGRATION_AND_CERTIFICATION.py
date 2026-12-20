"""Guarded local integration of four qualified reader-foundation modules.
Run with LinkCraftor backend/workers stopped. No production activation.
"""
import argparse
import copy
import hashlib
import importlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import traceback
import uuid
from datetime import datetime

BASE="backend/server/semantic_intelligence/"
STRUCTURE="backend/server/stores/semantic_article_reader.py"
PRODUCER=BASE+"article_linguistic_evidence_v2.py"
READER=BASE+"semantic_intelligence_runtime_reader_v1.py"
ENTITY=BASE+"entity_concept_intelligence_v1.py"
NATIVE=BASE+"contextual_topic_reader_v1.py"
# Installation order: validators and structure first, consumer and runtime last.
EXPECTED={
    STRUCTURE:("54ce127fa3ed300af5486f732e2c2e650a7069cdad1d8ac261a715b47006be83","5cacb02e97b6388acaa6146d2ef968583abab613b1b5e504d13daa87c3cbc9db"),
    PRODUCER:(None,"1d47bc6146166b2f5d2335a1c74fe141199a2682b84c5d2a0d1b48af1ec21639"),
    ENTITY:("c1bbe5092c0fb037a93c85a1459bab5e82cd1676c95cfcbcaa477a5d4d4eb58c","b15a0096d07d06a91168abe7eedbc0527585bc383763eeacb66dd16e360ec43e"),
    READER:("0e0123287a9c1f07ca489af1bddbe5a0978d7a792b5dd7a664a49e0045adeaa4","6d271fe970539e5e698eed3f9cbf69235e8905267c7025e39955b4648085aaa7"),
}
D3_REPORT="F7_4D3_R1_COMPLETE_EVIDENTIARY_RECONCILIATION_20261218_212101_286152.json"
D3_SHA="6583126474710883217cf4fb846ab0d481c134ede9c465acbd46dc75fdc4a814"
D3_RUNNER="LC_F7_4D3_COMPLETE_EVIDENTIARY_RECONCILIATION.py"
RUNNER_SHA="3bdaf4b17fcf9ac265866e255a39bbf9142e8121381738d9b5899f55e763d236"
C3_NAME="F7_4C3_INTELLIGENCE_INPUT_REQUIREMENTS_20261218_162446_123564.json"
C3_SHA="bb747127620119561d32a30b199af7a05c116fc5386c1467fdf70ef7db117e69"
C5_NAME="F7_4C5_COMBINED_COMPATIBILITY_QUALIFICATION_20261218_171244_450027.json"
C5_SHA="1d5304f2d03b0e5696deac553cc383dc526b3a1126f48100da19f1df62aa8af4"
F6_NAME="F6_6_FINAL_INTEGRATION_QUALIFICATION_20261218_145721_973511.json"
F6_SHA="cf5a01c8eb8bef33778cfbbb5766d0ac9b784be7ba109438e368e271245acb93"
TOTALS={"native_candidate_occurrences":17380,"recovered_anchor_occurrences":1,"qualified_expression_occurrences":25882,"informative_sentence_observations":1773,"tokens":39492,"sentences":2247,"grammatical_dependencies":37245}
NATIVE_ARTICLES={"CANONICAL_12","CANONICAL_13","CANONICAL_16","CANONICAL_18"}
NAMES={"CANONICAL_%02d"%i for i in range(1,25)}
IDENTITY=("workspace_id","document_id","source_type","content_hash","title")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def filehash(path):
    if path.exists():
        if not path.is_file() or path.is_symlink():
            raise RuntimeError("Not a regular file: "+str(path))
        return sha(path.read_bytes())
    return None

def need(condition,label):
    if not condition:
        raise RuntimeError(label)
    print("PASS | "+label,flush=True)

def read_pinned(path,expected):
    data=path.read_bytes()
    need(sha(data)==expected,"Exact fingerprint: "+str(path.name))
    return data

def load(path,expected):
    return json.loads(read_pinned(path,expected).decode("utf-8-sig"))

def write_atomic(path,data):
    # Individual same-directory replace; the durable backup is the multi-file rollback.
    fd,tmp=tempfile.mkstemp(prefix="."+path.name+".lc_",suffix=".tmp",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def write_json(path,obj):
    write_atomic(path,json.dumps(obj,indent=2,ensure_ascii=True).encode("utf-8"))

def state(root):
    return {rel:filehash(root/rel) for rel in EXPECTED}

def validate_backup(root,backup):
    manifest=json.loads((backup/"rollback_manifest.json").read_text(encoding="utf-8"))
    need(Path(manifest["root"]).resolve()==root,"Rollback manifest belongs to this repository")
    need(manifest["components"]=={k:{"original_sha256":a,"candidate_sha256":b} for k,(a,b) in EXPECTED.items()},"Exact rollback inventory")
    for rel,(old,new) in EXPECTED.items():
        if old is not None:
            need(filehash(backup/"originals"/rel)==old,"Backup fingerprint: "+rel)
    return manifest

def rollback(root,backup):
    manifest=validate_backup(root,backup)
    observed=state(root)
    # Never overwrite unknown edits made after this transaction.
    need(all(observed[rel] in (old,new) for rel,(old,new) in EXPECTED.items()),"Rollback target fingerprints recognized")
    for rel,(old,new) in reversed(list(EXPECTED.items())):
        path=root/rel
        current=filehash(path)
        if current==old:
            continue
        if current!=new:
            raise RuntimeError("Changed during rollback: "+rel)
        if old is None:
            path.unlink()
        else:
            write_atomic(path,(backup/"originals"/rel).read_bytes())
    need(state(root)=={k:a for k,(a,b) in EXPECTED.items()},"All original fingerprints restored")
    manifest["state"]="ROLLED_BACK"
    write_json(backup/"rollback_manifest.json",manifest)

def authority(root,home):
    d3=load(home/D3_REPORT,D3_SHA)
    c3=load(home/C3_NAME,C3_SHA)
    c5=load(home/C5_NAME,C5_SHA)
    f6=load(home/F6_NAME,F6_SHA)
    need(d3["status"]=="F7_4D3_COMPLETE_EVIDENTIARY_RECONCILIATION_PASSED" and d3["successful_assertions"]==297 and d3["failed_assertions"]==0 and not d3["errors"] and d3["articles_completed"]==24 and d3["protected_sources_preserved"] is True and d3["evidence_totals"]==TOTALS,"D3 R1 accepted complete evidence authority")
    need(c5["status"]=="F7_4C5_COMBINED_COMPATIBILITY_QUALIFICATION_PASSED" and c5["successful_assertions"]==102 and not c5["errors"],"C5 accepted compatibility authority")
    need(c3["source_capture_complete"] is True and c3["successful_assertions"]==52,"C3 accepted source authority")
    need(f6["isolated_integration_certified"] is True and f6["successful_assertions"]==104,"F6.6 accepted handoff authority")
    need(set(d3["candidate_files"])==set(EXPECTED),"Exactly four qualified components")
    need(all(d3["candidate_files"][k]==v for k,v in c5["candidate_files"].items()) and set(c5["candidate_files"])=={PRODUCER,READER,ENTITY},"Original three C5 candidates unchanged")
    rows=d3["article_results"]
    need(len(rows)==24 and {a["name"] for a in rows}==NAMES and all(a["validated"] is True for a in rows),"All 24 canonical records certified")
    for rel,(old,new) in EXPECTED.items():
        spec=d3["candidate_files"][rel]
        need(spec["original_sha256"]==old and spec["candidate_sha256"]==new,"Exact accepted candidate authority: "+rel)
    return d3,c3,f6

def protect(root,home,d3,c3):
    p={home/D3_REPORT:D3_SHA,home/C3_NAME:C3_SHA,home/C5_NAME:C5_SHA,home/F6_NAME:F6_SHA,root/D3_RUNNER:RUNNER_SHA}
    for row in c3["complete_intelligence_source_evidence"]:
        rel=row["path"]
        if rel not in EXPECTED:
            p[root/rel]=row["sha256"]
    for row in d3["article_results"]:
        path=Path(row["canonical_record_path"])
        expected=root/"backend/server/data/universal_unified_content_documents"/row["canonical_identity"]["workspace_id"]/"documents"/(row["canonical_identity"]["document_id"]+".json")
        need(path.resolve()==expected.resolve(),"Canonical record path: "+row["name"])
        p[path]=row["canonical_record_sha256"]
    for rel,spec in d3["candidate_files"].items():
        p[Path(spec["candidate_path"])]=spec["candidate_sha256"]
    return p

def validate_protected(p,label):
    wrong=[str(k) for k,v in p.items() if filehash(k)!=v]
    need(not wrong,label+(": "+str(wrong) if wrong else ""))

def installed_module(rel):
    name=rel[:-3].replace("/",".")
    mod=importlib.import_module(name)
    root=Path.cwd().resolve()
    need(Path(mod.__file__).resolve()==(root/rel).resolve(),"Actual installed module: "+name)
    if rel in EXPECTED:
        need(filehash(Path(mod.__file__))==EXPECTED[rel][1],"Installed module fingerprint: "+rel)
    return mod

def regression(output):
    root,home=Path.cwd().resolve(),Path.home()
    d3,c3,f6=authority(root,home)
    need(state(root)=={k:b for k,(a,b) in EXPECTED.items()},"Four installed candidate fingerprints")
    protected=protect(root,home,d3,c3)
    validate_protected(protected,"Protected sources and records unchanged before installed qualification")
    d3_helpers=runpy.run_path(str(root/D3_RUNNER))
    # Real installed modules under isolated parent namespaces; no application server startup.
    package=d3_helpers["package"]
    package(root,"backend",True)
    package(root,"backend.server",True)
    package(root,d3_helpers["PKG"],True)
    package(root,"backend.server.stores",True)
    structural=installed_module(STRUCTURE)
    producer=installed_module(PRODUCER)
    entity=installed_module(ENTITY)
    reader=installed_module(READER)
    native=installed_module(NATIVE)
    need(producer.native is native and reader.read_semantic_article_v1 is structural.read_semantic_article_v1,"Runtime and producer reference actual installed dependencies")
    phrase=installed_module(BASE+"phrase_neighborhood_intelligence_v1.py")
    topic=installed_module(BASE+"topic_intent_intelligence_v1.py")
    section=installed_module(BASE+"section_evidence_intelligence_v1.py")
    repo=importlib.import_module(d3_helpers["REPOSITORY"])
    persistence=importlib.import_module(d3_helpers["PERSISTENCE"])
    dynname,dynhash=d3_helpers["REPORTS"]["DYNAMIC"]
    dynamic=load(home/dynname,dynhash)
    aname,ahash=d3_helpers["FINAL_ARCHIVE"]
    archive=d3_helpers["evidence_index"](load(home/aname,ahash),dynamic["article_results"])
    handoff=load(Path(f6["native_handoff_evidence_path"]),f6["native_handoff_evidence_sha256"])
    reference={a["name"]:a for a in handoff["articles"]}
    need(set(reference)=={"CANONICAL_12","CANONICAL_13"},"Two exact accepted native handoff references")
    protected[home/dynname]=dynhash
    protected[home/aname]=ahash
    protected[Path(f6["native_handoff_evidence_path"])]=f6["native_handoff_evidence_sha256"]
    rows=[]
    for row in d3["article_results"]:
        name=row["name"]
        ident=row["canonical_identity"]
        record_path=Path(row["canonical_record_path"])
        record=load(record_path,row["canonical_record_sha256"])
        need(all(record.get(k)==ident[k] for k in IDENTITY),name+" exact canonical identity")
        persistence.verify_persisted_record_integrity_v1(record)
        v=repo.verify_body(project_root=root,workspace_id=ident["workspace_id"],body_ref=record["body_ref"],expected_content_hash=record["content_hash"],expected_body_length=record["body_length"],expected_body_word_count=record["body_word_count"],return_verified_snapshot=True)
        body=v.get("verified_body_snapshot")
        need(v.get("verification_status")=="VERIFIED" and isinstance(body,str) and sha(body.encode("utf-8"))==ident["content_hash"],name+" canonical body verified")
        model=structural.read_semantic_article_v1(body,article_id=ident["document_id"],source_url=record.get("canonical_url"),title=record.get("title"),canonical_structure=record.get("structure"),canonical_h1=record.get("h1"))
        need(model["validation"]["valid"] is True and model["structure_source"]=="canonical_uucd",name+" installed structural reader qualified")
        evidence=archive[name]
        need(producer.validate_article_linguistic_evidence_v2(title=ident["title"],semantic_reading_model=model,evidence=evidence) is evidence,name+" installed validator accepts archived evidence")
        result={"name":name,"structure_and_evidence_validated":True,"native_runtime_executed":False}
        if name in NATIVE_ARTICLES:
            print("NATIVE RUNTIME:",name,flush=True)
            actual=reader.read_semantic_ready_article_v1(record,project_root=root)
            need(actual["status"]=="SEMANTIC_RUNTIME_READING_COMPLETE" and all(actual.get(k)==ident[k] for k in ("workspace_id","document_id","source_type","content_hash")),name+" installed native reader identity")
            need(actual["article_linguistic_evidence"]==evidence,name+" full native linguistic output exactly matches archive")
            need(actual["semantic_understanding_completed"] is False and actual["memory_written"] is False and actual["entity_concept_intelligence_performed"] is False and actual["final_domain_topic_reconciliation"]["final_primary_topic"] is None,name+" reader responsibility boundary preserved")
            intake=entity.validate_entity_concept_intake_v1(actual)
            need(intake["status"]=="ENTITY_CONCEPT_INTAKE_ACCEPTED" and intake["canonical_structure_verified"] is True,name+" installed entity intake accepted")
            if name in reference:
                need(intake==reference[name]["intake_output"],name+" exact previous intake result reproduced")
            before=copy.deepcopy(actual)
            e=entity.run_entity_concept_intelligence_v1(actual)
            p=phrase.run_phrase_neighborhood_intelligence_v1(e)
            t=topic.run_topic_intent_intelligence_v1(p,actual)
            s=section.build_section_evidence_units_v1(t,p,e,actual)
            s=section.map_structural_evidence_v1(s,actual)
            s=section.attach_entity_concept_evidence_v1(s,e)
            s=section.attach_phrase_neighborhood_evidence_v1(s,p)
            s=section.attach_topic_intent_evidence_v1(s,t)
            s=section.extract_statement_claim_evidence_v1(s,actual)
            s=section.score_evidence_strength_v1(s)
            s=section.measure_evidence_coverage_v1(s)
            s=section.flag_contradiction_insufficient_evidence_v1(s)
            s=section.build_final_section_evidence_result_v1(s)
            need(e["status"]=="ENTITY_CONCEPT_INTELLIGENCE_COMPLETE" and p["status"]=="PHRASE_NEIGHBORHOOD_INTELLIGENCE_COMPLETE" and t["status"]=="TOPIC_INTENT_INTELLIGENCE_COMPLETE" and s["status"]=="SECTION_EVIDENCE_RESULT_COMPLETE",name+" installed four-stage consumer chain complete")
            need(all(x.get("document_id")==ident["document_id"] and x.get("content_hash")==ident["content_hash"] for x in (e,p,t,s)),name+" downstream canonical identity preserved")
            need(actual==before,name+" consumer chain preserved native reader evidence")
            for field in ("qualified_expression_evidence","grammatical_relationship_evidence"):
                bad=copy.deepcopy(actual)
                bad["article_linguistic_evidence"][field].clear()
                try:
                    entity.validate_entity_concept_intake_v1(bad)
                except entity.EntityConceptIntelligenceError:
                    need(True,name+" rejects corrupted "+field)
                else:
                    raise RuntimeError(name+" accepted corrupted "+field)
            result.update(native_runtime_executed=True,consumer_chain_completed=True,negative_controls=2)
        rows.append(result)
    need(len(rows)==24 and {r["name"] for r in rows if r["native_runtime_executed"]}==NATIVE_ARTICLES,"24 installed evidence validations and four actual native consumer chains")
    validate_protected(protected,"All protected sources, records, evidence archives and reports unchanged")
    need(state(root)=={k:b for k,(a,b) in EXPECTED.items()},"Four installed sources unchanged during regression")
    write_json(output,{"status":"INSTALLED_REGRESSION_PASSED","articles":rows,"native_runtime_executions":4,"production_activation":"NO-GO"})
    return 0

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--regression",type=Path)
    parser.add_argument("--rollback",type=Path)
    args=parser.parse_args()
    root,home=Path.cwd().resolve(),Path.home()
    need(Path(sys.executable).resolve()==(root/".venv/Scripts/python.exe").resolve(),"Exact project virtual environment")
    if args.rollback:
        rollback(root,args.rollback.resolve())
        return 0
    if args.regression:
        return regression(args.regression)
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup=home/("LINKCRAFTOR_F7_4D4_BACKUP_"+stamp)
    report=home/("F7_4D4_PERMANENT_INTEGRATION_AND_CERTIFICATION_"+stamp+".json")
    journal=None
    errors=[]
    rolled_back=False
    certified=False
    regression_result=None
    try:
        d3,c3,f6=authority(root,home)
        p=protect(root,home,d3,c3)
        validate_protected(p,"All pre-install protected files match accepted fingerprints")
        need(state(root)=={k:a for k,(a,b) in EXPECTED.items()},"Exact original installation state")
        staged={}
        for rel,(old,new) in EXPECTED.items():
            candidate=Path(d3["candidate_files"][rel]["candidate_path"])
            staged[rel]=read_pinned(candidate,new)
            compile(staged[rel],rel,"exec")
        backup.mkdir(exist_ok=False)
        for rel,(old,new) in EXPECTED.items():
            if old is not None:
                path=backup/"originals"/rel
                path.parent.mkdir(parents=True,exist_ok=True)
                data=read_pinned(root/rel,old)
                with path.open("xb") as f:
                    f.write(data); f.flush(); os.fsync(f.fileno())
        journal={"root":str(root),"components":{k:{"original_sha256":a,"candidate_sha256":b} for k,(a,b) in EXPECTED.items()},"state":"BACKED_UP","transaction_id":uuid.uuid4().hex}
        write_json(backup/"rollback_manifest.json",journal)
        validate_backup(root,backup)
        print("ROLLBACK BACKUP:",backup,flush=True)
        journal["state"]="INSTALLING"
        write_json(backup/"rollback_manifest.json",journal)
        for rel,(old,new) in EXPECTED.items():
            need(filehash(root/rel)==old,"Pre-replacement guard: "+rel)
            write_atomic(root/rel,staged[rel])
            need(filehash(root/rel)==new,"Installed exact candidate: "+rel)
        journal["state"]="INSTALLED_PENDING_REGRESSION"
        write_json(backup/"rollback_manifest.json",journal)
        # No stale modules: execute regression in a fresh Python interpreter.
        result_path=backup/"installed_regression.json"
        child=subprocess.run([sys.executable,"-B","-u",str(Path(__file__).resolve()),"--regression",str(result_path)],cwd=str(root),check=False)
        need(child.returncode==0 and result_path.is_file(),"Fresh-process installed regression passed")
        regression_result=json.loads(result_path.read_text(encoding="utf-8"))
        need(regression_result.get("status")=="INSTALLED_REGRESSION_PASSED" and len(regression_result["articles"])==24 and regression_result["native_runtime_executions"]==4,"Exact installed qualification result")
        validate_protected(p,"All externally protected inputs preserved")
        need(state(root)=={k:b for k,(a,b) in EXPECTED.items()},"Final four installed fingerprints")
        journal["state"]="CERTIFIED"
        write_json(backup/"rollback_manifest.json",journal)
        certified=True
    except BaseException as exc:
        errors.append({"error":str(exc),"traceback":traceback.format_exc()})
        print("ERROR:",repr(exc),flush=True)
        if journal is not None:
            try:
                rollback(root,backup)
                rolled_back=True
            except BaseException as rollback_exc:
                errors.append({"rollback_error":str(rollback_exc),"traceback":traceback.format_exc()})
                print("ROLLBACK REVIEW REQUIRED:",repr(rollback_exc),flush=True)
    result={"status":"F7_4D4_PERMANENT_INTEGRATION_AND_CERTIFICATION_PASSED" if certified else "F7_4D4_REVIEW_REQUIRED","permanent_integration_certified":certified,"rollback_completed":rolled_back,"backup_directory":str(backup) if backup.exists() else None,"installed_fingerprints":state(root),"installed_regression":regression_result,"errors":errors,"full_2312_article_linguistic_reproduction_certified":False,"full_26_layer_runtime_certification":False,"absolute_canonical_linguistic_offsets_certified":False,"production_jobs_submitted":0,"production_activation":"NO-GO"}
    write_json(report,result)
    print("\nSTATUS:",result["status"],"\nROLLBACK COMPLETED:",rolled_back,"\nERRORS:",len(errors),"\nREPORT:",report,"\nREPORT SHA256:",filehash(report),"\nPRODUCTION ACTIVATION: NO-GO",flush=True)
    return 0 if certified else 1

if __name__=="__main__":
    sys.exit(main())

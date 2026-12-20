"""F7.4D3: reconcile the exact 24-article archive, using the C4/C5 contract.
No transformer execution, source modification, or production jobs.
"""
import copy
import hashlib
import importlib
import json
import sys
import traceback
import types
from collections import Counter
from datetime import datetime
from pathlib import Path

BASE = "backend/server/semantic_intelligence/"
PKG = BASE.rstrip("/").replace("/", ".")
PRODUCER = BASE + "article_linguistic_evidence_v2.py"
ENTITY = BASE + "entity_concept_intelligence_v1.py"
READER = BASE + "semantic_intelligence_runtime_reader_v1.py"
NATIVE = BASE + "contextual_topic_reader_v1.py"
STRUCTURE = "backend/server/stores/semantic_article_reader.py"
REPOSITORY = "backend.server.universal_article_body_store.body_store_repository_v1"
PERSISTENCE = "backend.server.universal_unified_content_document.uucd_persistence_v1"
REPORTS = {
    "C3": ("F7_4C3_INTELLIGENCE_INPUT_REQUIREMENTS_20261218_162446_123564.json", "bb747127620119561d32a30b199af7a05c116fc5386c1467fdf70ef7db117e69"),
    "C4": ("F7_4C4_EVIDENCE_CONTRACT_QUALIFICATION_20261218_170144_667160.json", "4b0eb3de8fde7b4e1c5935730b560a27b1c848d28749b4ae6ecdc82c73eef512"),
    "C5": ("F7_4C5_COMBINED_COMPATIBILITY_QUALIFICATION_20261218_171244_450027.json", "1d5304f2d03b0e5696deac553cc383dc526b3a1126f48100da19f1df62aa8af4"),
    "F6": ("F6_6_FINAL_INTEGRATION_QUALIFICATION_20261218_145721_973511.json", "cf5a01c8eb8bef33778cfbbb5766d0ac9b784be7ba109438e368e271245acb93"),
    "DYNAMIC": ("F6_3_4_R2_DYNAMIC_ARTICLE_QUALIFICATION_20261218_135117_235334.json", "8140e4abb65663dd90acdc5d984e9d76ec3222cc285e1695933c0850e2aff99a"),
}
FINAL_ARCHIVE=("F6_5_R1_COMPLETE_RECONCILED_EVIDENCE_20261218_144618_672967.json","73a508ab69188ad1a157568ca1700c56796f9093921d91268963c29b99ef674f")
ORIGINAL_ARCHIVE=("F6_3_4_R2_COMPLETE_DYNAMIC_EVIDENCE_20261218_135117_235334.json","a547c30712f85289df36bb17656d5598f7f0d0011ddb0c5ea54619c88b52c20f")
MANIFEST=("F7_QUALIFIED_CORPUS_EXECUTION_MANIFEST_20261215_222701_573161.json","3a1519b864b18a1bcfcb436294b02bb3dd14f8283bd17a23e96355bc30b60b37")
EXPECTED = {
    PRODUCER: "1d47bc6146166b2f5d2335a1c74fe141199a2682b84c5d2a0d1b48af1ec21639",
    ENTITY: "b15a0096d07d06a91168abe7eedbc0527585bc383763eeacb66dd16e360ec43e",
    READER: "6d271fe970539e5e698eed3f9cbf69235e8905267c7025e39955b4648085aaa7",
}
NAMES = {"CANONICAL_%02d" % i for i in range(1,25)}
EVIDENCE_SCHEMA = "semantic_article_linguistic_evidence_v2"
IDENTITY = ("workspace_id","document_id","source_type","content_hash","title")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def evidence_index(archive, authorities):
    """Identify full evidence by its actual schema/title, never a guessed container key."""
    indexed = {}
    by_title = {r["canonical_identity"]["title"]:r["name"] for r in authorities}
    if len(by_title) != len(authorities):
        raise ValueError("Ambiguous canonical titles in accepted authority")
    def visit(value, inherited_name=None):
        if isinstance(value, dict):
            label = value.get("name")
            if isinstance(label,str) and label in NAMES:
                inherited_name = label
            if value.get("schema_version") == EVIDENCE_SCHEMA:
                units=value["reading_units"]
                titles=[u["text"] for u in units if u["unit_id"]=="TITLE" and u["region"]=="TITLE"]
                if len(titles)!=1 or titles[0] not in by_title:
                    raise ValueError("Unrecognized archive title")
                name=by_title[titles[0]]
                if inherited_name is not None and inherited_name!=name:
                    raise ValueError("Archive name/title mismatch")
                if name in indexed:
                    raise ValueError("Duplicate archive evidence for "+name)
                indexed[name]=value
                return
            for key,child in value.items():
                visit(child,key if key in NAMES else inherited_name)
        elif isinstance(value,list):
            for child in value:
                visit(child,inherited_name)
    visit(archive)
    if set(indexed)!=NAMES:
        raise ValueError("Archive evidence inventory mismatch: "+str(sorted(set(indexed)))+"; root keys: "+str(list(archive)[:20] if isinstance(archive,dict) else type(archive).__name__))
    return indexed

def grouped_count(rows):
    return sum(len(items) for items in rows.values())

def counts(e):
    return {
        "native_candidate_occurrences":grouped_count(e["candidate_concept_evidence"]),
        "recovered_anchor_occurrences":grouped_count(e["cross_context_anchor_observations"]),
        "qualified_expression_occurrences":len(e["qualified_expression_evidence"]),
        "informative_sentence_observations":len(e["content_observations"]["informative_sentence_observations"]),
        "tokens":sum(len(u["tokens"]) for u in e["linguistic_units"]),
        "sentences":sum(len(u["sentences"]) for u in e["linguistic_units"]),
        "grammatical_dependencies":len(e["grammatical_relationship_evidence"]),
    }

def spans(e):
    return {(r["unit_id"],r["start_char"],r["end_char"],r["surface_text"]) for r in e["qualified_expression_evidence"]}

def package(root,name, search_real=False):
    if name in sys.modules:
        raise RuntimeError("Unexpected preloaded module "+name)
    m=types.ModuleType(name)
    m.__package__=name
    m.__path__=[str(root.joinpath(*name.split(".")))] if search_real else []
    sys.modules[name]=m
    if "." in name:
        parent,short=name.rsplit(".",1)
        setattr(sys.modules[parent],short,m)

def load_exact(root,relative,data):
    name=relative[:-3].replace("/",".")
    m=types.ModuleType(name)
    m.__file__=str(root/relative)
    m.__package__,short=name.rsplit(".",1)
    sys.modules[name]=m
    setattr(sys.modules[m.__package__],short,m)
    exec(compile(data,str(root/relative),"exec"),m.__dict__)
    return m

def main():
    root,home=Path.cwd().resolve(),Path.home()
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    report_path=home/("F7_4D3_COMPLETE_EVIDENTIARY_RECONCILIATION_"+stamp+".json")
    checks,errors,results,protected,absent=[],[],[],{},[]
    totals=Counter()
    candidates={}
    def check(label,ok):
        checks.append({"name":label,"passed":bool(ok)})
        print(("PASS" if ok else "FAIL")+" | "+label,flush=True)
        if not ok:
            raise RuntimeError(label)
    def read(path,expected=None):
        data=path.read_bytes()
        actual=sha(data)
        if expected is not None:
            check("Exact fingerprint: "+path.name,actual==expected)
        if path in protected and protected[path]!=actual:
            raise RuntimeError("Protected file changed: "+str(path))
        protected[path]=actual
        return data
    def load(path,expected=None):
        return json.loads(read(path,expected).decode("utf-8-sig"))
    def preserved():
        return all(p.is_file() and sha(p.read_bytes())==h for p,h in protected.items()) and all(not p.exists() for p in absent)
    try:
        check("Exact virtual environment",Path(sys.executable).resolve()==(root/".venv/Scripts/python.exe").resolve())
        r={k:load(home/n,h) for k,(n,h) in REPORTS.items()}
        c3,c4,c5,f6,dynamic=(r[k] for k in ("C3","C4","C5","F6","DYNAMIC"))
        check("C3 accepted",c3["source_capture_complete"] is True and c3["successful_assertions"]==52)
        check("C4 accepted",c4["status"]=="F7_4C4_EVIDENCE_CONTRACT_QUALIFICATION_PASSED" and c4["successful_assertions"]==97)
        check("C5 accepted",c5["status"]=="F7_4C5_COMBINED_COMPATIBILITY_QUALIFICATION_PASSED" and c5["successful_assertions"]==102 and not c5["errors"])
        check("F6.6 accepted",f6["isolated_integration_certified"] is True and f6["successful_assertions"]==104)
        check("Dynamic archive authority accepted",dynamic["qualification_gate_passed"] is True and dynamic["articles_completed"]==24 and dynamic["failed_assertions"]==0)
        authorities=dynamic["article_results"]
        check("Exactly 24 canonical identities",len(authorities)==24 and {a["name"] for a in authorities}==NAMES and len({tuple(a["canonical_identity"][k] for k in IDENTITY) for a in authorities})==24)
        load(home/MANIFEST[0],MANIFEST[1])
        current={i["path"]:read(root/i["path"],i["sha256"]) for i in c3["complete_intelligence_source_evidence"]}
        check("C4/C5 exact candidate map",c4["candidate_files"]==c5["candidate_files"] and set(c5["candidate_files"])==set(EXPECTED))
        staged={}
        for rel,hash_value in EXPECTED.items():
            spec=c5["candidate_files"][rel]
            check("Accepted C5 candidate: "+rel,spec["candidate_sha256"]==hash_value and spec["original_sha256"]==f6["candidate_files"][rel]["original_sha256"])
            staged[rel]=read(Path(spec["candidate_path"]),hash_value)
            compile(staged[rel],rel,"exec")
            if spec["original_sha256"] is None:
                check("Producer remains uninstalled",not (root/rel).exists())
                absent.append(root/rel)
            else:
                read(root/rel,spec["original_sha256"])
            candidates[rel]=spec
        original=evidence_index(load(home/ORIGINAL_ARCHIVE[0],ORIGINAL_ARCHIVE[1]),authorities)
        final=evidence_index(load(home/FINAL_ARCHIVE[0],FINAL_ARCHIVE[1]),authorities)
        check("Both full archives contain each canonical article exactly once",set(original)==set(final)==NAMES)
        handoff=load(Path(f6["native_handoff_evidence_path"]),f6["native_handoff_evidence_sha256"])
        handoffs={x["name"]:x for x in handoff["articles"]}
        check("Accepted native handoff inventory",set(handoffs)=={"CANONICAL_12","CANONICAL_13"} and len(handoff["articles"])==2)
        # Isolate application package initializers; use actual repository functions.
        package(root,"backend",True)
        package(root,"backend.server",True)
        package(root,PKG)
        package(root,"backend.server.stores",True)
        native=load_exact(root,NATIVE,current[NATIVE])
        producer=load_exact(root,PRODUCER,staged[PRODUCER])
        structure=load_exact(root,STRUCTURE,current[STRUCTURE])
        # Known canonical functions invoked by the exact staged runtime reader.
        for module_name in (REPOSITORY,PERSISTENCE):
            read(root.joinpath(*module_name.split(".")).with_suffix(".py"))
        repo=importlib.import_module(REPOSITORY)
        persistence=importlib.import_module(PERSISTENCE)
        check("Actual canonical repository and persistence entrypoints",callable(repo.verify_body) and callable(persistence.verify_persisted_record_integrity_v1))
        check("Exact producer validator loaded",producer.native is native and callable(producer.validate_article_linguistic_evidence_v2))
        for a in authorities:
            name=a["name"]
            print("\nARTICLE:",name,flush=True)
            try:
                def itemcheck(label,ok):
                    check(name+" | "+label,ok)
                ident=a["canonical_identity"]
                workspace,doc=ident["workspace_id"],ident["document_id"]
                itemcheck("Safe canonical record identity",all(isinstance(x,str) and x and Path(x).name==x and x not in (".","..") for x in (workspace,doc)))
                # Same verified UUCD repository layout as the accepted F6.6 record.
                record_path=root/"backend/server/data/universal_unified_content_documents"/workspace/"documents"/(doc+".json")
                record=load(record_path)
                itemcheck("Canonical persisted record matches accepted article identity",all(record.get(k)==ident[k] for k in IDENTITY) and record.get("schema_version")=="universal_unified_content_document_v2" and record.get("body_status")=="STORED_AND_VERIFIED")
                persistence.verify_persisted_record_integrity_v1(record)
                v=repo.verify_body(project_root=root,workspace_id=workspace,body_ref=record["body_ref"],expected_content_hash=record["content_hash"],expected_body_length=record["body_length"],expected_body_word_count=record["body_word_count"],return_verified_snapshot=True)
                body=v.get("verified_body_snapshot")
                itemcheck("Canonical body verified",v.get("verification_status")=="VERIFIED" and v.get("body_returned") is True and isinstance(body,str) and sha(body.encode("utf-8"))==ident["content_hash"])
                model=structure.read_semantic_article_v1(body,article_id=doc,source_url=record.get("canonical_url"),title=record.get("title"),canonical_structure=record.get("structure"),canonical_h1=record.get("h1"))
                itemcheck("Canonical structural model valid",model["validation"]["valid"] is True and model["structure_source"]=="canonical_uucd")
                old,new=original[name],final[name]
                before=copy.deepcopy(new)
                itemcheck("Strengthened validator accepts complete archived evidence",producer.validate_article_linguistic_evidence_v2(title=ident["title"],semantic_reading_model=model,evidence=new) is new)
                n=counts(new)
                itemcheck("All original linguistic evidence retained except permitted expression additions",all(new[k]==old[k] for k in ("reading_units","heading_mappings","blank_blocks","linguistic_units","candidate_concept_evidence","named_entity_observations","cross_context_anchor_observations","named_entity_grammatical_observations","named_title_occurrence_observations","grammatical_relationship_evidence","content_observations")))
                old_span,new_span=spans(old),spans(new)
                itemcheck("No previously qualified expression spans lost",old_span<=new_span and len(new_span)==n["qualified_expression_occurrences"] and len(old_span)==len(old["qualified_expression_evidence"]))
                baseline_map={"native_candidate_occurrences":"candidate_occurrences","recovered_anchor_occurrences":"anchor_occurrences","informative_sentence_observations":"informative_sentence_observations","tokens":"tokens","sentences":"sentences","grammatical_dependencies":"grammatical_dependencies"}
                itemcheck("Per-article evidence counts reconcile to accepted extraction",all(n[k]==a[v] for k,v in baseline_map.items()) and len(old_span)==a["expression_occurrences"])
                added=len(new_span-old_span)
                itemcheck("Final archived evidence unchanged by validation",new==before)
                if name in handoffs:
                    itemcheck("Exact native handoff matches final archive",handoffs[name]["reader_output"]["article_linguistic_evidence"]==new)
                totals.update(n)
                results.append({"name":name,"canonical_identity":ident,"counts":n,"additional_expression_spans":added,"canonical_record_path":str(record_path),"canonical_record_sha256":protected[record_path],"validated":True})
            except Exception as exc:
                errors.append({"article":name,"error":str(exc),"traceback":traceback.format_exc()})
                print("ARTICLE ERROR:",name,str(exc),flush=True)
        check("All 24 canonical articles reconcile",len(results)==24 and not errors)
        check("Exactly one final expression correction retained",sum(x["additional_expression_spans"] for x in results)==1)
        check("Complete evidence inventory matches F6.6 accepted totals",dict(totals)==f6["evidence_totals"])
        check("All protected records, archives, candidates and sources unchanged",preserved())
    except Exception as exc:
        errors.append({"error":str(exc),"traceback":traceback.format_exc()})
        print("ERROR:",str(exc),flush=True)
    passed=not errors and len(results)==24 and all(x["passed"] for x in checks) and preserved()
    report={"status":"F7_4D3_COMPLETE_EVIDENTIARY_RECONCILIATION_PASSED" if passed else "F7_4D3_EVIDENTIARY_RECONCILIATION_REVIEW_REQUIRED","successful_assertions":sum(x["passed"] for x in checks),"failed_assertions":sum(not x["passed"] for x in checks),"errors":errors,"assertions":checks,"articles_completed":len(results),"article_results":results,"evidence_totals":dict(totals),"candidate_files":candidates,"protected_sources_preserved":preserved(),"reader_transformer_executions":0,"full_2312_article_linguistic_reproduction_certified":False,"absolute_canonical_offsets_certified":False,"full_26_layer_runtime_certification":False,"permanent_integration_certified":False,"application_source_patches":0,"production_jobs_submitted":0,"production_activation":"NO-GO"}
    with report_path.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,ensure_ascii=True)
    print("\nSTATUS:",report["status"],"\nPASS:",report["successful_assertions"],"FAIL:",report["failed_assertions"],"ERRORS:",len(errors),"\nARTICLES:",len(results),"\nEVIDENCE TOTALS:",dict(totals))
    print("REPORT:",report_path,"\nREPORT SHA256:",sha(report_path.read_bytes()))
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    return 0 if passed else 1

if __name__=="__main__":
    sys.exit(main())

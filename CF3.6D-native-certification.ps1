$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"
@'
import ast
import copy
import hashlib
import json
import os
import shutil
import sys
import tempfile

from pathlib import Path
from collections import Counter
from unittest.mock import patch

from backend.server.stores import (
    source_lifecycle_control as lc,
)

from backend.server.universal_unified_content_document import (
    uucd_persistence_v1 as persistence,
    uucd_engine_v1 as engine,
)

from backend.server.runtime import (
    canonical_uucd_execution_adapter_v1 as adapter,
    lifecycle_eligibility_runtime_handler_v1 as handler,
)

from backend.server.semantic_intelligence import (
    semantic_intelligence_runtime_reader_v1 as reader,
)

print("=" * 72)
print("CF3.6D - FINAL DOWNSTREAM COMPATIBILITY CERTIFICATION")
print("=" * 72)

project = Path.cwd().resolve()
data = project / "backend/server/data"

passed = 0

def check(label, condition):
    global passed

    if not condition:
        raise RuntimeError("FAIL | " + label)

    passed += 1
    print("PASS |", label, flush=True)

def state(path):
    return (
        hashlib.sha256(path.read_bytes()).hexdigest(),
        path.stat().st_mtime_ns,
    )

def inventory():
    return {
        path: state(path)

        for name in (
            "source_lifecycle_controls",
            "universal_unified_content_documents",
            "universal_article_body_store",
            "uploaded_document_unified_content",
        )

        for path in (data / name).rglob("*")
        if path.is_file()
    }

production_before = inventory()

implementation_before = {
    Path(module.__file__).resolve():
        state(Path(module.__file__).resolve())

    for module in (
        lc, persistence, engine,
        adapter, handler, reader,
    )
}

print("Production artifacts captured:", len(production_before))

print("\n--- A. SHARED INTEGRITY AUTHORITY INTEGRATION ---")

verify = persistence.verify_persisted_record_integrity_v1

check(
    "Canonical shared integrity authority available",
    callable(verify),
)

for module, name in (
    (
        persistence,
        "load_persisted_uucd_for_runtime_v1",
    ),
    (
        persistence,
        "persist_version_aware_envelope_v1",
    ),
    (
        handler,
        "evaluate_lifecycle_eligibility_v1",
    ),
    (
        reader,
        "read_semantic_ready_article_v1",
    ),
):

    tree = ast.parse(
        Path(module.__file__).read_text(
            encoding="utf-8-sig"
        )
    )

    function = next(
        node for node in tree.body

        if isinstance(node, ast.FunctionDef)
        and node.name == name
    )

    calls = [
        node for node in ast.walk(function)

        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id
        == "verify_persisted_record_integrity_v1"
    ]

    check(
        "Shared authority integrated: " + name,
        len(calls) == 1,
    )

print("\n--- B. COMPLETE CANONICAL INVENTORY ---")

distribution = Counter()
samples = {}
verified = 0
resolved = 0
ready_count = 0
runtime_loaded = 0

registries = {}

for path in sorted(
    (
        data / "universal_unified_content_documents"
    ).glob("*/documents/*.json")
):

    record = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    original = copy.deepcopy(record)

    finalized = verify(record)

    if record != original:
        raise RuntimeError("Canonical verifier modified input.")

    if finalized["document_id"] != record["document_id"]:
        raise RuntimeError("Canonical identity changed.")

    verified += 1

    kind = record["source_type"]
    ws = record["workspace_id"]

    distribution[kind] += 1

    samples.setdefault(
        kind,
        (path, record),
    )

    if ws not in registries:

        registries[ws] = lc.load_lifecycle_control(ws)

    registry = registries[ws]

    key = lc._source_key(
        kind,
        record["source_id"],
    )

    source = registry["sources"][key]

    version = lc.resolve_source_version_v1(
        source,
        document_id=record["document_id"],
        content_hash=record["content_hash"],
    )

    if version["matched"] is not True:

        raise RuntimeError(
            "Canonical version resolution failed: "
            + record["document_id"]
        )

    resolved += 1

    readiness = lc.evaluate_source_semantic_readiness(
        workspace_id=ws,
        source_type=kind,
        source_id=record["source_id"],
        document_id=record["document_id"],
        content_hash=record["content_hash"],
    )

    if (
        readiness["eligible"] is not True
        or readiness["version_role"] != "CURRENT"
    ):

        raise RuntimeError(
            "Existing readiness changed: "
            + record["document_id"]
        )

    ready_count += 1

    loaded = persistence.load_persisted_uucd_for_runtime_v1(
        project_root=project,
        workspace_id=ws,
        document_id=record["document_id"],
        content_ref=record["content_ref"],
        content_hash=record["content_hash"],
        source_type=kind,
        body_ref=record["body_ref"],
        persistence_fingerprint=record[
            "persistence"
        ]["input_record_sha256"],
    )

    if loaded != original:

        raise RuntimeError(
            "Runtime loader altered canonical evidence."
        )

    runtime_loaded += 1

check(
    "All 2312 canonical fingerprints verified",
    verified == 2312,
)

check(
    "All 2219 website documents preserved",
    distribution["website"] == 2219,
)

check(
    "All 93 uploaded documents preserved",
    distribution["uploaded_document"] == 93,
)

check(
    "All 2312 version identities resolved",
    resolved == 2312,
)

check(
    "All existing documents remain current and ready",
    ready_count == 2312,
)

check(
    "All 2312 records accepted by native runtime loader",
    runtime_loaded == 2312,
)

from backend.server.website_unified_content import certified_wuc_input as certified
from backend.server.website_unified_content import website_unified_content_engine_v1 as wuc
from backend.server.pipelines.connect_domain.website_knowledge_pipeline import website_knowledge_uucd_adapter_v1 as website
from backend.server.pipelines.upload_document import uploaded_document_uucd_convergence_v1 as upload
from backend.server.universal_article_body_store import body_store_writer_v1 as writer

for module in (certified,wuc,website,upload,writer):
    path=Path(module.__file__).resolve()
    implementation_before[path]=state(path)

print("\n--- C. NATIVE ENVELOPE SELECTION ---")
website_record=samples["website"][1]
ws=website_record["workspace_id"]
contract=certified.load_article_validation_pass_contract_v1(ws)
selected=None
for descriptor in contract["descriptors"]:
    if descriptor.get("article_validation_status")!="PASS":
        continue
    if descriptor.get("source_record_id")!=website_record["source_id"]:
        continue
    source=certified.load_transient_certified_wuc_source_v1(descriptor)
    envelope=engine.build_transient_uucd_from_wuc_v1(
        wuc.build_transient_website_unified_content_v1(certified_source=source))
    incoming=envelope["uucd_record"]
    if all(incoming[k]==website_record[k] for k in
           ("workspace_id","source_type","source_id","content_hash")):
        selected=(descriptor,envelope)
        break
# If the first stored website record is not in the current certification
# contract, search the actual contract for an existing matching record.
if selected is None:
    website_records={}
    for path in (data/"universal_unified_content_documents"/ws/"documents").glob("*.json"):
        rec=json.loads(path.read_text(encoding="utf-8-sig"))
        if rec["source_type"]=="website":
            website_records[(rec["source_id"],rec["content_hash"])]=rec
    for descriptor in contract["descriptors"]:
        if descriptor.get("article_validation_status")!="PASS":
            continue
        if not any(k[0]==descriptor.get("source_record_id") for k in website_records):
            continue
        source=certified.load_transient_certified_wuc_source_v1(descriptor)
        envelope=engine.build_transient_uucd_from_wuc_v1(
            wuc.build_transient_website_unified_content_v1(certified_source=source))
        incoming=envelope["uucd_record"]
        rec=website_records.get((incoming["source_id"],incoming["content_hash"]))
        if rec is not None and incoming["workspace_id"]==ws:
            website_record=rec
            selected=(descriptor,envelope)
            break
check("Native certified website envelope matches existing evidence",selected is not None)
descriptor,website_envelope=selected
engine.validate_universal_handoff_envelope_v1(website_envelope)

fixture_path=next((data/"uploaded_document_unified_content").glob(
    "*/01f332814bb44085b0a446a283e15f34.json"),None)
check("Previously verified native upload fixture available",fixture_path is not None)
uduc=json.loads(fixture_path.read_text(encoding="utf-8-sig"))
uduc["workspace_id"]="ws_cf36d_native_upload_cert"
upload_envelope=engine.build_transient_uucd_from_uduc_v1(uduc)
engine.validate_universal_handoff_envelope_v1(upload_envelope)

print("\n--- D. NATIVE PHYSICAL REUSE AND CORRUPTION REJECTION ---")
try:
    with tempfile.TemporaryDirectory(prefix="linkcraftor_cf36d_native_") as tmp:
        root=Path(tmp).resolve()
        isolated_data=root/"backend/server/data"
        isolated_data.mkdir(parents=True)
        (root/"backend/server/main.py").write_text("",encoding="utf-8")
        registry_dir=isolated_data/"source_lifecycle_controls"
        shutil.copytree(data/"source_lifecycle_controls",registry_dir)
        for field in ("content_ref","body_ref"):
            source=(project/website_record[field]).resolve()
            if not source.is_relative_to(data.resolve()):
                raise RuntimeError("Unsafe canonical source path")
            target=root/source.relative_to(project)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source,target)
        def snapshot():
            return {p:state(p) for p in isolated_data.rglob("*")
                    if p.is_file() and not p.name.endswith(".lock")}
        guard_enabled=False
        def guard(event,args):
            if not guard_enabled: return
            targets=[]
            if event=="open":
                target,mode,flags=args
                if ((isinstance(mode,str) and any(c in mode for c in "wax+"))
                    or (isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))):
                    targets=[target]
            elif event in ("os.remove","os.rmdir","os.mkdir","os.chmod","os.utime"):
                targets=[args[0]]
            elif event in ("os.rename","os.link","os.symlink"):
                targets=list(args[:2])
            for target in targets:
                if not isinstance(target,int) and not Path(target).resolve().is_relative_to(root):
                    raise PermissionError("Prohibited write outside isolated root: "+str(target))
        sys.addaudithook(guard)
        guard_enabled=True
        try:
            with patch.object(lc,"LIFECYCLE_CONTROL_DIR",registry_dir), patch.object(handler,"_project_root",return_value=root):
                def website_run():
                    return website.converge_certified_wuc_descriptor_v1(
                        workspace_id=ws,descriptor=descriptor,project_root=root,storage_enabled=True)
                before=snapshot()
                result=website_run()
                check("Native website convergence completed",result["status"]=="STORED_AND_PERSISTED")
                check("Native website exact identity retained",result["document_id"]==website_record["document_id"])
                check("Native website convergence rewrites no evidence",snapshot()==before)
                check("Native website convergence does not submit jobs",result["runtime_job_submitted"] is False and result["semantic_processing_performed"] is False)

                def upload_run():
                    return upload.converge_uploaded_document_uucd_v1(upload_envelope,project_root=root)
                result=upload_run()
                check("Native upload convergence completed",result["status"]=="UPLOADED_DOCUMENT_UUCD_CONVERGENCE_COMPLETE")
                check("Native upload governance completed",result["governance_result"]["status"]=="SOURCE_GOVERNANCE_COMPLETE")
                upload_record=result["persistence_result"]["persisted_uucd_record"]
                check("Native upload does not submit jobs",result["queue_job_created"] is False and result["runtime_executed"] is False)
                before=snapshot()
                repeated=upload_run()
                check("Native upload convergence reuses exact identity",repeated["document_id"]==upload_record["document_id"])
                check("Native upload retry rewrites no evidence",snapshot()==before)

                for kind,record,envelope in (
                    ("website",website_record,website_envelope),
                    ("uploaded_document",upload_record,upload_envelope)):
                    fixture=root/record["content_ref"]
                    original_bytes=fixture.read_bytes()
                    before=snapshot()
                    with lc.lifecycle_transaction_lock(record["workspace_id"]):
                        result=persistence.persist_version_aware_envelope_v1(
                            envelope,project_root=root,require_existing=True)
                    check(kind+" native version-aware reuse completed",result["status"]=="VERSION_AWARE_PERSISTENCE_COMPLETE")
                    check(kind+" native verified reuse disposition",result["disposition"]=="REUSED_VERIFIED")
                    check(kind+" exact canonical record retained",result["persisted_uucd_record"]==record)
                    check(kind+" native reuse causes no physical or registry rewrite",snapshot()==before)
                    altered=copy.deepcopy(record)
                    altered["title"]+=" - CF36D INTEGRITY PROBE"
                    try:
                        fixture.write_text(json.dumps(altered,ensure_ascii=False),encoding="utf-8")
                        altered_before=snapshot()
                        with patch.object(writer,"write_verified_body_from_envelope_v1",
                                          wraps=writer.write_verified_body_from_envelope_v1) as observed_writer:
                            try:
                                with lc.lifecycle_transaction_lock(record["workspace_id"]):
                                    persistence.persist_version_aware_envelope_v1(
                                        envelope,project_root=root,require_existing=True)
                            except persistence.UUCDPersistenceVerificationError as exc:
                                print("REJECTED |",kind,"|",str(exc))
                                check(kind+" corrupt persisted title rejected",
                                      "fingerprint mismatch" in str(exc).lower())
                            else:
                                raise RuntimeError("FAIL | Altered native evidence accepted")
                            check(kind+" integrity rejection precedes body writer",observed_writer.call_count==0)
                        check(kind+" rejected physical evidence unchanged",snapshot()==altered_before)
                    finally:
                        fixture.write_bytes(original_bytes)
                    before=snapshot()
                    with lc.lifecycle_transaction_lock(record["workspace_id"]):
                        restored=persistence.persist_version_aware_envelope_v1(
                            envelope,project_root=root,require_existing=True)
                    check(kind+" restored native reuse accepted",restored["disposition"]=="REUSED_VERIFIED")
                    check(kind+" restored reuse causes no rewrite",snapshot()==before)
                    check(kind+" exact canonical bytes restored",fixture.read_bytes()==original_bytes)
                    job={"job_id":"cf36d_native_"+kind,"job_type":adapter.JOB_TYPE,
                         "workspace_id":record["workspace_id"],
                         "payload":adapter.build_uucd_runtime_payload_v1(record)}
                    check(kind+" restored native adapter accepts",
                          adapter.execute_canonical_uucd_runtime_job_v1(copy.deepcopy(job),project_root=root)["status"]=="SEMANTIC_RUNTIME_READING_COMPLETE")
                    check(kind+" restored native handler certifies",
                          handler.evaluate_lifecycle_eligibility_v1(copy.deepcopy(job))["certificate"]["certificate_status"]=="CERTIFIED")
                    check(kind+" restored semantic reader accepts",
                          reader.read_semantic_ready_article_v1(copy.deepcopy(record),project_root=root)["status"]=="SEMANTIC_RUNTIME_READING_COMPLETE")
        finally:
            guard_enabled=False
finally:
    print("\n--- E. PRODUCTION EVIDENCE PRESERVATION ---")
    check("Production lifecycle authority restored",lc.LIFECYCLE_CONTROL_DIR.resolve()==(data/"source_lifecycle_controls").resolve())
    check("Production handler storage restored",handler._project_root().resolve()==project)
    check("All 4722 production artifacts unchanged",len(production_before)==4722 and inventory()==production_before)
    for path,original in implementation_before.items():
        check("Implementation unchanged: "+path.name,state(path)==original)

print("\n--- FINAL CERTIFICATION ACCOUNTING ---")
print("Successful final certification assertions:",passed)
print("Canonical fingerprints verified:",verified)
print("Canonical version identities resolved:",resolved)
print("Native runtime records loaded:",runtime_loaded)
print("Total CF3.6 successful assertions:",340+passed)
print("Total successful CF3 assertions:",1507+passed)
print("Cumulative successful Part C assertions:",3794+passed)
print("Implementation files modified: 0")
print("Production data modifications: 0")
print("Production jobs submitted: 0")
print("STATUS: CF3_6D_NATIVE_FINAL_CERTIFICATION_PASSED")
print("PRODUCTION ACTIVATION: NO-GO")

'@ | python -B -
if ($LASTEXITCODE -ne 0) { throw "CF3.6D native final certification requires review." }

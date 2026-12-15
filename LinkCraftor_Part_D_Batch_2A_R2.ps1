& {
    $ErrorActionPreference = "Stop"
    Set-Location "C:\Users\HP\Documents\LinkCraftor"
    $env:PYTHONIOENCODING = "utf-8"
    $Python = Join-Path (Get-Location).Path ".venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $Python)) { throw "Project Python not found." }

@'
import os, sys, json, hashlib, tempfile, shutil
import ctypes, msvcrt, traceback, copy, ast, re
from pathlib import Path
from datetime import datetime
from ctypes import wintypes

project = Path.cwd().resolve()
home = Path.home()
sys.dont_write_bytecode = True

results, errors, blocked = [], [], []
provenance = {}
provenance_passed = False
phase = "authority reconciliation"
source_path = None
original_source_hash = None
evidence = {}
authorities, before = {}, {}
root = None
active = False

def digest(b):
    return hashlib.sha256(b).hexdigest()

def sha(p):
    return digest(p.read_bytes())

def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def check(label, ok):
    results.append({"assertion": label, "passed": bool(ok), "phase": phase})
    print("PASS |" if ok else "FAIL |", label, flush=True)
    return bool(ok)

def require(label, ok):
    if not check(label, ok):
        raise RuntimeError(label)

def inventory():
    folders = (
        "workspace_governance", "source_lifecycle_controls",
        "universal_unified_content_documents",
        "universal_article_body_store", "target_pools",
        "reload_governance", "runtime", "orchestration"
    )
    paths = [
        p for name in folders
        for p in (project / "backend/server/data" / name).rglob("*")
        if p.is_file()
    ]
    lock = project / "backend/server/orchestration/.queue.lock"
    if lock.is_file():
        paths.append(lock)
    return {
        p.relative_to(project).as_posix(): {
            "sha256": sha(p), "size": p.stat().st_size,
            "mtime_ns": p.stat().st_mtime_ns
        } for p in paths
    }

kernel = ctypes.WinDLL("kernel32", use_last_error=True)
resolve = kernel.GetFinalPathNameByHandleW
resolve.argtypes = [
    wintypes.HANDLE, wintypes.LPWSTR,
    wintypes.DWORD, wintypes.DWORD
]
resolve.restype = wintypes.DWORD

def guard(event, args):
    if not active:
        return
    paths = []
    if event in ("subprocess.Popen", "os.system",
                 "socket.connect", "socket.bind", "socket.getaddrinfo"):
        blocked.append(event)
        raise PermissionError(event)

    if event == "open":
        name, mode, flags = args
        if (
            isinstance(mode, str) and any(c in mode for c in "wax+")
        ) or (
            isinstance(flags, int) and flags &
            (os.O_WRONLY | os.O_RDWR | os.O_CREAT |
             os.O_TRUNC | os.O_APPEND)
        ):
            paths.append(name)

    elif event in ("os.mkdir", "os.remove", "os.rmdir",
                   "os.chmod", "os.utime", "os.truncate"):
        paths.append(args[0])

    elif event in ("os.rename", "os.replace", "os.link", "os.symlink"):
        paths.extend(args[:2])

    for value in paths:
        if isinstance(value, int):
            buf = ctypes.create_unicode_buffer(32768)
            n = resolve(msvcrt.get_osfhandle(value), buf, len(buf), 0)
            if not n or n >= len(buf):
                blocked.append("unverified descriptor")
                raise PermissionError("Unverified descriptor")
            name = buf.value
            if name.startswith("\\\\?\\"):
                name = name[4:]
        else:
            name = os.fsdecode(value)

        if not Path(name).resolve().is_relative_to(root):
            blocked.append(name)
            raise PermissionError("Write outside isolation")

sys.addaudithook(guard)

try:
    print("\n=== BATCH 2A-R2 - C11 RECONCILIATION AND REGRESSION ===")

    cp = home / "PART_D_BATCH_2_STAGE_CORRECTION_20261213_205623.json"

    require("Exact reviewed candidate report", sha(cp) ==
        "44a770db6b60e6f5abff5c17c7245522d2189589193e3ccd4f5c663e12f0862a")

    c = load(cp)
    candidate = c["candidate_source"].encode("utf-8")
    source_path = project / c["path"]
    original_source_hash = c["original_sha256"]

    require("Candidate fingerprint exact", digest(candidate) ==
        "398ae0285d5ad2149e9c6c04c010689335fc75e11c00177a6d15dae156da4f94")

    require("Original installed implementation exact",
        sha(source_path) == c["original_sha256"])

    # Pin the reviewed R1 report and all previously identified evidence.
    r1_path = home / "PART_D_BATCH_2A_R1_AUTHORITY_RECONCILIATION_20261213_212539.json"
    require("Reviewed R1 report fingerprint", sha(r1_path) ==
        "21eea0281861f6d751a2ce3695cbf4d2aad00b715e21f0bb780732516960bd61")
    r1 = load(r1_path)
    require("R1 evidence passed without accepting a new baseline",
        r1["status"] == "PART_D_BATCH_2A_R1_EVIDENCE_READY"
        and r1["successful_checks"] == 12 and r1["failed_checks"] == 0
        and r1["authority_baseline_updated"] is False)
    r1_evidence = r1["evidence"]
    old_hash = "ee8b4f404e1eab6a2a995d1c9585eb853636786da67d472900dc4fa0874327fa"
    new_hash = "c6088ac6e89799e12b01e18fe9bcfe1fc1297772b03e284bf46b023c0586eb0b"
    qp = "backend/server/orchestration/queue.py"
    expected_discrepancy = [{"path": qp, "expected": old_hash, "actual": new_hash}]
    require("R1 isolated the exact queue discrepancy",
        r1_evidence["original_merge_discrepancies"] == expected_discrepancy
        and r1_evidence["alternative_merge_discrepancies"] == expected_discrepancy
        and r1_evidence["authority_conflicts"] == [])
    reports = {
        "batch1": home / "PART_D_BATCH_1_RECONCILED_20261213_203629.json",
        "cf7": home / "CF7_FINAL_PART_C_CERTIFICATION_20261212_192643_310501.json",
        "bg2": home / "PART_D_BG2_TARGETED_CORRECTION_20261213_164715_169155.json",
        "regression": home / "PART_D_BATCH_2A_CANDIDATE_REGRESSION_20261213_211630.json"
    }
    for name, path in reports.items():
        require(name + " | reviewed evidence fingerprint",
            path.is_file() and sha(path) == r1_evidence[name + "_report_sha256"])
    b1, cf7, bg2 = (load(reports[k]) for k in ("batch1", "cf7", "bg2"))
    cf5 = load(home / "CF5_FINAL_CLOSURE_CERTIFICATION_20261212_141632_573427.json")

    # Reconcile only queue.py using the actual C11 preimage and installed bytes.
    temp = home / "AppData/Local/Temp"
    backup = temp / "LC_C11_CONTAINMENT_BACKUP_0nn5zuvf/queue.py"
    c11_report = temp / "LC_C11_CONTAINMENT_CORRECTED_20261213_210033.txt"
    require("C11 backup available", backup.is_file())
    require("C11 text qualification available", c11_report.is_file())
    report_text = c11_report.read_text(encoding="utf-8-sig", errors="replace")
    if "\x00" in report_text:
        report_text = c11_report.read_text(encoding="utf-16")
    required_markers = (
        "Queue containment: INSTALLED",
        "Implicit global recovery: DISABLED",
        "Canonical dependency logic: PRESERVED",
        "Signed authority: PRESERVED",
        "Recovery gateway: PRESERVED",
        "C11 containment: PASS",
        "Production activation: NO-GO"
    )
    normalized = re.sub(r"[ \t]+", " ", report_text).casefold()
    require("C11 qualification markers exact",
        all(marker.casefold() in normalized for marker in required_markers))
    require("C11 qualification 33 PASS / 0 FAIL",
        re.search(r"(?im)^\s*PASS\s*:\s*33\s*$", report_text) is not None
        and re.search(r"(?im)^\s*FAIL\s*:\s*0\s*$", report_text) is not None)
    original = backup.read_bytes()
    installed = (project / qp).read_bytes()
    require("C11 backup matches prior Batch 1 queue fingerprint", digest(original) == old_hash)
    require("Installed queue matches reviewed R1 fingerprint", digest(installed) == new_hash)
    old_tree = ast.parse(original)
    new_tree = ast.parse(installed)
    def one(items, label):
        require(label, len(items) == 1)
        return items[0]
    dequeue = one([n for n in old_tree.body if isinstance(n, ast.FunctionDef)
                   and n.name == "dequeue_job"], "Unique canonical dequeue function")
    lock = one([n for n in ast.walk(dequeue) if isinstance(n, ast.With)
                and len(n.items) == 1
                and ast.unparse(n.items[0].context_expr) == "_dequeue_lock()"],
                "Unique canonical dequeue lock")
    def target(n):
        return (isinstance(n, ast.If) and ast.unparse(n.test) == "allowed_job_ids is None"
                and not n.orelse and len(n.body) == 1 and isinstance(n.body[0], ast.Expr)
                and isinstance(n.body[0].value, ast.Call)
                and isinstance(n.body[0].value.func, ast.Name)
                and n.body[0].value.func.id == "recover_interrupted_runtime_jobs"
                and not n.body[0].value.args and not n.body[0].value.keywords)
    removal = one([n for n in lock.body if target(n)], "Exact C11 recovery block identified")
    original_lines = original.splitlines(keepends=True)
    first, last = removal.lineno - 1, removal.end_lineno
    indent = re.match(rb"[ \t]*", original_lines[first]).group()
    newline = b"\r\n" if original_lines[first].endswith(b"\r\n") else b"\n"
    replacement = (indent + b"# LC_C11_IMPLICIT_GLOBAL_RECOVERY_DISABLED_V1" + newline
        + indent + b"# Global recovery requires separate authorization." + newline)
    expected_bytes = b"".join(original_lines[:first]) + replacement + b"".join(original_lines[last:])
    require("Installed bytes equal exact C11 source replacement", expected_bytes == installed)
    lock.body.remove(removal)
    require("Whole-module AST changes only by C11 recovery removal",
        ast.dump(old_tree, include_attributes=False) == ast.dump(new_tree, include_attributes=False))
    compile(installed, qp, "exec")
    require("Installed queue compiles", True)
    prior = {**b1["reconciled_runtime_authority_fingerprints"], **cf7["authority_fingerprints"]}
    require("Original Batch 1 authority exact", prior.get(qp) == old_hash
        and qp not in cf7["authority_fingerprints"])
    mismatches = [p for p,h in prior.items()
                  if not (project / p).is_file() or sha(project / p) != h]
    require("Queue remains sole authority discrepancy", mismatches == [qp])
    authorities = dict(prior)
    authorities[qp] = new_hash
    require("Only verified queue authority superseded",
        set(authorities) == set(prior) and
        [p for p in prior if prior[p] != authorities[p]] == [qp])
    require("Protected implementation baseline reconciled exactly",
        all((project / p).is_file() and sha(project / p) == h for p,h in authorities.items()))
    provenance = {"path": qp, "previous_sha256": old_hash, "accepted_sha256": new_hash,
        "backup": str(backup), "backup_sha256": digest(original),
        "c11_report": str(c11_report), "c11_report_sha256": sha(c11_report),
        "r1_report_sha256": sha(r1_path), "source_delta_exact": True, "ast_delta_exact": True}
    provenance_passed = True
    phase = "candidate functional regression"
    print("\n=== AUTHORITY RECONCILED: START ISOLATED REGRESSION ===")

    before = inventory()
    require("All 5066 protected artifacts exact",
        len(before) == 5066 and before == {
            **cf7["current_production_artifact_manifest"],
            **bg2["production_runtime_manifest"]
        })

    fixtures = {}

    for kind in ("website", "uploaded_document"):
        item = next(
            x for x in cf5["current_inventory_consistency"]
                ["current_record_manifest"]
            if x["source_type"] == kind
            and x["workspace_id"] == "ws_whattoexpect_com"
        )

        path = (
            project / "backend/server/data"
            / "universal_unified_content_documents"
            / item["workspace_id"] / "documents"
            / (item["document_id"] + ".json")
        )

        require(kind + " | exact record",
            sha(path) == item["record_sha256"])

        record = load(path)

        require(kind + " | exact body",
            sha(project / record["body_ref"])
            == item["body_sha256"] == record["content_hash"])

        fixtures[kind] = record

    root = Path(tempfile.mkdtemp(prefix="lcd2a_")).resolve()
    require("Isolation outside application",
        not root.is_relative_to(project))

    sys.path.insert(0, str(project))
    os.chdir(root)
    os.environ["ORCHESTRATION_QUEUE_LOCK_PATH"] = str(root / ".queue.lock")
    active = True

    from backend.server.runtime import universal_runtime_registration as reg

    reg.REGISTRY_ROOT = root / "registry"
    reg.REGISTRY_PATH = reg.REGISTRY_ROOT / "registry.json"
    reg.clear_runtime_registration_memory()

    from backend.server.runtime import uucd_runtime_handoff_registration_v1 as native
    from backend.server.runtime import uucd_runtime_handoff_v1 as handoff
    from backend.server.orchestration import job_store, queue

    job_store.DATA_DIR = root / "jobs"
    job_store.JOBS_FILE = job_store.DATA_DIR / "jobs.json"
    job_store.EVENTS_FILE = job_store.DATA_DIR / "job_events.json"

    require("Queue lock isolated",
        queue._LOCK_PATH.resolve().is_relative_to(root))

    require("Isolated Job Store empty", job_store.load_jobs() == {})

    registration = native.register_uucd_runtime_handoff_v1(
        persist=True, replace=False
    )

    require("Registered execution stage exact",
        registration["stage"] == "lifecycle_eligibility")

    # Load the exact candidate in memory only.
    exec(compile(candidate, str(source_path), "exec"), vars(handoff))

    check("Document handoff stage preserved",
        handoff.UUCD_RUNTIME_STAGE == "runtime_queue_handoff")

    for kind, record in fixtures.items():
        print("\n---", kind, "---")

        try:
            original = copy.deepcopy(record)
            previous_ids = set(job_store.load_jobs())

            result = handoff.handoff_persisted_uucd_to_runtime_v1(record)

            require(kind + " | candidate submission queued",
                result["handoff_status"] == "QUEUED")

            canonical = result["canonical_universal_job"]
            cert = result["handoff_certificate"]
            job_id = result["job_id"]
            persisted = job_store.get_job(job_id)

            check(kind + " | canonical execution stage",
                canonical["stage"] == registration["stage"])

            check(kind + " | certificate execution stage",
                cert["stage"] == canonical["stage"])

            check(kind + " | canonical pipeline",
                canonical["pipeline"] == registration["pipeline"])

            require(kind + " | native job persisted",
                persisted is not None)

            check(kind + " | canonical job identity preserved",
                job_id == canonical["job_id"]
                == persisted.job_id
                == result["orchestration_job"]["job_id"]
                == cert["job_id"])

            check(kind + " | workspace preserved",
                persisted.workspace_id == record["workspace_id"])

            check(kind + " | exact payload",
                persisted.payload ==
                handoff.build_uucd_runtime_payload_v1(record))

            check(kind + " | canonical metadata preserved",
                persisted.metadata.get("canonical_universal_job") == canonical)

            check(kind + " | queued without execution",
                persisted.status == "queued"
                and not persisted.assigned_worker_id)

            check(kind + " | exact new job count",
                set(job_store.load_jobs()) == previous_ids | {job_id})

            check(kind + " | valid handoff certificate",
                cert["certificate_status"] == "CERTIFIED"
                and cert["job_identity_preserved"] is True)

            check(kind + " | no downstream execution",
                all(cert[k] is False for k in (
                    "worker_executed", "handler_dispatched",
                    "semantic_processing_performed",
                    "old_universal_knowledge_jsonl_used"
                )))

            check(kind + " | input unchanged", record == original)

            evidence[kind] = {
                "job_id": job_id,
                "canonical_job": canonical,
                "certificate": cert,
                "persisted_metadata": persisted.metadata,
                "persisted_status": persisted.status
            }

        except Exception:
            errors.append(traceback.format_exc())
            check(kind + " | candidate execution", False)
            print(traceback.format_exc())

    check("Two distinct canonical jobs created",
        len(evidence) == 2
        and len(job_store.load_jobs()) == 2
        and len({x["job_id"] for x in evidence.values()}) == 2)

except Exception:
    errors.append(traceback.format_exc())
    check(phase + " execution", False)
    print(traceback.format_exc())

finally:
    active = False
    os.chdir(project)
    if root is not None:
        try:
            shutil.rmtree(root)
        except Exception as exc:
            errors.append(str(exc))

check("Isolated storage removed",
    root is None or not root.exists())

if authorities:
    check("All protected implementations unchanged",
        all(
        (project / p).is_file() and sha(project / p) == h
        for p, h in authorities.items()))

if before:
    check("All protected artifacts unchanged", inventory() == before)
if source_path is not None and original_source_hash is not None:
    check("Installed handoff unchanged after test",
        source_path.is_file() and sha(source_path) == original_source_hash)

check("No prohibited operations", not blocked)

passed = sum(x["passed"] for x in results)
failed = len(results) - passed
ok = provenance_passed and failed == 0 and not errors and not blocked and len(evidence) == 2

report = {
    "status": "PART_D_BATCH_2A_R2_PASSED" if ok else "PART_D_BATCH_2A_R2_REVIEW",
    "successful_assertions": passed,
    "failed_assertions": failed,
    "assertions": results,
    "authority_reconciliation_passed": provenance_passed,
    "queue_authority_provenance": provenance,
    "reconciled_runtime_authority_fingerprints": authorities if provenance_passed else {},
    "candidate_published": False,
    "authority_reports_modified": False,
    "errors": errors,
    "blocked_operations": blocked,
    "isolated_job_evidence": evidence,
    "candidate_sha256": "398ae0285d5ad2149e9c6c04c010689335fc75e11c00177a6d15dae156da4f94",
    "candidate_functionally_qualified": ok,
    "implementation_modifications": 0,
    "production_jobs_submitted": 0,
    "production_activation": "NO-GO"
}

output = home / (
    "PART_D_BATCH_2A_R2_RECONCILED_REGRESSION_" +
    datetime.now().strftime("%Y%m%d_%H%M%S") + ".json"
)

output.write_text(json.dumps(report, indent=2), encoding="utf-8")

print("\n=== BATCH 2A SUMMARY ===")
print("Successful assertions:", passed)
print("Failed assertions:", failed)
print("Errors:", len(errors))
print("Qualified isolated jobs:", len(evidence), "/ 2")
print("Implementation modifications: 0")
print("STATUS:", report["status"])
print("REPORT:", output)
print("PRODUCTION ACTIVATION: NO-GO")

sys.exit(0 if ok else 1)
'@ | & $Python -B -
    $ExitCode = $LASTEXITCODE
    $Report = Get-ChildItem "$HOME\PART_D_BATCH_2A_R2_RECONCILED_REGRESSION_*.json" |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($Report) { explorer.exe "/select,`"$($Report.FullName)`"" }
    if ($ExitCode -ne 0) { Write-Warning "Qualification stopped; inspect report. No publication authorized." }
}

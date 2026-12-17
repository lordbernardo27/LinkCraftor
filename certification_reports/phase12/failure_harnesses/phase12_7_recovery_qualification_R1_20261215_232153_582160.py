from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from datetime import datetime, timezone

import hashlib
import json
import os
import sys
import uuid

assert sys.flags.optimize == 0

root = Path.cwd().resolve()
sys.path.insert(0, str(root))

reports = root / "certification_reports/phase12"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

gate_path = reports / (
    "PHASE12_6_FINAL_INTEGRATION_GATE_"
    "20261215_224239_930549.json"
)

gate = load(gate_path)

assert gate["status"] == "PASS_PHASE12_6_SCOPED_LOCAL_STORAGE_GATE"
assert gate["phase12_6_integration_gate_passed"] is True
assert gate["cumulative_successful_checks"] == 956

protected = gate["protected_files"]

def verify_protected():
    for relative, expected in protected.items():
        path = (root / relative).resolve()
        assert path.is_relative_to(root), relative
        assert sha(path.read_bytes()) == expected, relative

verify_protected()

print("=" * 72)
print("12.7 - FAILURE AND DATA LOSS PREVENTION")
print("=" * 72)
print("[PASS] Phase 12.6 installed baseline: 956 checks")

from fastapi import FastAPI
from fastapi.testclient import TestClient

import types

candidate_path = Path('C:\\Users\\HP\\Documents\\LinkCraftor\\certification_reports\\phase12\\failure_candidates\\workspace_autosave.phase12_7_R1_20261215_232153_582160.candidate')
candidate_raw = candidate_path.read_bytes()

assert sha(candidate_raw) == '9b41ae84803fe7a9523cc14e428deec29382bf7f1d03aed7972222e53e189ed2'

module_name = "backend.server.routes._phase12_7_candidate"

routes = types.ModuleType(module_name)

routes.__file__ = str(
    root / "backend/server/routes/workspace_autosave.py"
)

routes.__package__ = "backend.server.routes"

sys.modules[module_name] = routes

exec(
    compile(candidate_raw, routes.__file__, "exec"),
    routes.__dict__
)

print("[PASS] Exact recovery candidate loaded")

_original_recovery = routes._lc_tx_recover_v1

def diagnostic_recovery(*args, **kwargs):
    try:
        return _original_recovery(*args, **kwargs)
    except Exception as error:
        cause = error.__cause__
        if cause is not None:
            print(
                "[RECOVERY DETAIL]",
                type(cause).__name__,
                str(cause),
                flush=True
            )
        raise

routes._lc_tx_recover_v1 = diagnostic_recovery


from backend.server.stores import workspace_session_store as store

results = []

def check(name, condition, evidence=None):
    status = "PASS" if condition else "FAIL"

    results.append({
        "name": name,
        "status": status,
        "evidence": evidence
    })

    print(f"[{status}] {name}", flush=True)

    if not condition:
        print("       Evidence:", evidence, flush=True)

def snapshot(path):
    return {
        p.relative_to(path).as_posix(): sha(p.read_bytes())
        for p in path.rglob("*")
        if p.is_file()
    }

def response_body(response):
    try:
        return response.json()
    except ValueError:
        return {"body": response.text[:500]}

def restored_text(response):
    if response.status_code != 200:
        return None

    body = response_body(response)
    block = body.get("documents", {})
    documents = block.get("documents", [])

    if not documents:
        return None

    return documents[0].get("text")

with TemporaryDirectory(prefix="lc_phase12_7_") as tmp:

    isolated = Path(tmp).resolve()
    data_root = isolated / "workspaces"

    ws = "ws_failure_" + uuid.uuid4().hex[:12]

    def payload(sid, value, revision):
        return {
            "workspace_id": ws,
            "session_id": sid,
            "domain": "https://example.com",
            "title": "Failure resilience assessment",
            "active_document_id": "doc_1",

            "documents": [{
                "document_id": "doc_1",
                "doc_id": "doc_1",
                "docId": "doc_1",
                "title": "Test article",
                "filename": "article.html",
                "ext": ".html",
                "html": "<p>" + value + "</p>",
                "text": value,
                "metadata": {"source": "failure_assessment"},
                "code": "DOC1"
            }],

            "imported_urls": [],
            "draft_topics": [],
            "decisions": [],

            "engine_state": {
                "reason": "after_article_edit",
                "last_engine_run": None,
                "accepted_links": [],
                "rejected_links": [],
                "manual_links": []
            },

            "expected_revision": revision
        }

    with patch.object(store, "DATA_DIR", data_root):

        app = FastAPI()
        app.include_router(routes.router)

        with TestClient(
            app, raise_server_exceptions=False
        ) as client:

            def save(sid, value, revision):
                return client.post(
                    "/api/workspace/autosave",
                    json=payload(sid, value, revision)
                )

            def restore(sid):
                return client.get(
                    "/api/workspace/saved-session",
                    params={
                        "workspace_id": ws,
                        "session_id": sid
                    }
                )

            def session_path(sid):
                path = store.session_root(ws, sid).resolve()

                assert path.is_relative_to(data_root.resolve())

                return path

            def seed(sid, value="Committed article"):
                response = save(sid, value, "new")

                assert response.status_code == 200, response.text

                revision = response.json()["revision"]

                assert restored_text(restore(sid)) == value

                return revision

            actual_replace = os.replace

            def traced_save(sid, value, revision, fault_at=None):

                folder = session_path(sid)
                operations = []
                triggered = False

                def instrumented_replace(src, dst, *args, **kwargs):

                    nonlocal triggered

                    destination = Path(dst).resolve()

                    if destination.is_relative_to(folder):

                        relative = destination.relative_to(
                            folder
                        ).as_posix()

                        operations.append(relative)

                        if len(operations) == fault_at:

                            triggered = True

                            raise OSError(
                                "Injected transaction failure: "
                                + relative
                            )

                    return actual_replace(
                        src, dst, *args, **kwargs
                    )

                with patch("os.replace", instrumented_replace):

                    response = save(sid, value, revision)

                return response, operations, triggered

            # ================================================
            # 1. DISCOVER THE ACTUAL WRITE SEQUENCE
            # ================================================

            print("\n1 - ACTUAL TRANSACTION WRITE SEQUENCE")

            control = "session_control"

            first, creation_sequence, _ = traced_save(
                control, "Initial article", "new"
            )

            assert first.status_code == 200, first.text

            baseline_revision = first.json()["revision"]

            second, update_sequence, _ = traced_save(
                control, "Committed update", baseline_revision
            )

            assert second.status_code == 200, second.text
            assert len(creation_sequence) >= 3
            assert len(update_sequence) >= 3

            for number, operation in enumerate(
                update_sequence, 1
            ):
                print(f"WRITE {number:02d}: {operation}")

            check(
                "F01 Actual native write sequence discovered",
                restored_text(restore(control)) == "Committed update",
                {
                    "creation_sequence": creation_sequence,
                    "update_sequence": update_sequence
                }
            )

            independent = "session_independent"

            seed(independent, "Independent article")

            independent_before = snapshot(
                session_path(independent)
            )

            # ================================================
            # 2. EARLY, MIDDLE AND FINAL SAVE FAILURES
            # ================================================

            print("\n2 - INTERRUPTED EXISTING SESSION SAVES")

            positions = [
                ("early", 1),
                ("middle", (len(update_sequence) + 1) // 2),
                ("final", len(update_sequence))
            ]

            number = 2

            for label, fault_at in positions:

                sid = "session_fault_" + label
                revision = seed(sid)
                folder = session_path(sid)

                before = snapshot(folder)

                failed_save, operations, triggered = traced_save(
                    sid, "Uncommitted update", revision, fault_at
                )

                after_failure = snapshot(folder)

                assert triggered, (
                    "Fault injection did not execute: " + label
                )

                assert operations == update_sequence[:fault_at], (
                    "Unexpected write sequence: " + repr(operations)
                )

                check(
                    f"F{number:02d} {label}: no false save acknowledgement",
                    failed_save.status_code >= 400,
                    {
                        "status": failed_save.status_code,
                        "interrupted_file": operations[-1]
                    }
                )

                number += 1

                restored = restore(sid)

                original_visible = (
                    restored.status_code == 200
                    and restored_text(restored) == "Committed article"
                    and response_body(restored).get("revision")
                        == revision
                )

                check(
                    f"F{number:02d} {label}: inconsistent state not exposed",
                    restored.status_code >= 400 or original_visible,
                    {
                        "status": restored.status_code,
                        "text": restored_text(restored)
                    }
                )

                number += 1

                check(
                    f"F{number:02d} {label}: previous committed session recoverable",
                    original_visible,
                    {
                        "status": restored.status_code,
                        "changed_files": sorted(
                            key for key in (
                                set(before) | set(after_failure)
                            )
                            if before.get(key) != after_failure.get(key)
                        ),
                        "response": response_body(restored)
                        if restored.status_code != 200 else None
                    }
                )

                number += 1

                retry = save(
                    sid, "Uncommitted update", revision
                )

                final = restore(sid)

                check(
                    f"F{number:02d} {label}: safe retry succeeds",
                    retry.status_code == 200
                    and restored_text(final) == "Uncommitted update"
                    and response_body(final).get("revision")
                        == response_body(retry).get("revision"),
                    {
                        "retry_status": retry.status_code,
                        "restore_status": final.status_code,
                        "retry_response": response_body(retry)
                        if retry.status_code != 200 else None
                    }
                )

                number += 1

            # ================================================
            # 3. INTERRUPTED FIRST SAVE
            # ================================================

            print("\n3 - INTERRUPTED FIRST SESSION SAVE")

            sid = "session_failed_creation"

            failed, operations, triggered = traced_save(
                sid,
                "First article",
                "new",
                (len(creation_sequence) + 1) // 2
            )

            assert triggered

            check(
                "F14 Failed first save not acknowledged",
                failed.status_code >= 400,
                {
                    "status": failed.status_code,
                    "interrupted_file": operations[-1]
                }
            )

            incomplete = restore(sid)

            check(
                "F15 Incomplete new session not exposed",
                incomplete.status_code >= 400,
                {"status": incomplete.status_code}
            )

            retry = save(sid, "First article", "new")
            recovered = restore(sid)

            check(
                "F16 Failed first save can be retried safely",
                retry.status_code == 200
                and restored_text(recovered) == "First article",
                {
                    "retry_status": retry.status_code,
                    "restore_status": recovered.status_code
                }
            )

            # ================================================
            # 4. LOST ACKNOWLEDGEMENT AND FAILURE ISOLATION
            # ================================================

            print("\n4 - LOST ACKNOWLEDGEMENT AND ISOLATION")

            sid = "session_lost_ack"

            revision = seed(sid)

            committed = save(
                sid, "Successfully committed edit", revision
            )

            assert committed.status_code == 200

            committed_revision = committed.json()["revision"]

            saved_before_retry = snapshot(session_path(sid))

            stale = save(
                sid, "Successfully committed edit", revision
            )

            check(
                "F17 Lost acknowledgement cannot cause stale overwrite",
                stale.status_code == 409
                and snapshot(session_path(sid)) == saved_before_retry,
                {"retry_status": stale.status_code}
            )

            recovered = restore(sid)

            check(
                "F18 Committed revision discoverable after lost acknowledgement",
                restored_text(recovered) == "Successfully committed edit"
                and response_body(recovered).get("revision")
                    == committed_revision
            )

            check(
                "F19 Unrelated session byte-identical",
                snapshot(session_path(independent))
                    == independent_before
            )

            check(
                "F20 Independent session remains readable",
                restored_text(restore(independent))
                    == "Independent article"
            )


            print("\n5 - EXTENDED RECOVERY QUALIFICATION")

            # Test EVERY actual update write position.

            failures = []

            for position in range(1, len(update_sequence) + 1):

                sid = "session_update_position_" + str(position)
                base = seed(sid)
                folder = session_path(sid)
                before = snapshot(folder)

                failed, trace, hit = traced_save(
                    sid, "Recovered update", base, position
                )

                restored = restore(sid)

                preserved = (
                    hit
                    and failed.status_code >= 400
                    and restored_text(restored) == "Committed article"
                    and response_body(restored).get("revision") == base
                    and snapshot(folder) == before
                )

                retry = save(sid, "Recovered update", base)

                if not (
                    preserved
                    and retry.status_code == 200
                    and restored_text(restore(sid)) == "Recovered update"
                ):
                    failures.append(position)

            check(
                "F21 All update write positions recover and retry",
                not failures,
                {"positions":len(update_sequence), "failed":failures}
            )

            # Test EVERY actual first-save write position.

            failures = []

            for position in range(1, len(creation_sequence) + 1):

                sid = "session_creation_position_" + str(position)

                failed, trace, hit = traced_save(
                    sid, "First recovered article", "new", position
                )

                absent = restore(sid)

                clean = (
                    hit
                    and failed.status_code >= 400
                    and absent.status_code == 404
                    and not session_path(sid).exists()
                )

                retry = save(
                    sid, "First recovered article", "new"
                )

                if not (
                    clean
                    and retry.status_code == 200
                    and restored_text(restore(sid)) == "First recovered article"
                ):
                    failures.append(position)

            check(
                "F22 All first-save positions recover and retry",
                not failures,
                {"positions":len(creation_sequence), "failed":failures}
            )

            # Corrupted recovery journal must not cause mutation.

            sid = "session_corrupt_journal"
            base = seed(sid)
            folder = session_path(sid)
            before = snapshot(folder)

            failed, trace, hit = traced_save(
                sid, "Uncommitted", base, 5
            )

            journal = routes._lc_tx_journal_v1(folder)
            assert hit and journal.is_file()

            good_journal = journal.read_bytes()

            journal.write_bytes(b'{"corrupted":true}')

            damaged = snapshot(folder)

            blocked_read = restore(sid)
            blocked_write = save(sid, "Unsafe replacement", base)

            check(
                "F23 Invalid journal fails closed without mutation",
                blocked_read.status_code == 503
                and blocked_write.status_code == 503
                and snapshot(folder) == damaged
                and journal.read_bytes() == b'{"corrupted":true}'
            )

            journal.write_bytes(good_journal)

            restored = restore(sid)

            check(
                "F24 Verified journal restores exact previous bytes",
                restored_text(restored) == "Committed article"
                and response_body(restored).get("revision") == base
                and snapshot(folder) == before
                and not journal.exists()
            )

            # Recovery itself may fail. Its journal must survive.

            sid = "session_rollback_failure"
            base = seed(sid)
            folder = session_path(sid)
            before = snapshot(folder)

            failed, trace, hit = traced_save(
                sid, "Uncommitted", base, len(update_sequence)
            )

            journal = routes._lc_tx_journal_v1(folder)
            assert hit and journal.is_file()

            recovery_hit = {"value":False}

            def blocked_replace(src, dst, *args, **kwargs):

                if Path(dst).resolve() == (
                    folder / "documents/documents.json"
                ).resolve():

                    recovery_hit["value"] = True

                    raise OSError("Injected rollback failure")

                return actual_replace(src, dst, *args, **kwargs)

            with patch("os.replace", blocked_replace):
                blocked = restore(sid)

            check(
                "F25 Failed rollback retains recovery journal",
                recovery_hit["value"]
                and blocked.status_code == 503
                and journal.is_file()
            )

            recovered = restore(sid)

            check(
                "F26 Interrupted rollback is safely repeatable",
                restored_text(recovered) == "Committed article"
                and response_body(recovered).get("revision") == base
                and snapshot(folder) == before
                and not journal.exists()
            )

            # A writing marker without verified recovery evidence
            # must continue to fail closed.

            sid = "session_missing_journal"
            base = seed(sid)

            folder = session_path(sid)

            failed, trace, hit = traced_save(
                sid, "Uncommitted", base, 5
            )

            journal = routes._lc_tx_journal_v1(folder)
            assert hit and journal.is_file()

            backup = journal.read_bytes()

            journal.unlink()
            before = snapshot(folder)

            blocked_read = restore(sid)
            blocked_write = save(sid, "Unsafe retry", base)

            check(
                "F27 Missing recovery evidence cannot authorize overwrite",
                blocked_read.status_code == 503
                and blocked_write.status_code == 503
                and snapshot(folder) == before
            )

            journal.write_bytes(backup)

            final_recovery = restore(sid)

            check(
                "F28 Recovery journals cleaned and independent session preserved",
                final_recovery.status_code == 200
                and not list(data_root.rglob(".lc_recovery_v1_*.json"))
                and snapshot(session_path(independent)) == independent_before
                and restored_text(restore(independent)) == "Independent article"
            )


assert not isolated.exists()

verify_protected()

assert len(results) == 28

assert {
    item["name"].split(" ", 1)[0]
    for item in results
} == {
    "F" + str(i).zfill(2)
    for i in range(1, 29)
}

# ============================================================
# 5. PRESERVE COMPLETE FAILURE EVIDENCE
# ============================================================

passed = sum(x["status"] == "PASS" for x in results)
failed = sum(x["status"] == "FAIL" for x in results)

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

report = reports / (
    "PHASE12_7_RECOVERY_QUALIFICATION_" + stamp + ".json"
)

record = {
    "phase": "12.7",
    "assessment_report": 'PHASE12_7_FAILURE_ASSESSMENT_20261215_224722_983971.json',
    "assessment_report_sha256": '27eba6f05af337723dca25aa1ed84a7498ef2baa4cf4d2670fd9da6f8e1cd9ce',
    "candidate_path": 'C:\\Users\\HP\\Documents\\LinkCraftor\\certification_reports\\phase12\\failure_candidates\\workspace_autosave.phase12_7_R1_20261215_232153_582160.candidate',
    "candidate_sha256": '9b41ae84803fe7a9523cc14e428deec29382bf7f1d03aed7972222e53e189ed2',
    "installed_route_sha256": 'bd368101805ef1bab7ce17544ad10ae18615e392ea31af8e0574451cecbca5c8',
    "candidate_installed": False,
    "expected_checks": 28,
    "status": (
        "PASS_TRANSACTION_RECOVERY_CANDIDATE"
        if failed == 0 else
        "FAILURE_RECOVERY_CORRECTION_REQUIRED"
    ),

    "previous_gate": gate_path.name,
    "previous_gate_sha256": sha(gate_path.read_bytes()),

    "previous_successful_checks": 956,

    "checks_executed": len(results),
    "checks_passed": passed,
    "checks_failed": failed,

    "checks": results,
    "creation_write_sequence": creation_sequence,
    "update_write_sequence": update_sequence,

    "protected_files": protected,

    "native_backend_tested": True,
    "temporary_storage_released": True,
    "application_files_modified": 0,
    "customer_data_modified": False,

    "phase12_7_integration_gate_passed": False,
    "production_activation": False
}

with report.open("x", encoding="utf-8") as handle:
    json.dump(record, handle, indent=2, ensure_ascii=True)

assert load(report) == record

print("\n" + "=" * 72)
print("12.7 FAILURE RESILIENCE ASSESSMENT RESULTS")
print("=" * 72)

print("Checks executed:", len(results))
print("PASS:", passed)
print("FAIL:", failed)

for item in results:
    if item["status"] == "FAIL":
        print("[FAIL]", item["name"])

print("Application files modified: 0")
print("Temporary storage released: YES")
print("Previous successful checks: 956")
print("STATUS:", record["status"])
print("REPORT:", report)
print("Production activation: NO-GO")
print("=" * 72)

if failed or passed != 28:
    raise SystemExit(1)

print("Cumulative successful checks:", 956 + passed)
print("Recovery candidate installation: READY")

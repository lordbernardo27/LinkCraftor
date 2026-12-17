from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient

import copy
import datetime
import hashlib
import importlib
import json
import os
import subprocess
import sys
import uuid

assert sys.flags.optimize == 0

root = Path.cwd().resolve()
reports = root / "certification_reports/phase12"

front = root / "frontend/public/assets/js/app.js"
back = root / "backend/server/routes/workspace_autosave.py"

checks = []

print("=" * 72, flush=True)
print("12.5 - PROTECTED COORDINATED INSTALLATION")
print("=" * 72)
print("Production activation: NO-GO")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def check(name, condition):

    if not condition:
        print("[FAIL]", name, flush=True)
        raise AssertionError(name)

    checks.append(name)
    print("[PASS]", name, flush=True)

def atomic_write(path, data):

    temp = path.with_name(
        path.name + "." + uuid.uuid4().hex + ".tmp"
    )

    try:

        with temp.open("xb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())

        assert temp.read_bytes() == data

        os.replace(temp, path)

        assert path.read_bytes() == data

    finally:

        if temp.exists():
            temp.unlink()

def write_json(path, data):

    atomic_write(
        path,
        json.dumps(
            data, indent=2, ensure_ascii=True
        ).encode("utf-8")
    )

def linked_report(name, expected_hash):

    path = (reports / name).resolve()

    assert path.parent == reports.resolve()
    assert path.is_file()
    assert sha(path.read_bytes()) == expected_hash

    return path, load(path)

print()
print("1 - QUALIFICATION EVIDENCE RECONCILIATION")

gate_path = reports / (
    "PHASE12_5_SELECTION_CORRECTED_BROWSER_GATE_"
    "20261215_162001_024420.json"
)

gate = load(gate_path)

prior_path, prior = linked_report(
    gate["candidate_report"],
    gate["candidate_report_sha256"]
)

correction_path, correction = linked_report(
    gate["selection_correction_report"],
    gate["selection_correction_report_sha256"]
)

check(
    "Original component qualification: 74/74",
    prior["status"] ==
        "PASS_DOCUMENT_INTEGRITY_CANDIDATES"
    and prior["qualification_checks_passed"] == 74
    and prior["qualification_checks_failed"] == 0
    and prior["original_failures_resolved"] == 8
)

check(
    "Component and correction report hashes verified",
    True
)

browser_checks = gate["browser_result"]["checks"]

check(
    "Actual Editor qualification: 20/20",
    gate["status"] ==
        "PASS_NATIVE_BROWSER_INTEGRITY_GATE"
    and gate["browser_checks_passed"] == 20
    and gate["browser_checks_failed"] == 0
    and gate["browser_checks_not_run"] == 0
    and len(browser_checks) == 20
    and all(
        x["status"] == "PASS"
        for x in browser_checks
    )
    and {
        x["name"].split(" ", 1)[0]
        for x in browser_checks
    } == {
        "B" + str(i).zfill(2)
        for i in range(1, 21)
    }
)

check(
    "Native disk qualification: 8/8",
    gate["native_disk_checks_passed"] == 8
    and len(gate["native_disk_checks"]) == 8
    and all(
        x["status"] == "PASS"
        for x in gate["native_disk_checks"]
    )
)

check(
    "Independent selection persistence qualified",
    gate["selection_independent_revision_qualified"]
        is True
)

check(
    "Delayed foreign preview isolation qualified",
    gate["delayed_preview_isolation_qualified"]
        is True
)

check(
    "Capture alias correction qualified",
    gate["capture_alias_validation_extended"] is True
    and correction["capture_alias_validation_extended"]
        is True
)

check(
    "Historical malformed restoration protection",
    any(
        x["name"].startswith("B18 ")
        and x["status"] == "PASS"
        for x in browser_checks
    )
)

check(
    "Actual browser and native persistence evidence",
    gate["actual_editor_browser"] is True
    and gate["native_candidate_autosave_routes"] is True
    and gate["native_candidate_restoration_routes"] is True
    and gate["native_temporary_storage"] is True
)

check(
    "Candidates remain uninstalled",
    gate["frontend_candidate_installed"] is False
    and gate["backend_candidate_installed"] is False
    and gate["application_files_modified"] == 0
)

check(
    "Production activation prohibited",
    all(
        x["production_activation"] is False
        for x in [prior, correction, gate]
    )
)

print()
print("2 - APPLICATION AND CANDIDATE INTEGRITY")

old_front = front.read_bytes()
old_back = back.read_bytes()

candidate_dir = (
    reports / "integrity_candidates"
).resolve()

def candidate(path, expected_hash):

    path = Path(path).resolve()

    assert path.is_relative_to(candidate_dir)
    assert path.is_file()

    data = path.read_bytes()

    assert sha(data) == expected_hash, path

    return path, data

front_candidate_path, new_front = candidate(
    gate["frontend_candidate_path"],
    gate["frontend_candidate_sha256"]
)

back_candidate_path, new_back = candidate(
    gate["backend_candidate_path"],
    gate["backend_candidate_sha256"]
)

original_front_path, original_front = candidate(
    prior["frontend_candidate_path"],
    prior["frontend_candidate_sha256"]
)

check("All candidate paths and hashes verified", True)

check(
    "Installed frontend baseline verified",
    sha(old_front) ==
        gate["installed_frontend_sha256"] ==
        prior["installed_frontend_sha256"]
)

check(
    "Installed backend baseline verified",
    sha(old_back) ==
        gate["installed_backend_sha256"] ==
        prior["installed_backend_sha256"]
)

check(
    "Corrected frontend candidate lineage verified",
    sha(new_front) ==
        correction["frontend_candidate_sha256"]
)

check(
    "Backend candidate lineage verified",
    sha(new_back) ==
        correction["backend_candidate_sha256"] ==
        prior["backend_candidate_sha256"]
)

check(
    "Original frontend candidate preserved",
    sha(original_front) ==
        correction["original_frontend_candidate_sha256"]
)

protected = dict(gate["protected_files"])

check(
    "Protected baseline reconciled",
    protected == prior["protected_files"]
)

targets = {front.resolve(), back.resolve()}

def verify_protected(include_targets=True):

    for relative, expected in protected.items():

        path = (root / relative).resolve()

        assert path.is_relative_to(root), relative

        if not include_targets and path in targets:
            continue

        assert path.is_file(), relative
        assert sha(path.read_bytes()) == expected, relative

verify_protected()

check("All protected application files verified", True)

def block(raw, name):

    source = raw.decode("utf-8-sig").replace("\r\n", "\n")

    begin = "// LC_PHASE12_" + name + "_V2_BEGIN"
    end = "// LC_PHASE12_" + name + "_V2_END"

    assert source.count(begin) == 1, begin
    assert source.count(end) == 1, end

    a = source.index(begin)
    b = source.index(end, a) + len(end)

    return source[a:b]

check(
    "Qualified scheduler integrity guard preserved",
    block(new_front, "CHANGE_DRIVEN_CORE") ==
    block(original_front, "CHANGE_DRIVEN_CORE")
)

check(
    "Phase 12.4 revision transport preserved",
    block(new_front, "TRANSPORT_BINDING") ==
    block(old_front, "TRANSPORT_BINDING")
)

check(
    "Legacy timer retirement preserved",
    block(new_front, "LEGACY_TIMER_RETIREMENT") ==
    block(old_front, "LEGACY_TIMER_RETIREMENT")
)

check(
    "Qualified selection correction present",
    b"LC_PHASE12_SELECTION_COMMIT_V1_BEGIN" in new_front
    and
    b"LC_PHASE12_SELECTION_COMMIT_V1_END" in new_front
)

check(
    "Qualified backend validation present",
    b"LC_PHASE12_DOCUMENT_INTEGRITY_V1_BEGIN" in new_back
)

with TemporaryDirectory() as tmp:

    js = Path(tmp) / "qualified_candidate.mjs"
    js.write_bytes(new_front)

    subprocess.run(
        ["node", "--check", str(js)],
        check=True,
        timeout=60
    )

check("Complete frontend candidate syntax", True)

compile(new_back, str(back), "exec")

check("Complete backend candidate syntax", True)

print()
print("3 - VERIFIED BACKUPS AND RECOVERY JOURNAL")

stamp = datetime.datetime.now(
    datetime.timezone.utc
).strftime("%Y%m%d_%H%M%S_%f")

backup_dir = (
    reports / "integrity_backups" /
    ("phase12_5_coordinated_" + stamp)
)

backup_dir.mkdir(parents=True, exist_ok=False)

front_backup = backup_dir / "app.js.before.bak"
back_backup = backup_dir / "workspace_autosave.py.before.bak"

atomic_write(front_backup, old_front)
atomic_write(back_backup, old_back)

check(
    "Frontend rollback backup verified",
    front_backup.read_bytes() == old_front
)

check(
    "Backend rollback backup verified",
    back_backup.read_bytes() == old_back
)

journal_path = backup_dir / "installation_journal.json"

journal = {
    "phase": "12.5",
    "state": "PREPARED",
    "frontend": str(front),
    "backend": str(back),
    "frontend_backup": str(front_backup),
    "backend_backup": str(back_backup),
    "frontend_original_sha256": sha(old_front),
    "backend_original_sha256": sha(old_back),
    "frontend_candidate_sha256": sha(new_front),
    "backend_candidate_sha256": sha(new_back),
    "qualification_report": gate_path.name,
    "production_activation": False
}

def journal_state(state):

    journal["state"] = state
    write_json(journal_path, journal)

journal_state("PREPARED")

check(
    "Recovery journal verified",
    load(journal_path) == journal
)

report_path = reports / (
    "PHASE12_5_COORDINATED_INSTALLATION_" +
    stamp + ".json"
)

print()
print("4 - COORDINATED INSTALLATION")

verify_protected()

assert front.read_bytes() == old_front
assert back.read_bytes() == old_back

started = False

try:

    journal_state("INSTALLING")

    started = True

    atomic_write(back, new_back)
    atomic_write(front, new_front)

    check(
        "Qualified frontend installed exactly",
        front.read_bytes() == new_front
    )

    check(
        "Qualified backend installed exactly",
        back.read_bytes() == new_back
    )

    verify_protected(include_targets=False)

    check("Non-target application files unchanged", True)

    journal_state("INSTALLED_TESTING")

    print()
    print("5 - INSTALLED NATIVE REGRESSION")

    store = importlib.import_module(
        "backend.server.stores.workspace_session_store"
    )

    routes = importlib.import_module(
        "backend.server.routes.workspace_autosave"
    )

    check(
        "Canonical installed backend loaded",
        Path(routes.__file__).resolve() == back.resolve()
    )

    app = FastAPI()
    app.include_router(routes.router)

    SAVE = "/api/workspace/autosave"
    RESTORE = "/api/workspace/saved-session"

    for path, method in [
        (SAVE, "POST"),
        (RESTORE, "GET")
    ]:

        check(
            "Single canonical route: " + method + " " + path,
            len([
                r for r in app.routes
                if r.path == path
                and method in getattr(r, "methods", set())
            ]) == 1
        )

    check(
        "Revision request contract preserved",
        "expected_revision" in routes.AutosavePayload.model_fields
    )

    suffix = uuid.uuid4().hex[:12]

    A = {
        "workspace_id": "ws_install_a_" + suffix,
        "session_id": "session_1"
    }

    B = {
        "workspace_id": A["workspace_id"],
        "session_id": "session_2"
    }

    C = {
        "workspace_id": "ws_install_c_" + suffix,
        "session_id": "session_1"
    }

    def document(identity, text):

        return {
            "document_id": identity,
            "doc_id": identity,
            "docId": identity,
            "title": identity,
            "filename": identity + ".html",
            "ext": ".html",
            "html": "<p>" + text + "</p>",
            "text": text,
            "metadata": {},
            "code": ""
        }

    def payload(ctx, label, revision="new"):

        return {
            **ctx,
            "expected_revision": revision,
            "domain": "https://example.com",
            "title": "Integrity installation test",
            "active_document_id": "doc_1",

            "documents": [
                document("doc_1", label + " Article 1"),
                document("doc_2", label + " Article 2")
            ],

            "imported_urls": [],
            "draft_topics": [],
            "decisions": [],

            "engine_state": {
                "reason": "after_article_edit",
                "last_engine_run": None,
                "accepted_links": [],
                "rejected_links": [],
                "manual_links": []
            }
        }

    with TemporaryDirectory(
        prefix="lc_phase12_5_install_"
    ) as tmp:

        isolated = Path(tmp).resolve()

        with patch.object(store, "DATA_DIR", isolated):

            def session(ctx):

                path = store.session_root(
                    ctx["workspace_id"],
                    ctx["session_id"]
                ).resolve()

                assert isolated in path.parents

                return path

            def snapshot(path):

                return {
                    p.relative_to(path).as_posix():
                        sha(p.read_bytes())

                    for p in path.rglob("*")
                    if p.is_file()
                }

            check(
                "Three native session roots isolated",
                len({
                    session(A),
                    session(B),
                    session(C)
                }) == 3
            )

            with TestClient(app) as client:

                def save(body):
                    return client.post(SAVE, json=body)

                def restore(ctx):

                    response = client.get(
                        RESTORE, params=ctx
                    )

                    assert response.status_code == 200, (
                        response.text
                    )

                    return response.json()

                seeded = {}

                for ctx, label in [
                    (A, "A"),
                    (B, "B"),
                    (C, "C")
                ]:

                    response = save(payload(ctx, label))

                    check(
                        label + " valid collection persisted",
                        response.status_code == 200
                        and response.json()["ok"] is True
                        and response.json()["previous_revision"]
                            == "new"
                    )

                    seeded[label] = restore(ctx)

                R1 = seeded["A"]["revision"]

                check(
                    "Independent session revisions established",
                    len({
                        seeded[key]["revision"]
                        for key in ["A", "B", "C"]
                    }) == 3
                )

                before_b = snapshot(session(B))
                before_c = snapshot(session(C))

                def missing_identity(body):

                    for key in [
                        "document_id", "doc_id", "docId"
                    ]:
                        body["documents"][0].pop(key, None)

                def invalid_empty(body):

                    body["documents"] = []
                    body["active_document_id"] = "doc_1"

                cases = [
                    (
                        "Duplicate document identity",

                        lambda p: p["documents"].__setitem__(
                            1, copy.deepcopy(p["documents"][0])
                        )
                    ),
                    (
                        "Conflicting document aliases",

                        lambda p: p["documents"][0].__setitem__(
                            "docId", "foreign_document"
                        )
                    ),
                    (
                        "Missing document identity",
                        missing_identity
                    ),
                    (
                        "Unknown active document",

                        lambda p: p.__setitem__(
                            "active_document_id", "doc_missing"
                        )
                    ),
                    (
                        "Blank active selection",

                        lambda p: p.__setitem__(
                            "active_document_id", ""
                        )
                    ),
                    (
                        "Invalid empty collection",
                        invalid_empty
                    ),
                    (
                        "Missing document collection",
                        lambda p: p.pop("documents")
                    ),
                    (
                        "Null document alias",

                        lambda p: p["documents"][0].__setitem__(
                            "docId", None
                        )
                    ),
                    (
                        "Missing active identity",
                        lambda p: p.pop("active_document_id")
                    ),
                    (
                        "Null document collection",
                        lambda p: p.__setitem__("documents", None)
                    ),
                    (
                        "Null active identity",
                        lambda p: p.__setitem__("active_document_id", None)
                    ),
                    (
                        "Non-array document collection",
                        lambda p: p.__setitem__("documents", {})
                    )
                ]

                for name, mutate in cases:

                    invalid = payload(A, "Invalid", R1)

                    mutate(invalid)

                    before = snapshot(isolated)

                    response = save(invalid)

                    check(
                        name + " rejected without mutation",

                        response.status_code == 422
                        and snapshot(isolated) == before
                        and restore(A)["revision"] == R1
                    )

                missing = {
                    "workspace_id": "ws_missing_" + suffix,
                    "session_id": "session_missing"
                }

                incomplete = payload(
                    missing, "Incomplete"
                )

                incomplete.pop("documents")

                before = snapshot(isolated)

                response = save(incomplete)

                check(
                    "Malformed creation rejected before allocation",

                    response.status_code == 422
                    and not session(missing).exists()
                    and snapshot(isolated) == before
                )

                updated = payload(A, "A Updated", R1)

                updated["active_document_id"] = "doc_2"

                response = save(updated)

                check(
                    "Valid active-document update accepted",
                    response.status_code == 200
                    and response.json()["previous_revision"] == R1
                )

                R2 = response.json()["revision"]

                current = restore(A)

                check(
                    "Selected document and revision restored",

                    R2 != R1
                    and current["revision"] == R2
                    and all(
                        current[key]["active_document_id"] == "doc_2"

                        for key in [
                            "manifest",
                            "documents",
                            "engine_state"
                        ]
                    )
                )

                check(
                    "Both articles retain correct identities and content",

                    [
                        (d["document_id"], d["text"])

                        for d in current["documents"]["documents"]
                    ] == [
                        ("doc_1", "A Updated Article 1"),
                        ("doc_2", "A Updated Article 2")
                    ]
                )

                before = snapshot(session(A))

                stale = save(payload(A, "Stale", R1))

                check(
                    "Phase 12.4 stale-write protection preserved",

                    stale.status_code == 409
                    and snapshot(session(A)) == before
                )

                foreign = save(
                    payload(
                        A, "Foreign",
                        seeded["B"]["revision"]
                    )
                )

                check(
                    "Foreign session revision rejected",

                    foreign.status_code == 409
                    and snapshot(session(A)) == before
                )

                unversioned = payload(A, "Unversioned")

                unversioned.pop("expected_revision")

                response = save(unversioned)

                check(
                    "Missing revision remains rejected",

                    response.status_code == 428
                    and snapshot(session(A)) == before
                )

                deletion = payload(
                    A, "Intentional deletion", R2
                )

                deletion["documents"] = []
                deletion["active_document_id"] = ""

                deletion["engine_state"]["reason"] = (
                    "after_document_removal"
                )

                response = save(deletion)

                check(
                    "Intentional empty collection supported",

                    response.status_code == 200
                    and response.json()["previous_revision"] == R2
                )

                empty = restore(A)

                check(
                    "Empty session restores without stale selection",

                    empty["documents"]["documents"] == []
                    and all(
                        empty[key]["active_document_id"] == ""

                        for key in [
                            "manifest",
                            "documents",
                            "engine_state"
                        ]
                    )
                    and empty["revision"] ==
                        response.json()["revision"]
                )

                check(
                    "Same-workspace independent session unchanged",

                    snapshot(session(B)) == before_b
                    and restore(B)["revision"] ==
                        seeded["B"]["revision"]
                )

                check(
                    "Independent workspace unchanged",

                    snapshot(session(C)) == before_c
                    and restore(C)["revision"] ==
                        seeded["C"]["revision"]
                )

    check(
        "Temporary native storage released",
        not isolated.exists()
    )

    print()
    print("6 - FINAL APPLICATION INTEGRITY")

    check(
        "Installed frontend matches browser-qualified source",
        sha(front.read_bytes()) ==
            gate["frontend_candidate_sha256"]
    )

    check(
        "Installed backend matches native-qualified source",
        sha(back.read_bytes()) ==
            gate["backend_candidate_sha256"]
    )

    verify_protected(include_targets=False)

    check("All other protected files unchanged", True)

    check(
        "Rollback backups remain intact",
        front_backup.read_bytes() == old_front
        and back_backup.read_bytes() == old_back
    )

    check(
        "All candidate sources remain intact",
        front_candidate_path.read_bytes() == new_front
        and back_candidate_path.read_bytes() == new_back
        and original_front_path.read_bytes() == original_front
    )

    updated_protected = {
        name: expected
        for name, expected in protected.items()
        if (root / name).resolve() not in targets
    }

    updated_protected[
        front.relative_to(root).as_posix()
    ] = sha(new_front)

    updated_protected[
        back.relative_to(root).as_posix()
    ] = sha(new_back)

    record = {
        "phase": "12.5",

        "status":
            "PASS_DOCUMENT_INTEGRITY_COORDINATED_INSTALLATION",

        "browser_qualification_report": gate_path.name,

        "browser_qualification_report_sha256":
            sha(gate_path.read_bytes()),

        "component_qualification_report": prior_path.name,

        "component_qualification_report_sha256":
            sha(prior_path.read_bytes()),

        "selection_correction_report": correction_path.name,

        "selection_correction_report_sha256":
            sha(correction_path.read_bytes()),

        "previous_successful_checks": 702,
        "installation_checks_passed": len(checks),

        "cumulative_successful_checks":
            702 + len(checks),

        "frontend_sha256": sha(new_front),
        "backend_sha256": sha(new_back),

        "frontend_backup": str(front_backup),
        "backend_backup": str(back_backup),

        "frontend_backup_sha256": sha(old_front),
        "backend_backup_sha256": sha(old_back),

        "installation_journal": str(journal_path),

        "frontend_candidate_installed": True,
        "backend_candidate_installed": True,

        "installed_native_integrity_regression_passed": True,

        "actual_browser_candidate_evidence_preserved": True,
        "selection_persistence_qualified": True,
        "capture_alias_protection_qualified": True,
        "delayed_dropdown_preview_isolation_qualified": True,

        "revision_transport_preserved": True,
        "legacy_timer_retirement_preserved": True,

        "qualification_scope": {
            "temporary_native_storage": True,
            "actual_browser_rerun_during_installation": False,
            "all_document_navigation_paths_qualified": False,
            "native_preview_backend_qualified": False,
            "complete_native_upload_workflow_qualified": False,
            "customer_authorization_qualified": False,
            "historical_customer_data_repair_performed": False,
            "production_deployment_certified": False
        },

        "protected_files": updated_protected,
        "checks": checks,

        "phase12_5_integration_gate_passed": False,

        "application_files_modified": 2,
        "production_activation": False
    }

    write_json(report_path, record)

    assert load(report_path) == record

    journal_state("COMMITTED_LOCAL")

except BaseException:

    print()
    print("[ROLLBACK] Installation verification failed.", flush=True)

    rollback_errors = []

    if started:

        for path, backup, expected in [
            (front, front_backup, sha(old_front)),
            (back, back_backup, sha(old_back))
        ]:

            try:

                data = backup.read_bytes()

                assert sha(data) == expected

                atomic_write(path, data)

                assert sha(path.read_bytes()) == expected

                print(
                    "[ROLLBACK PASS]",
                    path.name,
                    flush=True
                )

            except BaseException as error:

                rollback_errors.append({
                    "path": str(path),
                    "error": str(error)
                })

    if report_path.exists():
        report_path.unlink()

    if rollback_errors:

        journal["rollback_errors"] = rollback_errors

        journal_state("MANUAL_RECOVERY_REQUIRED")

        print("[CRITICAL] Keep Uvicorn stopped.")
        print("VERIFIED BACKUPS:", backup_dir)

        raise RuntimeError("Coordinated rollback incomplete")

    journal_state("ROLLED_BACK")

    verify_protected()

    print("[PASS] Original application restored.", flush=True)

    raise

print()
print("=" * 72)
print("12.5 COORDINATED LOCAL INSTALLATION: PASS")
print("=" * 72)

print("Previous successful checks: 702")
print("Installation checks:", len(checks))
print("Cumulative successful checks:", 702 + len(checks))

print()
print("Frontend correction installed: TRUE")
print("Backend correction installed: TRUE")
print("Installed native integrity regression: PASS")
print("Active-document selection correction: INSTALLED")
print("Capture alias protection: INSTALLED")
print("Phase 12.4 revision transport: PRESERVED")
print("Other protected files: UNCHANGED")

print()
print("Application files modified: 2")
print("Combined Integration Gate: READY")
print("Production activation: NO-GO")

print("BACKUPS:", backup_dir)
print("JOURNAL:", journal_path)
print("REPORT:", report_path)

print("=" * 72)

import sys
import hashlib
import importlib.abc
import importlib.util
import importlib.machinery
from pathlib import Path

root = Path.cwd().resolve()
sys.path.insert(0, str(root))

candidate_records = {'backend/server/stores/workspace_session_store.py': {'path': 'C:\\Users\\HP\\Documents\\LinkCraftor\\certification_reports\\phase12\\storage_candidates\\workspace_session_store.phase12_6_20261215_221429_445740.candidate', 'sha256': '6e565dc5774916b5d28cdbca91bead0d0a3490fe47cf8e25e0b1abb7793c07e7', 'original_sha256': '0b7de2db01d36f21d64c2ddf9ba3d712ee7c1881ee5109cbe25a43dfec85d77c'}, 'backend/server/routes/workspace_autosave.py': {'path': 'C:\\Users\\HP\\Documents\\LinkCraftor\\certification_reports\\phase12\\storage_candidates\\workspace_autosave.phase12_6_20261215_221429_445740.candidate', 'sha256': 'bd368101805ef1bab7ce17544ad10ae18615e392ea31af8e0574451cecbca5c8', 'original_sha256': 'aab7d0f59d8ef8e8cb72e3b0fdddb3feb5c2489d708738188e26126132198830'}}

candidate_sources = {}
module_sources = {}

for relative, evidence in candidate_records.items():
    installed = (root / relative).resolve()
    candidate = Path(evidence["path"])

    raw = candidate.read_bytes()

    assert hashlib.sha256(raw).hexdigest() == evidence["sha256"]

    assert hashlib.sha256(
        installed.read_bytes()
    ).hexdigest() == evidence["original_sha256"]

    candidate_sources[installed] = raw

    name = relative.removesuffix(".py").replace("/", ".")

    assert name not in sys.modules, name

    module_sources[name] = (installed, raw)

loaded_candidates = set()

class CandidateLoader(importlib.machinery.SourceFileLoader):
    def get_code(self, fullname):
        installed, raw = module_sources[fullname]
        loaded_candidates.add(fullname)
        return compile(raw, str(installed), "exec")

class CandidateFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname not in module_sources:
            return None

        installed, raw = module_sources[fullname]

        return importlib.util.spec_from_file_location(
            fullname,
            str(installed),
            loader=CandidateLoader(fullname, str(installed))
        )

sys.meta_path.insert(0, CandidateFinder())


from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from datetime import datetime, timezone
from copy import deepcopy

import ast
import hashlib
import json
import uuid

root = Path.cwd().resolve()
reports = root / "certification_reports/phase12"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

gate_path = reports / (
    "PHASE12_5_FINAL_INTEGRATION_GATE_"
    "20261215_214914_793222.json"
)

gate = load(gate_path)

assert gate["status"] == "PASS_PHASE12_5_SCOPED_LOCAL_INTEGRITY_GATE"
assert gate["phase12_5_integration_gate_passed"] is True
assert gate["cumulative_successful_checks"] == 903

protected = gate["protected_files"]

def verify_protected():
    for relative, expected in protected.items():
        path = (root / relative).resolve()
        assert path.is_relative_to(root), relative
        assert sha(path.read_bytes()) == expected, relative

verify_protected()

print("=" * 72)
print("12.6 - BACKEND STORAGE INTEGRITY ASSESSMENT")
print("=" * 72)
print("[PASS] Phase 12.5 certified baseline: 903 checks")

from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.server.routes import workspace_autosave as routes
from backend.server.stores import workspace_session_store as store

assert loaded_candidates == set(module_sources)
print("[PASS] Both exact backend candidate modules loaded")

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

def review(name, evidence):
    results.append({
        "name": name,
        "status": "REVIEW",
        "evidence": evidence
    })
    print("[REVIEW]", name, evidence, flush=True)

def snapshot(path):
    return {
        p.relative_to(path).as_posix(): sha(p.read_bytes())
        for p in path.rglob("*")
        if p.is_file()
    }

# ============================================================
# 1. CURRENT SOURCE EVIDENCE
# ============================================================

print("\n1 - INSTALLED STORAGE SOURCE")

source_inventory = {}

for module in [store, routes]:

    path = Path(module.__file__).resolve()
    assert path.is_relative_to(root)

    text = candidate_sources.get(path, path.read_bytes()).decode("utf-8-sig")
    tree = ast.parse(text)

    functions = {}

    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        name = node.name

        if any(term in name.lower() for term in [
            "write_json",
            "read_json",
            "session_root",
            "safe_slug",
            "manifest",
            "revision",
            "native_save",
            "native_restore",
            "autosave_workspace",
            "load_saved_workspace"
        ]):
            functions[name] = ast.get_source_segment(text, node)

    source_inventory[path.relative_to(root).as_posix()] = {
        "sha256": sha(candidate_sources.get(path, path.read_bytes())),
        "functions": functions
    }

    print("[PASS] Source inventory:", path.name)
    print("       Relevant functions:", len(functions))

print("\nACTUAL STORAGE WRITE FUNCTION:")

store_key = Path(store.__file__).resolve().relative_to(root).as_posix()

print(
    source_inventory[store_key]["functions"]["write_json"]
)

print("\nACTUAL STORAGE READ FUNCTION:")

print(
    source_inventory[store_key]["functions"]["read_json"]
)

# ============================================================
# 2. SINGLE-FILE STORAGE SAFETY
# ============================================================

print("\n2 - JSON STORAGE SAFETY")

with TemporaryDirectory(prefix="lc_phase12_6_") as tmp:

    isolated = Path(tmp).resolve()
    scratch = isolated / "scratch"
    scratch.mkdir()

    target = scratch / "state.json"

    original = {
        "version": 1,
        "text": "Original committed article"
    }

    replacement = {
        "version": 2,
        "text": "Replacement article"
    }

    store.write_json(target, original)

    check(
        "S01 JSON write/read round trip",
        store.read_json(target) == original
    )

    original_bytes = target.read_bytes()

    # Simulate serialization failure before persistence.

    try:
        store.write_json(target, {"invalid": object()})
        rejected = False
    except (TypeError, ValueError):
        rejected = True

    check(
        "S02 Serialization failure preserves existing file",
        rejected and target.read_bytes() == original_bytes
    )

    # Simulate interrupted direct destination writes.
    # Also cover atomic replacement implementations.

    actual_write = Path.write_text
    actual_replace = __import__("os").replace

    fault = {"triggered": False, "mode": None}

    def interrupted_write(path, data, *args, **kwargs):

        if path.resolve() == target.resolve():
            fault["triggered"] = True
            fault["mode"] = "direct_destination_write"

            actual_write(
                path,
                '{"incomplete":',
                encoding="utf-8"
            )

            raise OSError("Simulated interrupted write")

        return actual_write(path, data, *args, **kwargs)

    def interrupted_replace(src, dst, *args, **kwargs):

        if Path(dst).resolve() == target.resolve():
            fault["triggered"] = True
            fault["mode"] = "atomic_replacement"

            raise OSError("Simulated replacement failure")

        return actual_replace(src, dst, *args, **kwargs)

    error = None

    try:
        with patch.object(
            Path, "write_text", interrupted_write
        ), patch(
            "os.replace", interrupted_replace
        ):
            store.write_json(target, replacement)

    except OSError as exc:
        error = str(exc)

    if fault["triggered"]:

        check(
            "S03 Interrupted write preserves committed JSON",
            error is not None
            and target.read_bytes() == original_bytes,
            {
                "fault_mode": fault["mode"],
                "error": error,
                "file_content": target.read_text(
                    encoding="utf-8",
                    errors="replace"
                )
            }
        )

    else:
        review(
            "S03 Interrupted write safety",
            "Current writer uses a different persistence primitive"
        )

    # Repair only the deliberately damaged temporary fixture.

    store.write_json(target, original)

    check(
        "S04 Storage remains writable after failure",
        store.read_json(target) == original
    )

    store.write_json(target, {
        "version": 3,
        "text": "Unicode: café — testing persistence"
    })

    check(
        "S05 Unicode content preserved",
        store.read_json(target)["text"] ==
            "Unicode: café — testing persistence"
    )

    # ========================================================
    # 3. ACTUAL NATIVE SAVE / RESTORE ROUTES
    # ========================================================

    print("\n3 - NATIVE SESSION STORAGE")

    data_root = isolated / "workspaces"
    suffix = uuid.uuid4().hex[:10]

    ws = "ws_storage_" + suffix
    sid = "session_storage_" + suffix

    other_sid = "session_other_" + suffix

    def payload(session, value, revision):

        return {
            "workspace_id": ws,
            "session_id": session,
            "domain": "https://example.com",
            "title": "Storage assessment",
            "active_document_id": "doc_1",

            "documents": [{
                "document_id": "doc_1",
                "doc_id": "doc_1",
                "docId": "doc_1",
                "title": "Storage article",
                "filename": "article.html",
                "ext": ".html",
                "html": "<p>" + value + "</p>",
                "text": value,
                "metadata": {
                    "source": "storage_assessment",
                    "test_value": 17
                },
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

        session = store.session_root(ws, sid).resolve()
        other = store.session_root(ws, other_sid).resolve()

        assert session.is_relative_to(data_root.resolve())
        assert other.is_relative_to(data_root.resolve())
        assert session != other

        app = FastAPI()
        app.include_router(routes.router)

        with TestClient(
            app,
            raise_server_exceptions=False
        ) as client:

            def save(body):
                return client.post(
                    "/api/workspace/autosave",
                    json=body
                )

            def restore(session_id):
                return client.get(
                    "/api/workspace/saved-session",
                    params={
                        "workspace_id": ws,
                        "session_id": session_id
                    }
                )

            first = save(payload(
                sid, "Original article", "new"
            ))

            second = save(payload(
                other_sid, "Independent article", "new"
            ))

            assert first.status_code == 200, first.text
            assert second.status_code == 200, second.text

            other_before = snapshot(other)

            check(
                "S06 Independent native session directories",
                session.is_dir()
                and other.is_dir()
                and session != other
            )

            first_revision = first.json()["revision"]

            saved = restore(sid)

            assert saved.status_code == 200, saved.text

            body = saved.json()

            document = body["documents"]["documents"][0]

            check(
                "S07 Native HTML and text round trip",
                document["html"] == "<p>Original article</p>"
                and document["text"] == "Original article"
            )

            check(
                "S08 Native document metadata preserved",
                document["metadata"]["test_value"] == 17
                and document["metadata"]["source"] ==
                    "storage_assessment"
            )

            check(
                "S09 Revision receipt matches stored session",
                body["revision"] == first_revision
            )

            files = [
                p for p in session.rglob("*.json")
                if p.is_file()
            ]

            check(
                "S10 All native JSON files are readable",
                bool(files)
                and all(isinstance(load(p), dict) for p in files)
            )

            updated = save(payload(
                sid, "Updated article", first_revision
            ))

            assert updated.status_code == 200, updated.text

            revision = updated.json()["revision"]

            check(
                "S11 Successful update advances revision",
                revision != first_revision
                and updated.json()["previous_revision"] ==
                    first_revision
            )

            check(
                "S12 Other session remains byte-identical",
                snapshot(other) == other_before
            )

            # =================================================
            # 4. CORRUPT AND MISSING STORAGE FILES
            # =================================================

            print("\n4 - CORRUPTED AND INCOMPLETE STORAGE")

            documents_path = session / "documents/documents.json"

            assert documents_path.is_file()

            good_bytes = documents_path.read_bytes()

            try:

                documents_path.write_bytes(b'{"broken":')

                corrupt_before = snapshot(session)

                corrupt_read = restore(sid)

                check(
                    "S13 Corrupt document storage rejected",
                    corrupt_read.status_code >= 400,
                    {"http_status": corrupt_read.status_code}
                )

                corrupt_write = save(payload(
                    sid, "Must not overwrite corruption", revision
                ))

                check(
                    "S14 Save cannot silently replace corruption",
                    corrupt_write.status_code >= 400
                    and snapshot(session) == corrupt_before,
                    {"http_status": corrupt_write.status_code}
                )

            finally:
                documents_path.write_bytes(good_bytes)

            try:

                documents_path.unlink()

                missing_before = snapshot(session)

                missing_read = restore(sid)

                check(
                    "S15 Missing document storage rejected",
                    missing_read.status_code >= 400,
                    {"http_status": missing_read.status_code}
                )

                check(
                    "S16 Restore does not silently recreate missing storage",
                    snapshot(session) == missing_before
                )

            finally:
                documents_path.write_bytes(good_bytes)

            final = restore(sid)

            check(
                "S17 Valid fixture restoration remains operational",
                final.status_code == 200
                and final.json()["documents"]["documents"][0]["text"]
                    == "Updated article"
            )

            check(
                "S18 Unrelated session survives fault scenarios",
                snapshot(other) == other_before
            )


            print("\n5 - EXTENDED STORAGE REGRESSIONS")

            required_files = ['manifest.json', 'documents/documents.json', 'imports/imported_sitemaps.json', 'drafts/draft_topics.json', 'engine/session_state.json', 'decisions/decisions.json']

            for number, relative in enumerate(required_files, 19):

                path = session / relative
                assert path.is_file(), relative

                original_file = path.read_bytes()

                try:
                    path.unlink()
                    before = snapshot(session)

                    rejected_read = restore(sid)

                    rejected_write = save(payload(
                        sid, "Must not repair implicitly", revision
                    ))

                    check(
                        f"S{number:02d} Missing {relative} rejected without mutation",
                        rejected_read.status_code == 503
                        and rejected_write.status_code == 503
                        and snapshot(session) == before,
                        {
                            "read_status": rejected_read.status_code,
                            "write_status": rejected_write.status_code
                        }
                    )

                finally:
                    path.write_bytes(original_file)

            import os

            before = snapshot(scratch)

            try:
                with patch(
                    "os.fsync",
                    side_effect=OSError("Simulated flush failure")
                ):
                    store.write_json(target, replacement)

                rejected = False

            except OSError:
                rejected = True

            check(
                "S25 Flush failure preserves committed data and cleans temporary file",
                rejected and snapshot(scratch) == before
            )

            fresh = scratch / "new-state.json"

            try:
                with patch(
                    "os.replace",
                    side_effect=OSError("Simulated first commit failure")
                ):
                    store.write_json(fresh, replacement)

                rejected = False

            except OSError:
                rejected = True

            check(
                "S26 Failed first commit leaves no incomplete destination or temporary file",
                rejected
                and not fresh.exists()
                and snapshot(scratch) == before
            )

            assert restore(sid).status_code == 200
            assert snapshot(other) == other_before


assert not isolated.exists()

verify_protected()

# ============================================================
# 5. REPORT
# ============================================================

assert len(results) == 26
assert {
    item["name"].split(" ", 1)[0] for item in results
} == {"S" + str(i).zfill(2) for i in range(1, 27)}

passed = sum(x["status"] == "PASS" for x in results)
failed = sum(x["status"] == "FAIL" for x in results)
reviews = sum(x["status"] == "REVIEW" for x in results)

stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")

report = reports / (
    "PHASE12_6_STORAGE_QUALIFICATION_" + stamp + ".json"
)

record = {
    "phase": "12.6",
    "assessment_report": 'PHASE12_6_STORAGE_ASSESSMENT_20261215_215534_485482.json',
    "assessment_report_sha256": 'c8c3b5472a335c5adca6ab8a47f161a5dc88938c0b3b43b6180e66b8de470c1d',
    "candidate_files": candidate_records,
    "expected_checks": 26,
    "backend_candidates_installed": False,
    "status": (
        "STORAGE_CORRECTION_REQUIRED"
        if failed else
        "STORAGE_REVIEW_REQUIRED"
        if reviews else
        "PASS_STORAGE_CORRECTION_CANDIDATES"
    ),

    "previous_gate": gate_path.name,
    "previous_gate_sha256": sha(gate_path.read_bytes()),

    "previous_successful_checks": 903,
    "checks_executed": len(results),
    "checks_passed": passed,
    "checks_failed": failed,
    "checks_require_review": reviews,

    "checks": results,
    "source_inventory": source_inventory,
    "protected_files": protected,

    "isolated_native_storage": True,
    "temporary_storage_released": True,

    "application_files_modified": 0,
    "customer_data_modified": False,

    "phase12_6_integration_gate_passed": False,
    "production_activation": False
}

with report.open("x", encoding="utf-8") as handle:
    json.dump(record, handle, indent=2, ensure_ascii=True)

print("\n" + "=" * 72)
print("12.6 STORAGE ASSESSMENT RESULTS")
print("=" * 72)
print("Checks executed:", len(results))
print("PASS:", passed)
print("FAIL:", failed)
print("REVIEW:", reviews)

for item in results:
    if item["status"] != "PASS":
        print(
            "[" + item["status"] + "]",
            item["name"]
        )

print("Application files modified: 0")
print("Temporary storage released: YES")
print("Previous certified checks: 903")
print("STATUS:", record["status"])
print("REPORT:", report)
print("Production activation: NO-GO")
print("=" * 72)


if failed or reviews or passed != 26:
    raise SystemExit(1)

print("Cumulative successful checks:", 903 + passed)
print("Backend candidate installation: READY")
print("Application files modified: 0")

from pathlib import Path
from datetime import datetime, timezone
from tempfile import TemporaryDirectory
from unittest.mock import patch
from copy import deepcopy
import hashlib
import json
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
    "PHASE12_10_FINAL_INTEGRATION_GATE_"
    "20261216_180845_473720.json"
)

gate = load(gate_path)

assert gate["phase12_10_integration_gate_passed"] is True
assert gate["cumulative_successful_checks"] == 1139

protected = gate["protected_files"]

def verify_protected():
    for relative, expected in protected.items():
        path = (root / relative).resolve()
        assert path.is_relative_to(root), relative
        assert sha(path.read_bytes()) == expected, relative

verify_protected()

print("=" * 72)
print("12.11A - EXTENDED NATIVE PERSISTENCE QUALIFICATION")
print("=" * 72)
print("[PASS] Installed 1139-check baseline verified")

from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.server.routes import workspace_autosave as routes
from backend.server.stores import workspace_session_store as store

application = FastAPI()
application.include_router(routes.router)

SAVE = "/api/workspace/autosave"
RESTORE = "/api/workspace/saved-session"

assert SAVE in {
    route.path for route in application.routes
}

assert RESTORE in {
    route.path for route in application.routes
}

print("[PASS] Actual installed native routes available")

checks = []

def check(name, fn):
    try:
        fn()

        checks.append({
            "name": name,
            "status": "PASS"
        })

        print("[PASS]", name, flush=True)

    except Exception as error:

        checks.append({
            "name": name,
            "status": "FAIL",
            "error": repr(error)
        })

        print("[FAIL]", name, repr(error), flush=True)

suffix = uuid.uuid4().hex

A = {
    "workspace_id": "ws_phase12_test_" + suffix,
    "session_id": "session_a"
}

B = {
    "workspace_id": A["workspace_id"],
    "session_id": "session_b"
}

C = {
    "workspace_id": "ws_phase12_other_" + suffix,
    "session_id": "session_a"
}

metadata = {
    "author": "Synthetic qualification author",
    "language": "en",
    "custom_fields": {
        "classification": "fictional_test",
        "reviewed": True,
        "priority": 3,
        "optional": None
    },
    "tags": ["alpha", "beta"],
    "nested": [
        {"key": "first", "value": 12},
        {"key": "second", "value": False}
    ],
    "unicode": "Semantic test \u03b1 \u03b2"
}

def document(did, text, meta):

    return {
        "document_id": did,
        "doc_id": did,
        "docId": did,
        "title": "Qualification " + did,
        "filename": did + ".html",
        "ext": ".html",
        "html": "<p>" + text + "</p>",
        "text": text,
        "metadata": deepcopy(meta),
        "code": did.upper()
    }

engine = {
    "reason": "after_article_edit",
    "last_engine_run": {
        "run_id": "fictional_engine_run",
        "completed_at": "2026-12-16T12:00:00Z",
        "status": "completed",
        "summary": {
            "matched": 3,
            "unmatched": 1
        }
    },
    "accepted_links": [
        {
            "anchor": "accepted example",
            "url": "https://example.com/accepted",
            "document_id": "doc_1"
        }
    ],
    "rejected_links": [
        {
            "anchor": "rejected example",
            "url": "https://example.com/rejected",
            "document_id": "doc_1"
        }
    ],
    "manual_links": [
        {
            "anchor": "manual example",
            "url": "https://example.com/manual",
            "document_id": "doc_2"
        }
    ]
}

decisions = [
    {
        "document_id": "doc_1",
        "anchor": "accepted example",
        "url": "https://example.com/accepted",
        "decision": "accepted"
    },
    {
        "document_id": "doc_2",
        "anchor": "rejected example",
        "url": "https://example.com/rejected",
        "decision": "rejected"
    }
]

def payload(context, prefix):

    return {
        **context,
        "domain": "https://example.com",
        "title": prefix + " qualification session",
        "active_document_id": "doc_2",
        "documents": [
            document(
                "doc_1",
                prefix + " first article",
                metadata
            ),
            document(
                "doc_2",
                prefix + " second article",
                {
                    "independent": True,
                    "labels": ["second"]
                }
            )
        ],
        "imported_urls": [],
        "draft_topics": [],
        "decisions": deepcopy(decisions),
        "engine_state": deepcopy(engine),
        "expected_revision": "new"
    }

def post(client, body, expected_status=200):

    response = client.post(SAVE, json=body)

    assert response.status_code == expected_status, (
        response.status_code,
        response.text
    )

    return response.json()

def read(client, context):

    response = client.get(
        RESTORE,
        params=context
    )

    assert response.status_code == 200, (
        response.status_code,
        response.text
    )

    return response.json()

def snapshot(directory):

    return {
        path.relative_to(directory).as_posix():
            sha(path.read_bytes())
        for path in directory.rglob("*")
        if path.is_file()
        and not path.name.endswith(".lock")
    }

# ============================================================
# 1. ISOLATED NATIVE PERSISTENCE FIXTURES
# ============================================================

with TemporaryDirectory(
    prefix="lc_phase12_extended_"
) as tmp:

    isolated = Path(tmp).resolve()

    assert not isolated.is_relative_to(root)

    with patch.object(store, "DATA_DIR", isolated):

        for context in (A, B, C):

            session_path = store.session_root(
                context["workspace_id"],
                context["session_id"]
            ).resolve()

            assert session_path.is_relative_to(
                isolated
            ), session_path

        print("[PASS] All fixture storage isolated")

        with TestClient(application) as client:

            original_a = payload(A, "A")
            original_b = payload(B, "B")
            original_c = payload(C, "C")

            receipt_a = post(client, original_a)
            receipt_b = post(client, original_b)
            receipt_c = post(client, original_c)

            saved_a = read(client, A)
            saved_b = read(client, B)
            saved_c = read(client, C)

            root_b = store.session_root(
                B["workspace_id"],
                B["session_id"]
            )

            root_c = store.session_root(
                C["workspace_id"],
                C["session_id"]
            )

            baseline_b = snapshot(root_b)
            baseline_c = snapshot(root_c)

            print("[PASS] Three fictional sessions persisted")
            print(
                "RESTORED TOP-LEVEL FIELDS:",
                sorted(saved_a)
            )

            print(
                "RESTORED ENGINE STATE:",
                json.dumps(
                    saved_a.get("engine_state"),
                    ensure_ascii=True
                )
            )

            print(
                "RESTORED DECISIONS:",
                json.dumps(
                    saved_a.get("decisions"),
                    ensure_ascii=True
                )
            )

            # =================================================
            # 2. DOCUMENT AND METADATA QUALIFICATION
            # =================================================

            def p01():

                assert (
                    saved_a["revision"] ==
                    receipt_a["revision"]
                )

                assert (
                    receipt_a["previous_revision"] ==
                    "new"
                )

                assert (
                    saved_a["manifest"]["workspace_id"] ==
                    A["workspace_id"]
                )

                assert (
                    saved_a["manifest"]["session_id"] ==
                    A["session_id"]
                )

            check(
                "P01 Native revision and lifecycle receipt",
                p01
            )

            def p02():

                actual = saved_a["documents"]["documents"]

                assert len(actual) == 2

                assert [
                    d["document_id"] for d in actual
                ] == ["doc_1", "doc_2"]

                assert (
                    saved_a["documents"]["active_document_id"]
                    == "doc_2"
                )

            check(
                "P02 Document collection and active selection",
                p02
            )

            def p03():

                actual = saved_a["documents"]["documents"][0]

                assert actual["metadata"] == metadata, (
                    actual.get("metadata")
                )

            check(
                "P03 Complete nested document metadata",
                p03
            )

            def p04():

                actual = saved_a["documents"]["documents"][1]

                assert actual["metadata"] == (
                    original_a["documents"][1]["metadata"]
                )

            check(
                "P04 Independent second-document metadata",
                p04
            )

            def p05():

                for actual, expected in zip(
                    saved_a["documents"]["documents"],
                    original_a["documents"]
                ):

                    for key in [
                        "title",
                        "filename",
                        "ext",
                        "html",
                        "text",
                        "code"
                    ]:

                        assert actual[key] == expected[key], key

            check(
                "P05 Complete supported document fields",
                p05
            )

            # =================================================
            # 3. RETAINED ENGINE STATE AND DECISIONS
            # =================================================

            def engine_value(saved, key):

                block = saved["engine_state"]

                assert isinstance(block, dict)

                if key in block:
                    return block[key]

                raw_state = block.get("raw_state")

                assert isinstance(raw_state, dict), (
                    "Engine field unavailable: " + key,
                    block
                )

                assert key in raw_state, key

                return raw_state[key]

            def decision_values(saved):

                block = saved["decisions"]

                if isinstance(block, list):
                    return block

                assert isinstance(block, dict)
                assert "decisions" in block, block

                return block["decisions"]

            def engine_check(saved, expected, field):

                assert (
                    engine_value(saved, field) ==
                    expected[field]
                ), (
                    field,
                    engine_value(saved, field),
                    expected[field]
                )

            check(
                "P06 Last engine-run information",
                lambda: engine_check(
                    saved_a,
                    engine,
                    "last_engine_run"
                )
            )

            check(
                "P07 Accepted-link persistence",
                lambda: engine_check(
                    saved_a,
                    engine,
                    "accepted_links"
                )
            )

            check(
                "P08 Rejected-link persistence",
                lambda: engine_check(
                    saved_a,
                    engine,
                    "rejected_links"
                )
            )

            check(
                "P09 Manual-link persistence",
                lambda: engine_check(
                    saved_a,
                    engine,
                    "manual_links"
                )
            )

            def p10():

                assert decision_values(saved_a) == decisions

            check(
                "P10 Complete decision persistence",
                p10
            )

            # =================================================
            # 4. UPDATE AND REVISION CONTINUITY
            # =================================================

            updated = deepcopy(original_a)

            updated["expected_revision"] = saved_a["revision"]

            updated["documents"][0]["metadata"][
                "custom_fields"
            ]["priority"] = 8

            updated["documents"][0]["metadata"][
                "tags"
            ].append("updated")

            updated["documents"][0]["text"] = (
                "Updated fictional article"
            )

            updated["documents"][0]["html"] = (
                "<p>Updated fictional article</p>"
            )

            updated["engine_state"][
                "last_engine_run"
            ]["run_id"] = "fictional_second_run"

            updated["engine_state"][
                "accepted_links"
            ].append({
                "anchor": "second accepted link",
                "url": "https://example.com/second",
                "document_id": "doc_2"
            })

            updated["decisions"].append({
                "document_id": "doc_2",
                "anchor": "second accepted link",
                "url": "https://example.com/second",
                "decision": "accepted"
            })

            update_receipt = post(client, updated)

            restored = read(client, A)

            def p11():

                assert (
                    update_receipt["previous_revision"] ==
                    saved_a["revision"]
                )

                assert (
                    update_receipt["revision"] !=
                    saved_a["revision"]
                )

                assert (
                    restored["revision"] ==
                    update_receipt["revision"]
                )

            check(
                "P11 Updated revision continuity",
                p11
            )

            def p12():

                assert (
                    restored["documents"]["documents"][0]
                    ["metadata"] ==
                    updated["documents"][0]["metadata"]
                )

            check(
                "P12 Updated nested metadata restored",
                p12
            )

            def p13():

                assert (
                    restored["documents"]["documents"][1] ==
                    saved_a["documents"]["documents"][1]
                )

            check(
                "P13 Untouched document fully preserved",
                p13
            )

            def p14():

                for key in [
                    "last_engine_run",
                    "accepted_links",
                    "rejected_links",
                    "manual_links"
                ]:

                    engine_check(
                        restored,
                        updated["engine_state"],
                        key
                    )

            check(
                "P14 Updated engine state fully restored",
                p14
            )

            def p15():

                assert (
                    decision_values(restored) ==
                    updated["decisions"]
                )

            check(
                "P15 Updated decision collection restored",
                p15
            )

            # =================================================
            # 5. STALE REQUEST AND ISOLATION PROTECTION
            # =================================================

            def p16():

                stale = deepcopy(updated)

                stale["documents"][0]["metadata"] = {
                    "stale_overwrite": True
                }

                post(client, stale, expected_status=409)

                assert read(client, A) == restored

            check(
                "P16 Stale revision cannot overwrite metadata",
                p16
            )

            def p17():

                assert read(client, B) == saved_b
                assert snapshot(root_b) == baseline_b

            check(
                "P17 Same-workspace independent session isolation",
                p17
            )

            def p18():

                assert read(client, C) == saved_c
                assert snapshot(root_c) == baseline_c

            check(
                "P18 Independent workspace isolation",
                p18
            )

            def p19():

                session_a = store.session_root(
                    A["workspace_id"],
                    A["session_id"]
                )

                before = snapshot(session_a)

                assert read(client, A) == restored
                assert read(client, A) == restored

                assert snapshot(session_a) == before

            check(
                "P19 Repeated restore remains read-only",
                p19
            )

            # =================================================
            # 6. INTENTIONAL DOCUMENT REMOVAL
            # =================================================

            removal = deepcopy(updated)

            removal["expected_revision"] = restored["revision"]

            removal["documents"] = []

            removal["active_document_id"] = ""

            removal["engine_state"]["reason"] = (
                "after_document_removal"
            )

            removal["engine_state"]["accepted_links"] = []
            removal["engine_state"]["rejected_links"] = []
            removal["engine_state"]["manual_links"] = []
            removal["decisions"] = []

            removal_receipt = post(client, removal)

            empty = read(client, A)

            def p20():

                assert (
                    empty["documents"]["documents"] == []
                )

                assert (
                    empty["documents"]["active_document_id"] == ""
                )

                assert (
                    empty["revision"] ==
                    removal_receipt["revision"]
                )

            check(
                "P20 Intentional empty collection preserved",
                p20
            )

            def p21():

                for key in [
                    "accepted_links",
                    "rejected_links",
                    "manual_links"
                ]:

                    assert engine_value(empty, key) == []

                assert decision_values(empty) == []

            check(
                "P21 Explicitly cleared link state preserved",
                p21
            )

            def p22():

                assert read(client, A) == empty

                assert snapshot(root_b) == baseline_b
                assert snapshot(root_c) == baseline_c

            check(
                "P22 Removal cannot affect independent sessions",
                p22
            )

            # Preserve diagnostics, not customer data.

            diagnostics = {
                "initial_saved_fields": sorted(saved_a),
                "initial_engine_state": saved_a["engine_state"],
                "updated_engine_state": restored["engine_state"],
                "empty_engine_state": empty["engine_state"],
                "initial_decisions": saved_a["decisions"],
                "updated_decisions": restored["decisions"],
                "initial_metadata": [
                    d.get("metadata")
                    for d in saved_a["documents"]["documents"]
                ],
                "updated_metadata": [
                    d.get("metadata")
                    for d in restored["documents"]["documents"]
                ]
            }

    print("[PASS] Isolated native execution completed")

assert not isolated.exists()

verify_protected()

assert store.DATA_DIR.resolve() != isolated

print("[PASS] Temporary native storage released")
print("[PASS] Installed application unchanged")

# ============================================================
# 7. FINAL QUALIFICATION REPORT
# ============================================================

assert len(checks) == 22

assert {
    item["name"].split(" ", 1)[0]
    for item in checks
} == {
    "P" + str(i).zfill(2)
    for i in range(1, 23)
}

passed = sum(
    item["status"] == "PASS"
    for item in checks
)

failed = sum(
    item["status"] == "FAIL"
    for item in checks
)

qualified = passed == 22 and failed == 0

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

report = reports / (
    "PHASE12_11A_NATIVE_PERSISTENCE_"
    + stamp + ".json"
)

record = {
    "phase": "12.11A",
    "status": (
        "PASS_EXTENDED_NATIVE_PERSISTENCE"
        if qualified else
        "EXTENDED_PERSISTENCE_REVIEW_REQUIRED"
    ),
    "previous_gate": gate_path.name,
    "previous_gate_sha256": sha(gate_path.read_bytes()),
    "previous_successful_checks": 1139,

    "checks_executed": len(checks),
    "checks_passed": passed,
    "checks_failed": failed,
    "checks": checks,

    "diagnostics": diagnostics,
    "protected_files": protected,

    "native_backend_tested": True,
    "nested_metadata_tested": True,
    "retained_engine_state_tested": True,
    "decision_persistence_tested": True,

    "actual_browser_roundtrip_tested": False,
    "browser_crash_recovery_tested": False,
    "production_deployment_certified": False,

    "application_files_modified": 0,
    "customer_data_modified": False,

    "phase12_11_integration_gate_passed": False,
    "production_activation": False
}

with report.open("x", encoding="utf-8") as handle:
    json.dump(
        record,
        handle,
        indent=2,
        ensure_ascii=True
    )

assert load(report) == record

print()
print("=" * 72)
print("12.11A EXTENDED NATIVE PERSISTENCE RESULTS")
print("=" * 72)

for item in checks:
    if item["status"] == "FAIL":
        print("[FAIL]", item)

print("Checks executed:", len(checks))
print("Checks passed:", passed, "/ 22")
print("Checks failed:", failed)
print("Previous accepted checks: 1139")
print("Application files modified: 0")
print("STATUS:", record["status"])
print("REPORT:", report)

if qualified:
    print("Cumulative successful checks:", 1139 + passed)
    print("12.11B BROWSER ROUNDTRIP: READY")
else:
    print("12.11B BROWSER ROUNDTRIP: BLOCKED")

print("PRODUCTION ACTIVATION: NO-GO")
print("=" * 72)

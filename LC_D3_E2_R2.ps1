& {
    $ErrorActionPreference = "Stop"
    Set-Location "C:\Users\HP\Documents\LinkCraftor"

@'
import copy
import json
import hashlib
import tempfile
import shutil

from pathlib import Path
from datetime import datetime
from unittest.mock import patch

from backend.server.stores import (
    source_lifecycle_control as lifecycle,
)

from backend.server.universal_unified_content_document import (
    uucd_engine_v1 as engine,
    uucd_persistence_v1 as persistence,
)

from backend.server.universal_article_body_store import (
    body_store_manager_v1 as manager,
)

ROOT = Path.cwd().resolve()
DATA = ROOT / "backend/server/data"
EVIDENCE = ROOT / "qualification_evidence/part3"

REPORT = EVIDENCE / (
    "LC_PART3_CORRECTION_D3_E2R_REPORT_"
    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    + ".json"
)

RESULTS = []

def require(condition, message):
    if not condition:
        raise AssertionError(message)

def passed(label):
    RESULTS.append(label)
    print("[PASS]", label)

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def snapshot():
    return {
        path.relative_to(DATA).as_posix(): (
            path.stat().st_size,
            path.stat().st_mtime_ns,
        )
        for folder in (
            "source_lifecycle_controls",
            "universal_article_body_store",
            "universal_unified_content_documents",
        )
        for path in (DATA / folder).rglob("*")
        if path.is_file()
        and not path.name.endswith(".lock")
    }

print("=" * 72)
print("D3-E2-R - TARGETED PERSISTENCE RECOVERY")
print("=" * 72)

before = snapshot()

previous = json.loads(
    (
        EVIDENCE
        / "LC_PART3_CORRECTION_D2_E1R_CONTRACTS_20261215_162711_229465.json"
    ).read_text(encoding="utf-8-sig")
)

hashes = previous["source_fingerprints"]

for filename, digest in hashes.items():
    require(
        sha(Path(filename)) == digest,
        "Qualified source changed: " + filename,
    )

passed("Qualified application baseline preserved")

fixture = json.loads(
    (
        EVIDENCE
        / "LC_PART3_BATCH_A1_EVIDENCE_20261213_204935.json"
    ).read_text(encoding="utf-8-sig")
)

envelope = copy.deepcopy(next(
    item
    for item in fixture["native_envelopes"].values()
    if isinstance(item, dict)
    and item.get("envelope_status")
        == "READY_FOR_BODY_STORE"
    and "body_payload" in item
))

engine.validate_universal_handoff_envelope_v1(
    envelope
)

workspace = envelope["uucd_record"]["workspace_id"]

require(
    workspace.startswith("ws_part3_"),
    "Non-test workspace rejected",
)

passed("Existing certified test envelope restored")

class InjectedFailure(RuntimeError):
    pass

with tempfile.TemporaryDirectory(
    prefix="lc_d3_e2r_"
) as temporary:

    safe = Path(temporary).resolve()

    require(
        not safe.is_relative_to(ROOT),
        "Temporary environment overlaps live project",
    )

    # Establish the complete canonical root.

    server = safe / "backend/server"
    server.mkdir(parents=True)

    shutil.copy2(
        ROOT / "backend/server/main.py",
        server / "main.py",
    )

    registry_root = (
        server / "data/source_lifecycle_controls"
    )

    registry_root.mkdir(parents=True)

    expected_registry = (
        registry_root
        / workspace
        / (
            "source_lifecycle_control_"
            + workspace
            + ".json"
        )
    )

    expected_registry.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Redirect the existing registry storage root.
    # No lifecycle validation is bypassed.

    require(
        hasattr(lifecycle, "LIFECYCLE_CONTROL_DIR"),
        "Native lifecycle directory binding unavailable",
    )

    with patch.object(
        lifecycle,
        "LIFECYCLE_CONTROL_DIR",
        registry_root,
    ):

        actual_registry = (
            lifecycle.lifecycle_control_path(
                workspace
            ).absolute()
        )

        require(
            actual_registry == expected_registry,
            "Isolated registry root verification failed",
        )

        require(
            (server / "main.py").is_file(),
            "Canonical project marker missing",
        )

        passed("Canonical project prerequisites verified")

        registry = lifecycle.load_lifecycle_control(
            workspace
        )

        require(
            registry["workspace_id"] == workspace,
            "Isolated registry identity mismatch",
        )

        passed("Native isolated registry loaded")

        with lifecycle.lifecycle_transaction_lock(workspace):

            prepared = (
                engine
                .prepare_version_aware_uucd_envelope_v1(
                    copy.deepcopy(envelope),
                    project_root=safe,
                )
            )

        incoming = prepared["envelope"]["uucd_record"]

        body_path = safe / incoming["body_ref"]
        document_path = safe / incoming["content_ref"]

        require(
            body_path.resolve().is_relative_to(safe)
            and document_path.resolve().is_relative_to(safe),
            "Persistence destination escaped fixture",
        )

        passed("Native canonical identity preparation")

        def persist():
            with lifecycle.lifecycle_transaction_lock(workspace):
                return (
                    persistence
                    .persist_version_aware_envelope_v1(
                        copy.deepcopy(envelope),
                        project_root=safe,
                    )
                )

        with patch.object(
            persistence,
            "persist_finalized_uucd_v1",
            side_effect=InjectedFailure(
                "Controlled publication interruption"
            ),
        ):

            try:
                persist()
            except InjectedFailure:
                pass
            else:
                raise AssertionError(
                    "Injected failure was not reached"
                )

        require(
            body_path.is_file()
            and not document_path.exists(),
            "Unexpected interrupted transaction state",
        )

        require(
            sha(body_path) == incoming["content_hash"],
            "Interrupted body integrity mismatch",
        )

        body_bytes = body_path.read_bytes()

        passed("Interrupted publication preserves body")

        recovered = persist()

        require(
            recovered["status"]
            == "VERSION_AWARE_PERSISTENCE_COMPLETE",
            "Native persistence retry failed",
        )

        require(
            recovered["disposition"]
            == "RECOVERED_VERIFIED_BODY",
            "Verified body recovery classification differs",
        )

        require(
            body_path.read_bytes() == body_bytes
            and document_path.is_file(),
            "Recovery artifact integrity failed",
        )

        passed("Native interrupted transaction recovered")

        final_record = recovered[
            "persisted_uucd_record"
        ]

        persistence.verify_persisted_record_integrity_v1(
            final_record
        )

        document_bytes = document_path.read_bytes()

        retry = persist()

        require(
            retry["disposition"] == "REUSED_VERIFIED",
            "Completed transaction was not reused",
        )

        require(
            document_path.read_bytes() == document_bytes
            and body_path.read_bytes() == body_bytes,
            "Repeated persistence modified artifacts",
        )

        passed("Completed retry is idempotent")

        physical = (
            manager.reconcile_workspace_physical_bodies_v1(
                workspace_id=workspace,
                project_root=safe,
            )
        )

        require(
            physical["status"]
            == "PHYSICAL_RECONCILIATION_PASS"
            and physical["document_count"] == 1
            and physical["physical_body_count"] == 1
            and not physical["findings"],
            "Recovered corpus is inconsistent",
        )

        passed("Recovered corpus contains no orphan bodies")

require(
    snapshot() == before,
    "Operational storage changed",
)

passed("Operational storage unchanged")

for filename, digest in hashes.items():
    require(
        sha(Path(filename)) == digest,
        "Application source modified",
    )

passed("Application source fingerprints preserved")

report = {
    "correction": "D3-E2-R",
    "decision": "NATIVE_INTERRUPTED_PERSISTENCE_RECOVERY_PASS",
    "results": RESULTS,
    "source_fingerprints": hashes,
    "recovery_disposition": recovered["disposition"],
    "retry_disposition": retry["disposition"],
    "previous_version_planning_results_preserved": True,
    "application_source_modified": False,
    "live_storage_modified": False,
    "actual_process_termination_tested": False,
    "runtime_integration_performed": False,
    "production_activation_authorized": False,
}

with REPORT.open("x", encoding="utf-8") as handle:
    json.dump(report, handle, indent=2)

print("\n" + "=" * 72)
print("D3-E2-R RESULTS")
print("=" * 72)
print("PASS:", len(RESULTS))
print("FAIL: 0")
print("RECOVERY:", recovered["disposition"])
print("RETRY:", retry["disposition"])
print("DECISION:", report["decision"])
print("REPORT:", REPORT)
print("APPLICATION SOURCE PATCHES: NONE")
print("PRODUCTION ACTIVATION: NO-GO")
print("=" * 72)

'@ | & ".\.venv\Scripts\python.exe" -B -u -
    if ($LASTEXITCODE -ne 0) { throw "D3-E2-R2 qualification failed." }
}

& {
    $ErrorActionPreference = "Stop"
    Set-Location "C:\Users\HP\Documents\LinkCraftor"
    $Python = Join-Path (Get-Location).Path ".venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Python virtual environment missing." }
    Write-Host "H2-A interrupted persistence"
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
    "LC_PART3_H2_D3_E2R_"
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

previous = json.loads((EVIDENCE / "LC_PART3_BATCH_H1_CONSOLIDATED_20261216_000757_452254.json").read_text(encoding="utf-8-sig"))
require(previous["decision"] == "COMPONENT_CERTIFICATION_EVIDENCE_CONSOLIDATED", "H1 evidence invalid")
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

'@ | & $Python -B -u -
    if ($LASTEXITCODE -ne 0) { throw "H2-A interrupted persistence failed." }
    Write-Host "H2-B governed versions and durability"
@'
import copy
import json
import hashlib
import tempfile
import shutil
import subprocess
import sys
import traceback

from pathlib import Path
from datetime import datetime
from unittest.mock import patch

from backend.server.stores import (
    source_lifecycle_control as lifecycle,
    persisted_uucd_source_governance_v1 as governance,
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
    "LC_PART3_H2_D4_E3_E4R_"
    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    + ".json"
)

RESULTS = []

def require(condition, message):
    if not condition:
        raise AssertionError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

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

def run_case(name, operation):
    print("\n" + "=" * 72)
    print(name)
    print("=" * 72)

    try:
        observations = operation()

        RESULTS.append({
            "case": name,
            "status": "PASS",
            "observations": observations,
        })

        print("[PASS]", name)

    except Exception as exc:

        RESULTS.append({
            "case": name,
            "status": "FAIL",
            "error_type": type(exc).__name__,
            "error": str(exc),
            "traceback": traceback.format_exc(),
        })

        print("[FAIL]", name)
        traceback.print_exc()

print("=" * 72)
print("D4-E3-E4-R")
print("GOVERNED VERSION AND RECOVERY QUALIFICATION")
print("=" * 72)

previous = json.loads((EVIDENCE / "LC_PART3_BATCH_H1_CONSOLIDATED_20261216_000757_452254.json").read_text(encoding="utf-8-sig"))
require(previous["decision"] == "COMPONENT_CERTIFICATION_EVIDENCE_CONSOLIDATED", "H1 evidence invalid")
hashes = previous["source_fingerprints"]


for filename, digest in hashes.items():
    require(
        sha(Path(filename)) == digest,
        "Qualified source changed: " + filename,
    )

print("[PASS] Qualified application baseline preserved")

before = snapshot()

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

engine.validate_universal_handoff_envelope_v1(envelope)

workspace = envelope["uucd_record"]["workspace_id"]

require(
    workspace.startswith("ws_part3_"),
    "Non-test workspace rejected",
)

def setup(root):

    require(
        not root.is_relative_to(ROOT),
        "Fixture overlaps operational project",
    )

    server = root / "backend/server"
    server.mkdir(parents=True)

    shutil.copy2(
        ROOT / "backend/server/main.py",
        server / "main.py",
    )

    registry_root = (
        server / "data/source_lifecycle_controls"
    )

    (registry_root / workspace).mkdir(
        parents=True
    )

    return registry_root

def persist(root, payload=None):

    if payload is None:
        payload = envelope

    with lifecycle.lifecycle_transaction_lock(workspace):

        return persistence.persist_version_aware_envelope_v1(
            copy.deepcopy(payload),
            project_root=root,
        )

def verify_physical(root, expected):

    result = manager.reconcile_workspace_physical_bodies_v1(
        workspace_id=workspace,
        project_root=root,
    )

    require(
        result["status"]
        == "PHYSICAL_RECONCILIATION_PASS"
        and result["document_count"] == expected
        and result["physical_body_count"] == expected
        and not result["findings"],
        "Physical corpus reconciliation failed",
    )

    return result

# =====================================================
# D4 - NATIVE GOVERNED VERSION REGISTRATION
# =====================================================

def test_registry():

    with tempfile.TemporaryDirectory(
        prefix="lc_d4r_registry_"
    ) as temporary:

        safe = Path(temporary).resolve()
        registry_root = setup(safe)

        with patch.object(
            lifecycle,
            "LIFECYCLE_CONTROL_DIR",
            registry_root,
        ):

            registry_path = (
                lifecycle.lifecycle_control_path(
                    workspace
                ).absolute()
            )

            require(
                registry_path.is_relative_to(safe),
                "Registry escaped isolated environment",
            )

            first = persist(safe)

            record = first["persisted_uucd_record"]

            governance.govern_persisted_uucd_source_v1(
                record,
                authorized_by="system",
            )

            require(
                registry_path.is_file(),
                "Governed registry not persisted",
            )

            _, registry = (
                lifecycle._load_validated_lifecycle_registry_v1(
                    workspace_id=workspace
                )
            )

            source_type = record["source_type"]
            source_id = record["source_id"]

            key = lifecycle._source_key(
                source_type, source_id
            )

            source = registry["sources"][key]

            require(
                source["authorization_status"]
                == "AUTHORIZED"
                and source["workspace_authorized"] is True,
                "Native source authorization incomplete",
            )

            initial = lifecycle.resolve_source_version_v1(
                source,
                document_id=record["document_id"],
                content_hash=record["content_hash"],
            )

            require(
                initial["matched"] is True
                and initial["version_role"] == "CURRENT",
                "Initial governed version unresolved",
            )

            print("[PASS] Governed source authorized")
            print("[PASS] Initial durable version aligned")

            # Test the native authorized version retry.

            registry_bytes = registry_path.read_bytes()

            repeat = lifecycle.update_source_version(
                workspace_id=workspace,
                source_type=source_type,
                source_id=source_id,
                document_ids=[record["document_id"]],
                content_hash=record["content_hash"],
                reason="Isolated authorized retry",
            )

            require(
                repeat["version_action"] == "REUSED"
                and repeat["version_role"] == "CURRENT"
                and registry_path.read_bytes()
                    == registry_bytes,
                "Authorized current-version retry differs",
            )

            print("[PASS] Authorized version retry is idempotent")

            verify_physical(safe, 1)

            # Build a changed-content package using the
            # same native source transformer.

            packages = fixture["synthetic_packages"]

            package_name = (
                "WUC"
                if source_type == "website"
                else "UDUC"
            )

            package = copy.deepcopy(
                packages[package_name]
            )

            require(
                isinstance(package.get("content_body"), str),
                "Native source body field unavailable",
            )

            body = (
                package["content_body"]
                + "\n\nIsolated version transition evidence."
            )

            package["content_body"] = body

            digest = hashlib.sha256(
                body.encode("utf-8")
            ).hexdigest()

            for field, value in (
                ("content_hash", digest),
                ("body_length", len(body)),
                ("body_word_count", len(body.split())),
            ):
                if field in package:
                    package[field] = value

            builder = (
                engine.build_transient_uucd_from_wuc_v1
                if source_type == "website"
                else engine.build_transient_uucd_from_uduc_v1
            )

            changed = builder(package)

            engine.validate_universal_handoff_envelope_v1(
                changed
            )

            changed_record = changed["uucd_record"]

            require(
                changed_record["source_id"] == source_id
                and changed_record["workspace_id"] == workspace
                and changed_record["content_hash"]
                    != record["content_hash"],
                "Changed-content fixture identity mismatch",
            )

            second = persist(safe, changed)

            updated = second["persisted_uucd_record"]

            require(
                updated["document_id"]
                != record["document_id"],
                "Changed content reused previous identity",
            )

            governance.govern_persisted_uucd_source_v1(
                updated,
                authorized_by="system",
            )

            _, registry = (
                lifecycle._load_validated_lifecycle_registry_v1(
                    workspace_id=workspace
                )
            )

            source = registry["sources"][key]

            old = lifecycle.resolve_source_version_v1(
                source,
                document_id=record["document_id"],
                content_hash=record["content_hash"],
            )

            new = lifecycle.resolve_source_version_v1(
                source,
                document_id=updated["document_id"],
                content_hash=updated["content_hash"],
            )

            require(
                old["version_role"] == "HISTORICAL"
                and new["version_role"] == "CURRENT",
                "Durable version transition failed",
            )

            print("[PASS] Physical current-to-historical transition")

            stable_registry = registry_path.read_bytes()

            historical = lifecycle.update_source_version(
                workspace_id=workspace,
                source_type=source_type,
                source_id=source_id,
                document_ids=[record["document_id"]],
                content_hash=record["content_hash"],
                reason="Isolated historical retry",
            )

            require(
                historical["version_action"] == "REUSED"
                and historical["version_role"] == "HISTORICAL"
                and registry_path.read_bytes()
                    == stable_registry,
                "Historical retry changed registry",
            )

            print("[PASS] Historical retry preserves current version")

            verify_physical(safe, 2)

            return {
                "current_versions": 1,
                "historical_versions": 1,
                "physical_documents": 2,
                "physical_bodies": 2,
                "source_authorized": True,
            }

# =====================================================
# E3 - POST-PUBLICATION VERIFICATION FAILURE
# =====================================================

class InjectedFailure(RuntimeError):
    pass

def test_post_publication():

    with tempfile.TemporaryDirectory(
        prefix="lc_e3r_"
    ) as temporary:

        safe = Path(temporary).resolve()
        registry_root = setup(safe)

        with patch.object(
            lifecycle,
            "LIFECYCLE_CONTROL_DIR",
            registry_root,
        ):

            with lifecycle.lifecycle_transaction_lock(
                workspace
            ):
                prepared = (
                    engine.prepare_version_aware_uucd_envelope_v1(
                        copy.deepcopy(envelope),
                        project_root=safe,
                    )
                )

            record = prepared["envelope"]["uucd_record"]

            document = safe / record["content_ref"]
            body = safe / record["body_ref"]

            require(
                document.resolve().is_relative_to(safe)
                and body.resolve().is_relative_to(safe),
                "Unsafe fixture destination",
            )

            calls = []

            def interrupt(*args, **kwargs):

                require(
                    document.is_file()
                    and body.is_file(),
                    "Publication boundary not reached",
                )

                calls.append(True)

                raise InjectedFailure(
                    "Post-publication verification interruption"
                )

            with patch.object(
                persistence,
                "_verify_persisted_record",
                side_effect=interrupt,
            ):
                try:
                    persist(safe)
                except InjectedFailure:
                    pass
                else:
                    raise AssertionError(
                        "Expected interruption not reached"
                    )

            require(
                calls == [True],
                "Verification interruption not exercised",
            )

            body_bytes = body.read_bytes()

            document_bytes = (
                document.read_bytes()
                if document.is_file()
                else None
            )

            recovered = persist(safe)

            require(
                recovered["status"]
                == "VERSION_AWARE_PERSISTENCE_COMPLETE",
                "Post-publication retry failed",
            )

            require(
                body.read_bytes() == body_bytes,
                "Recovery modified verified body",
            )

            if document_bytes is not None:

                require(
                    document.read_bytes() == document_bytes,
                    "Recovery replaced existing valid document",
                )

            verify_physical(safe, 1)

            return {
                "recovery_disposition":
                    recovered["disposition"],
                "physical_findings": 0,
            }

# =====================================================
# E4 - ABRUPT PROCESS TERMINATION
# =====================================================

def test_termination():

    with tempfile.TemporaryDirectory(
        prefix="lc_e4r_"
    ) as temporary:

        safe = Path(temporary).resolve()
        registry_root = setup(safe)

        (safe / "fixture.json").write_text(
            json.dumps(envelope),
            encoding="utf-8",
        )

        child_code = """
import os
import sys
import json

from pathlib import Path

from backend.server.stores import source_lifecycle_control as lifecycle

from backend.server.universal_unified_content_document import uucd_persistence_v1 as persistence

root = Path(sys.argv[1]).resolve()

lifecycle.LIFECYCLE_CONTROL_DIR = (
    root / "backend/server/data/source_lifecycle_controls"
)

envelope = json.loads(
    (root / "fixture.json").read_text(encoding="utf-8")
)

workspace = envelope["uucd_record"]["workspace_id"]

def terminate(*args, **kwargs):
    os._exit(73)

persistence.persist_finalized_uucd_v1 = terminate

with lifecycle.lifecycle_transaction_lock(workspace):
    persistence.persist_version_aware_envelope_v1(
        envelope,
        project_root=root,
    )
"""

        child = subprocess.run(
            [
                sys.executable,
                "-B",
                "-u",
                "-c",
                child_code,
                str(safe),
            ],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=120,
        )

        require(
            child.returncode == 73,
            "Termination boundary not reached:\n"
            + child.stdout + "\n" + child.stderr,
        )

        print("[PASS] Child process terminated at intended boundary")

        bodies = list(
            (
                safe
                / "backend/server/data/universal_article_body_store"
                / workspace
                / "bodies"
            ).glob("*.txt")
        )

        require(
            len(bodies) == 1,
            "Terminated process body evidence differs",
        )

        body_bytes = bodies[0].read_bytes()

        with patch.object(
            lifecycle,
            "LIFECYCLE_CONTROL_DIR",
            registry_root,
        ):

            recovered = persist(safe)

            require(
                recovered["disposition"]
                == "RECOVERED_VERIFIED_BODY",
                "Terminated transaction recovery failed",
            )

            require(
                bodies[0].read_bytes() == body_bytes,
                "Recovery modified verified body",
            )

            retry = persist(safe)

            require(
                retry["disposition"] == "REUSED_VERIFIED",
                "Termination retry not idempotent",
            )

            verify_physical(safe, 1)

            return {
                "child_exit_code": child.returncode,
                "recovery_disposition":
                    recovered["disposition"],
                "retry_disposition":
                    retry["disposition"],
                "physical_findings": 0,
            }

# =====================================================
# EXECUTE ALL INDEPENDENT TESTS
# =====================================================

run_case(
    "D4 - GOVERNED DURABLE VERSION TRANSITIONS",
    test_registry,
)

run_case(
    "E3 - POST-PUBLICATION RECOVERY",
    test_post_publication,
)

run_case(
    "E4 - ABRUPT PROCESS TERMINATION RECOVERY",
    test_termination,
)

require(
    snapshot() == before,
    "Operational storage changed",
)

print("[PASS] Operational storage preserved")

for filename, digest in hashes.items():

    require(
        sha(Path(filename)) == digest,
        "Application source changed",
    )

print("[PASS] Application fingerprints preserved")

failures = [
    item for item in RESULTS
    if item["status"] == "FAIL"
]

decision = (
    "DURABLE_VERSION_AND_RECOVERY_PASS"
    if not failures
    else "TARGETED_RECONCILIATION_REQUIRED"
)

report = {
    "part": "PART3_UUCD_CONVERGENCE",
    "correction": "D4-E3-E4-R",
    "decision": decision,
    "results": RESULTS,
    "source_fingerprints": hashes,
    "live_storage_modified": False,
    "application_source_modified": False,
    "runtime_integration_performed": False,
    "power_loss_recovery_certified": False,
    "production_activation_authorized": False,
}

with REPORT.open("x", encoding="utf-8") as handle:
    json.dump(report, handle, indent=2)

print("\n" + "=" * 72)
print("FINAL INDEPENDENT TEST RESULTS")
print("=" * 72)

for item in RESULTS:
    print(
        "[" + item["status"] + "]",
        item["case"],
    )

print("PASS:", len(RESULTS) - len(failures))
print("FAIL:", len(failures))
print("DECISION:", decision)
print("REPORT:", REPORT)
print("APPLICATION SOURCE PATCHES: NONE")
print("PRODUCTION ACTIVATION: NO-GO")
print("=" * 72)

if failures:
    sys.exit(1)

'@ | & $Python -B -u -
    if ($LASTEXITCODE -ne 0) { throw "H2-B governed versions and durability failed." }
    Write-Host "H2-C upload journal recovery"
@'
import ast
import json
import hashlib
import shutil
import tempfile
import subprocess
import sys
import os

from pathlib import Path
from datetime import datetime
from unittest.mock import Mock

ROOT = Path.cwd().resolve()
EVIDENCE = ROOT / "qualification_evidence/part3"

stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

def require(condition, message):
    if not condition:
        raise AssertionError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

previous = json.loads((EVIDENCE / "LC_PART3_BATCH_H1_CONSOLIDATED_20261216_000757_452254.json").read_text(encoding="utf-8-sig"))
require(previous["decision"] == "COMPONENT_CERTIFICATION_EVIDENCE_CONSOLIDATED", "H1 evidence invalid")
hashes = previous["source_fingerprints"]
for filename, digest in hashes.items():
    require(sha(Path(filename).read_bytes()) == digest, "Source changed: " + filename)
def snapshot():
    data = ROOT / "backend/server/data"

    return {
        p.relative_to(data).as_posix(): (
            p.stat().st_size,
            p.stat().st_mtime_ns,
        )
        for folder in (
            "docs",
            "uploaded_document_unified_content",
            "universal_unified_content_documents",
            "universal_article_body_store",
            "source_lifecycle_controls",
        )
        for p in (data / folder).rglob("*")
        if p.is_file()
        and not p.name.endswith(".lock")
    }

before = snapshot()

child = r"""
import json
import os

from pathlib import Path
from io import BytesIO
from unittest.mock import patch
from starlette.datastructures import UploadFile

from backend.server.routes import files as routes

from backend.server.pipelines.upload_document import (
    upload_recovery_executor as executor,
    upload_recovery_journal_store as journal,
)

from backend.server.stores import (
    source_lifecycle_control as lifecycle,
)

from backend.server.universal_unified_content_document import (
    uucd_persistence_v1 as persistence,
)

from backend.server.universal_article_body_store import (
    body_store_manager_v1 as manager,
)

ROOT = Path.cwd().resolve()
DATA = ROOT / "backend/server/data"

def require(condition, message):
    if not condition:
        raise AssertionError(message)

require(
    Path(lifecycle.LIFECYCLE_CONTROL_DIR).resolve()
    == DATA / "source_lifecycle_controls",
    "Recovery registry is not isolated",
)

require(
    os.environ.get("LINKCRAFTOR_PROTECTED_UPLOAD_V1")
    != "enabled-after-certification",
    "Protected production upload must remain inactive",
)

workspace = "ws_part3_recovery_final"

raw = (
    b"LinkCraftor corpus recovery qualification. "
    b"Verified recovery must preserve source identity, "
    b"physical content and lifecycle authorization."
)

with patch.object(
    routes,
    "DOCS_DIR",
    DATA / "docs",
):

    metadata = routes._store_and_index(
        workspace,
        UploadFile(
            filename="fixture.txt",
            file=BytesIO(raw),
        ),
        raw,
        preview_html="",
        preview_text=raw.decode("utf-8"),
    )

document_id = metadata["doc_id"]
stored_name = metadata["stored_name"]

source = DATA / "docs" / workspace / stored_name

require(source.is_file(), "Native upload source missing")

normalized = executor.normalize_uploaded_document_v1(
    executor.extract_upload_document_v1(source)
)

digest = executor.canonical_upload_content_hash(
    normalized.text
)

identity = {
    "project_root": ROOT,
    "workspace_id": workspace,
    "content_hash": digest,
}

created = journal.create_upload_recovery_journal(
    **identity,
    document_id=document_id,
    stored_name=stored_name,
)

arguments = {
    **identity,
    "transaction_id": created["transaction_id"],
}

native = persistence.complete_verified_uucd_corpus_v1
calls = []

def observed(**kwargs):

    result = native(**kwargs)
    calls.append(result)

    return result

with patch.object(
    persistence,
    "complete_verified_uucd_corpus_v1",
    side_effect=observed,
):

    first = executor.recover_upload_governance_v1(
        **arguments
    )

    require(
        first["ok"] is True
        and first["governance_verified"] is True
        and first["final_state"] == "CONVERGENCE_COMPLETED"
        and len(calls) == 1,
        "Recovery did not automatically complete corpus",
    )

    print("[PASS] Native recovery invokes corpus completion")

    manifest = calls[0]["manifest"]

    require(
        manifest["source_record_count"] == 1
        and manifest["unique_body_count"] == 1
        and manifest["eligible_source_count"] == 1,
        "Recovered corpus population differs",
    )

    second = executor.recover_upload_governance_v1(
        **arguments
    )

    require(
        second["ok"] is True
        and second["canonical_uucd_document_id"]
            == first["canonical_uucd_document_id"]
        and len(calls) == 2
        and calls[0]["manifest_sha256"]
            == calls[1]["manifest_sha256"],
        "Repeated recovery changed canonical identity",
    )

    print("[PASS] Recovery retry preserves corpus identity")

physical = manager.reconcile_workspace_physical_bodies_v1(
    workspace_id=workspace,
    project_root=ROOT,
)

require(
    physical["status"] == "PHYSICAL_RECONCILIATION_PASS"
    and physical["document_count"] == 1
    and physical["physical_body_count"] == 1
    and not physical["findings"],
    "Recovered physical corpus inconsistent",
)

print("[PASS] Recovered corpus contains no physical findings")

(ROOT / "recovery_result.json").write_text(
    json.dumps({
        "recovery_invocation_verified": True,
        "retry_verified": True,
        "physical_findings": 0,
        "manifest_sha256": calls[0]["manifest_sha256"],
        "final_state": first["final_state"],
    }, indent=2),
    encoding="utf-8",
)
"""

compile(child, "<recovery_qualification>", "exec")

with tempfile.TemporaryDirectory(
    prefix="lc_357_final_"
) as temporary:

    safe = Path(temporary).resolve()

    require(
        not safe.is_relative_to(ROOT),
        "Test project overlaps operational project",
    )

    shutil.copytree(
        ROOT / "backend",
        safe / "backend",
        ignore=shutil.ignore_patterns(
            "data",
            "__pycache__",
            ".git",
            "*.pyc",
            "*.tmp",
            "*.backup_*",
        ),
    )

    (safe / "backend/server/data").mkdir(
        parents=True,
        exist_ok=True,
    )

    script = safe / "qualify_recovery.py"

    script.write_text(child, encoding="utf-8")

    process = subprocess.run(
        [sys.executable, "-B", "-u", str(script)],
        cwd=str(safe),
        timeout=300,
    )

    require(
        process.returncode == 0,
        "Native recovery qualification failed",
    )

    recovery = json.loads(
        (safe / "recovery_result.json")
        .read_text(encoding="utf-8")
    )

require(
    snapshot() == before,
    "Operational storage changed",
)

print("[PASS] Operational storage preserved")

for filename, digest in hashes.items():
    require(
        sha(Path(filename).read_bytes()) == digest,
        "Qualified source changed",
    )

report = {"batch":"H2", "decision":"POST_ISOLATION_UPLOAD_RECOVERY_PASS", "recovery":recovery, "source_fingerprints":hashes, "application_source_modified":False, "runtime_jobs_submitted":False, "production_activation_authorized":False}
report_path = EVIDENCE / ("LC_PART3_H2_UPLOAD_RECOVERY_" + stamp + ".json")
with report_path.open("x", encoding="utf-8") as handle:
    json.dump(report, handle, indent=2)
print("DECISION:", report["decision"])
print("REPORT:", report_path)

'@ | & $Python -B -u -
    if ($LASTEXITCODE -ne 0) { throw "H2-C upload journal recovery failed." }
    Write-Host "H2 targeted regression: PASS | Production activation: NO-GO"
}

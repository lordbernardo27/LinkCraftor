$ErrorActionPreference = "Stop"
Set-Location "C:\Users\HP\Documents\LinkCraftor"
@'
import json
import hashlib
from pathlib import Path
from datetime import datetime
from collections import Counter
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

from backend.server.runtime import (
    uucd_runtime_handoff_v1 as handoff,
)

ROOT = Path.cwd().resolve()
EVIDENCE = ROOT / "qualification_evidence/part3"
DATA = ROOT / "backend/server/data"

RESULTS = []

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(condition, message):
    if not condition:
        raise AssertionError(message)

def check(label, condition):

    status = "PASS" if condition else "FAIL"

    RESULTS.append({
        "label": label,
        "status": status,
    })

    print(f"[{status}] {label}")

def snapshot():

    return {
        path.relative_to(DATA).as_posix(): (
            path.stat().st_size,
            path.stat().st_mtime_ns,
        )
        for path in DATA.rglob("*")
        if path.is_file()
        and not path.name.endswith(".lock")
    }

print("=" * 72)
print("PART 3 - BATCH G2-R1")
print("SUBMISSION OWNERSHIP AND DUPLICATE JOB QUALIFICATION")
print("=" * 72)

baseline = json.loads(
    (
        EVIDENCE
        / "LC_PART3_G1R3_HANDOFF_20261215_235001_994863.json"
    ).read_text(encoding="utf-8-sig")
)

require(
    baseline["decision"]
    == "NATIVE_HANDOFF_PAYLOADS_QUALIFIED",
    "Native handoff qualification missing",
)

require(
    baseline["summary"].get("FAIL", 0) == 0,
    "Previous handoff findings remain unresolved",
)

HASHES = baseline["source_fingerprints"]

for filename, expected in HASHES.items():

    require(
        sha(Path(filename)) == expected,
        "Qualified source changed: " + filename,
    )

check("Qualified handoff baseline preserved", True)

before = snapshot()

required_fields = set(
    handoff.REQUIRED_UNIVERSAL_JOB_FIELDS
)

registration = {
    "job_type": handoff.UUCD_RUNTIME_JOB_TYPE,
}

def reject(label, function, expected_exception):

    try:
        function()

    except expected_exception:
        check(label, True)

    except Exception as exc:
        check(
            label + " | Unexpected exception: "
            + type(exc).__name__ + ": " + str(exc),
            False,
        )

    else:
        check(label + " | Incorrectly accepted", False)

for workspace, population in (
    baseline["workspace_populations"].items()
):

    samples = population["samples"]

    require(
        set(samples) == {"website", "uploaded_document"},
        "Both source types must be represented",
    )

    for source_type, sample in samples.items():

        print("\nSOURCE TYPE:", source_type)

        record = deepcopy(sample["record"])
        payload = deepcopy(sample["payload"])
        key = sample["idempotency_key"]

        inventory = {}

        job_id = "part3_g2_" + source_type

        canonical = {
            name: None for name in required_fields
        }

        canonical.update({
            "job_id": job_id,
            "workspace_id": workspace,
            "job_type": handoff.UUCD_RUNTIME_JOB_TYPE,
            "payload_reference": record["content_ref"],
            "idempotency_key": key,
            "stage": "lifecycle_eligibility",
            "pipeline": handoff.UUCD_RUNTIME_PIPELINE,
        })

        metadata = {
            "universal_runtime_submission": {
                "canonical_job": deepcopy(canonical),
            },
        }

        def make_job(
            identity=job_id,
            workspace_id=workspace,
            job_type=handoff.UUCD_RUNTIME_JOB_TYPE,
            job_metadata=None,
        ):

            return SimpleNamespace(
                job_id=identity,
                workspace_id=workspace_id,
                job_type=job_type,
                status="queued",
                priority=30,
                payload=deepcopy(payload),
                metadata=deepcopy(
                    metadata
                    if job_metadata is None
                    else job_metadata
                ),
                assigned_worker_id=None,
            )

        def simulated_gateway(**kwargs):

            require(
                kwargs["workspace_id"] == workspace,
                "Submission workspace mismatch",
            )

            require(
                kwargs["job_type"]
                == handoff.UUCD_RUNTIME_JOB_TYPE,
                "Submission job type mismatch",
            )

            require(
                kwargs["payload"] == payload,
                "Submission payload mismatch",
            )

            require(
                kwargs["idempotency_key"] == key,
                "Submission idempotency key mismatch",
            )

            require(
                kwargs["payload_reference"]
                == record["content_ref"],
                "Submission content reference mismatch",
            )

            require(
                kwargs["stage"] == "lifecycle_eligibility",
                "Submission stage mismatch",
            )

            require(
                kwargs["enqueue"] is True,
                "Canonical queue request missing",
            )

            require(
                kwargs["metadata"]["body_content_in_job"]
                is False,
                "Article body incorrectly included",
            )

            require(
                not inventory,
                "Duplicate gateway submission attempted",
            )

            inventory[job_id] = make_job()

            return {
                **deepcopy(canonical),
                "orchestration": {
                    "job_id": job_id,
                    "workspace_id": workspace,
                    "job_type": handoff.UUCD_RUNTIME_JOB_TYPE,
                    "status": "queued",
                    "priority": 30,
                },
            }

        def execute():

            return (
                handoff.handoff_persisted_uucd_to_runtime_v1(
                    deepcopy(record),
                    runtime_registration=registration,
                )
            )

        prefix = source_type + " | "

        with patch.object(
            handoff,
            "load_orchestration_jobs",
            side_effect=lambda: inventory,
        ), patch.object(
            handoff,
            "submit_universal_job",
            side_effect=simulated_gateway,
        ) as gateway:

            first = execute()

            check(
                prefix + "Centralized submission called once",
                gateway.call_count == 1,
            )

            check(
                prefix + "First handoff queued",
                first["handoff_status"] == "QUEUED",
            )

            check(
                prefix + "Canonical job identity preserved",
                first["job_id"] == job_id
                and first["orchestration_job"]["job_id"]
                    == job_id,
            )

            check(
                prefix + "Handoff certificate generated",
                first["handoff_certificate"]["certificate_status"]
                    == "CERTIFIED"
                and first["handoff_certificate"]["document_id"]
                    == record["document_id"]
                and first["handoff_certificate"]["idempotency_key"]
                    == key,
            )

            # ------------------------------------------
            # Repeated handoff
            # ------------------------------------------

            repeated = execute()

            check(
                prefix + "Repeated handoff reuses existing job",
                repeated["handoff_status"] == "IDEMPOTENT_REUSE"
                and repeated["job_id"] == first["job_id"],
            )

            check(
                prefix + "No duplicate submission",
                gateway.call_count == 1
                and len(inventory) == 1
                and repeated["new_universal_job_created"]
                    is False
                and repeated["new_orchestration_job_created"]
                    is False,
            )

            check(
                prefix + "Canonical metadata preserved on retry",
                repeated["canonical_universal_job"]
                    == first["canonical_universal_job"],
            )

            # ------------------------------------------
            # Foreign workspace and job type isolation
            # ------------------------------------------

            inventory["foreign_workspace"] = make_job(
                identity="foreign_workspace",
                workspace_id="ws_part3_foreign",
            )

            inventory["foreign_job_type"] = make_job(
                identity="foreign_job_type",
                job_type="unrelated_test_job",
            )

            isolated = execute()

            check(
                prefix + "Unrelated jobs excluded from reuse",
                isolated["job_id"] == job_id
                and gateway.call_count == 1,
            )

            del inventory["foreign_workspace"]
            del inventory["foreign_job_type"]

            # ------------------------------------------
            # Duplicate identity conflict
            # ------------------------------------------

            inventory["conflicting_job"] = make_job(
                identity="conflicting_job",
            )

            reject(
                prefix + "Multiple matching jobs rejected",
                execute,
                handoff.UUCDRuntimeHandoffPersistenceError,
            )

            del inventory["conflicting_job"]

            check(
                prefix + "Conflict does not submit another job",
                gateway.call_count == 1,
            )

            # ------------------------------------------
            # Missing canonical submission metadata
            # ------------------------------------------

            inventory[job_id] = make_job(
                job_metadata={
                    "idempotency_key": key,
                },
            )

            reject(
                prefix + "Missing canonical metadata rejected",
                execute,
                handoff.UUCDRuntimeHandoffPersistenceError,
            )

            # ------------------------------------------
            # Conflicting canonical job identity
            # ------------------------------------------

            malformed = deepcopy(metadata)

            malformed[
                "universal_runtime_submission"
            ]["canonical_job"]["job_id"] = "incorrect_job_id"

            inventory[job_id] = make_job(
                job_metadata=malformed,
            )

            reject(
                prefix + "Conflicting canonical job ID rejected",
                execute,
                handoff.UUCDRuntimeHandoffPersistenceError,
            )

            # ------------------------------------------
            # Conflicting canonical idempotency identity
            # ------------------------------------------

            malformed = deepcopy(metadata)

            malformed["idempotency_key"] = key

            malformed[
                "universal_runtime_submission"
            ]["canonical_job"]["idempotency_key"] = (
                "incorrect_idempotency_key"
            )

            inventory[job_id] = make_job(
                job_metadata=malformed,
            )

            reject(
                prefix + "Conflicting idempotency identity rejected",
                execute,
                handoff.UUCDRuntimeHandoffPersistenceError,
            )

            inventory[job_id] = make_job()

            check(
                prefix + "Invalid retries produced no submission",
                gateway.call_count == 1,
            )

            final = execute()

            check(
                prefix + "Valid retry remains reusable",
                final["job_id"] == job_id
                and final["handoff_status"] == "IDEMPOTENT_REUSE",
            )

# =====================================================
# PRESERVATION
# =====================================================

require(
    snapshot() == before,
    "Operational storage changed",
)

check("Operational storage preserved", True)

for filename, expected in HASHES.items():

    require(
        sha(Path(filename)) == expected,
        "Application source changed: " + filename,
    )

check("Qualified application fingerprints preserved", True)

counts = Counter(
    item["status"] for item in RESULTS
)

decision = (
    "NATIVE_HANDOFF_COMPONENT_FUNCTIONAL_PASS"
    if counts["FAIL"] == 0
    else "HANDOFF_COMPONENT_FINDINGS_REQUIRE_CORRECTION"
)

report = {
    "part": "PART3_UUCD_CONVERGENCE",
    "batch": "G2-R1",
    "sections": ["3.11.4", "3.11.5", "3.11.6"],
    "decision": decision,
    "summary": dict(counts),
    "results": RESULTS,
    "source_fingerprints": HASHES,
    "source_types_tested": [
        "website",
        "uploaded_document",
    ],
    "native_handoff_executed": True,
    "native_existing_job_lookup_executed": True,
    "submission_gateway_simulated": True,
    "orchestration_inventory_simulated": True,
    "physical_queue_persistence_tested": False,
    "concurrent_submission_tested": False,
    "runtime_jobs_submitted": False,
    "worker_execution_invoked": False,
    "application_source_modified": False,
    "production_activation_authorized": False,
}

report_path = EVIDENCE / (
    "LC_PART3_BATCH_G2R1_HANDOFF_"
    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    + ".json"
)

with report_path.open("x", encoding="utf-8") as handle:
    json.dump(report, handle, indent=2)

print("\n" + "=" * 72)
print("BATCH G2-R1 QUALIFICATION RESULTS")
print("=" * 72)
print("PASS:", counts["PASS"])
print("FAIL:", counts["FAIL"])
print("DECISION:", decision)
print("REPORT:", report_path)
print("OPERATIONAL JOB SUBMISSIONS: NONE")
print("APPLICATION SOURCE PATCHES: NONE")
print("PRODUCTION ACTIVATION: NO-GO")
print("=" * 72)

if counts["FAIL"]:
    raise SystemExit(1)

'@ | & ".\.venv\Scripts\python.exe" -B -u -
if ($LASTEXITCODE -ne 0) { throw "G2-R1 qualification failed." }

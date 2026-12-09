& {
    $ErrorActionPreference = "Stop"
    $Test = @'
import hashlib
import importlib
import os
import sys
import tempfile

from pathlib import Path
from dataclasses import replace
from copy import deepcopy
from uuid import uuid4

ROOT = Path.cwd().resolve()
BASE = ROOT / "backend/server"

sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

EXPECTED = {
    "pipelines/connect_domain/website_knowledge_pipeline/runtime_registration.py":
        "8c76cdc6440f3cf2649cffa37f395ddf7ab1e6ec44921d74cce9c0d74ff99b99",

    "runtime/universal_runtime_registration.py":
        "1d0d15aa3c18679777f65afac45d4ff51bcc303a56c51fe11d2d306549954094",

    "runtime/canonical_job_lifecycle_bridge_v1.py":
        "f5d0cbceeddd8318c69216ff519db6b3480f317ed486e6b5bc9cbef69213426e",

    "coordination/runtime_integration/runtime_execution_gateway.py":
        "792a5d6ad3824fc99a7b1ff1939dd2460a442e7a5eea401d791457f7ecdb6548",

    "runtime/universal_job_submission.py":
        "2a2ddff90d2ecdbb866671f66ec0297200fc30af54b2747ab3ebc49db048480a",

    "workers/website_raw_html_acquisition_orchestrator.py":
        "9940d486a39d53f6430b1f99e2eea08316ebcd0a6e411bea71f4d74d32ceff5d",

    "pipelines/connect_domain/website_knowledge_pipeline/site_sources_inventory_handoff.py":
        "a324c57693f4230352eaa90a1b74ee15332add278b2db1cdaf2121cca509ea79",
}

PASSED = []
originals = {}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def check(identifier, description, condition):

    require(
        condition,
        identifier + ": " + description,
    )

    PASSED.append(identifier)
    print("[PASS]", identifier, "-", description)

print("=" * 72)
print("LINKCRAFTOR - PHASE 11 V2.0")
print("11.6.5F.8 - CORRECTED FUNCTIONAL CONNECTION GATE")
print("CURRENT POSITION: WE ARE HERE")
print("=" * 72)

# ======================================================
# A. Protect previously certified implementations.
# ======================================================

for relative, expected in EXPECTED.items():

    path = BASE / relative
    data = path.read_bytes()

    require(
        digest(data) == expected,
        "Unexpected implementation revision: "
        + relative
        + "\nActual: " + digest(data),
    )

    originals[path] = data

check(
    "S01",
    "Seven implementation revisions verified",
    True,
)

# ======================================================
# B. Isolate filesystem operations.
# ======================================================

temporary = tempfile.TemporaryDirectory(
    prefix="linkcraftor_f8_corrected_"
)

SANDBOX = Path(temporary.name).resolve()
original_cwd = Path.cwd()

def require_test_path(value):

    if isinstance(value, int):

        raise PermissionError(
            "Unexpected writable descriptor"
        )

    path = Path(os.fsdecode(value)).resolve()

    if path != SANDBOX and SANDBOX not in path.parents:

        raise PermissionError(
            "TEST_WRITE_BOUNDARY: " + str(path)
        )

def audit(event, arguments):

    if event == "open":

        path, mode, flags = arguments

        writing = (
            isinstance(mode, str)
            and any(x in mode for x in "wax+")
        )

        if isinstance(flags, int):

            writing = writing or bool(
                flags & (
                    os.O_WRONLY
                    | os.O_RDWR
                    | os.O_CREAT
                    | os.O_TRUNC
                    | os.O_APPEND
                )
            )

        if writing:
            require_test_path(path)

    elif event in {
        "os.remove",
        "os.mkdir",
        "os.rmdir",
        "os.chmod",
        "os.truncate",
        "os.utime",
    }:

        require_test_path(arguments[0])

    elif event in {"os.rename", "os.replace"}:

        require_test_path(arguments[0])
        require_test_path(arguments[1])

    elif event in {
        "os.link",
        "os.symlink",
        "socket.connect",
        "subprocess.Popen",
        "os.system",
    }:

        raise PermissionError(
            "TEST_OPERATION_BOUNDARY: " + event
        )

sys.addaudithook(audit)

try:

    os.chdir(SANDBOX)

    WK = importlib.import_module(
        "backend.server.pipelines.connect_domain."
        "website_knowledge_pipeline.runtime_registration"
    )

    RT = importlib.import_module(
        "backend.server.runtime."
        "universal_runtime_registration"
    )

    GW = importlib.import_module(
        "backend.server.coordination.runtime_integration."
        "runtime_execution_gateway"
    )

    STORE = importlib.import_module(
        "backend.server.orchestration.job_store"
    )

    REPO = importlib.import_module(
        "backend.server.pipelines.connect_domain."
        "website_knowledge_pipeline.url_inventory_repository"
    )

    HANDOFF = importlib.import_module(
        "backend.server.pipelines.connect_domain."
        "website_knowledge_pipeline.site_sources_inventory_handoff"
    )

    SUB = importlib.import_module(
        "backend.server.runtime.universal_job_submission"
    )

    # Use actual canonical job and event storage.

    STORE.DATA_DIR = SANDBOX / "orchestration"
    STORE.JOBS_FILE = STORE.DATA_DIR / "jobs.json"
    STORE.EVENTS_FILE = STORE.DATA_DIR / "job_events.json"

    STORE.DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    check(
        "S02",
        "Native job and event storage isolated",
        SANDBOX in STORE.JOBS_FILE.parents
        and SANDBOX in STORE.EVENTS_FILE.parents,
    )

    # ==================================================
    # C. Reuse the actual inventory default location.
    #
    # The repository uses a relative DEFAULT_ROOT.
    # The process is already inside the sandbox.
    # ==================================================

    inventory_root = (
        SANDBOX
        / "backend/server/data"
        / "website_knowledge_url_inventory"
    ).resolve()

    require(
        Path(REPO.DEFAULT_ROOT).resolve()
            == inventory_root,
        "Inventory default root differs from extracted contract",
    )

    inventory_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    test_path = REPO.inventory_path(
        "ws_inventory_path_probe"
    ).resolve()

    check(
        "S03",
        "Existing inventory default path resolves inside sandbox",
        test_path.parent == inventory_root,
    )

    check(
        "S04",
        "Actual completed-job continuation available",
        callable(
            WK.continue_website_knowledge_from_completed_job_v1
        ),
    )

    check(
        "S05",
        "Existing registration and submission interfaces available",
        callable(
            WK.ensure_website_knowledge_acquisition_registration_v1
        )
        and callable(
            WK.submit_website_knowledge_acquisition_wave_v1
        ),
    )

    producer = (
        HANDOFF
        .persist_website_knowledge_inventory_from_site_sources
    )

    check(
        "S06",
        "Exact existing inventory producer selected",
        callable(producer),
    )

    print()
    print("Inventory root:", inventory_root)
    print("Inventory producer:", producer.__name__)
    print()

    # ==================================================
    # D. Corrected native Site Sources input.
    #
    # Use previously verified site_sources_v1 structure.
    # No dynamically guessed function parameters.
    # ==================================================

    def create_inventory(
        workspace_id,
        domain,
        urls,
    ):

        site_sources = {
            "schema_version": "site_sources_v1",
            "workspace_id": workspace_id,
            "domain": domain,

            "sources": [
                {
                    "source_type": "connected_domain",
                    "domain": domain,
                    "sitemap_urls": list(urls),
                    "sitemap_urls_count": len(urls),
                }
            ],

            "errors": [],
        }

        receipt = producer(
            site_sources,
            workspace_id=workspace_id,
            domain=domain,
            data_root=inventory_root,
        )

        require(
            receipt.get("ok") is True
            and receipt.get("persisted") is True,
            "Actual inventory persistence unconfirmed",
        )

        inventory_path = (
            REPO.inventory_path(workspace_id)
            .resolve()
        )

        require(
            inventory_path.is_file()
            and inventory_path.parent == inventory_root,
            "Native inventory path mismatch",
        )

        # Read through the same default interface used
        # by production acquisition preparation.

        inventory = REPO.load_inventory(
            workspace_id
        )

        require(
            inventory["workspace_id"] == workspace_id
            and inventory["domain"] == domain
            and inventory["source"] == "site_sources",
            "Persisted inventory context mismatch",
        )

        fingerprint = receipt[
            "inventory_fingerprint"
        ]

        require(
            isinstance(fingerprint, str)
            and len(fingerprint) == 64,
            "Inventory revision receipt invalid",
        )

        require(
            inventory["counts"]["input_count"]
                == len(urls),
            "Inventory source coverage mismatch",
        )

        print(
            "[INVENTORY]",
            workspace_id,
            domain,
            inventory["counts"],
        )

        return inventory, fingerprint

    # ==================================================
    # E. Create native persisted predecessor fixtures.
    # ==================================================

    def fixture(domain, count):

        workspace_id = "ws_test_" + uuid4().hex
        workflow_id = "workflow_" + uuid4().hex
        correlation_id = "correlation_" + uuid4().hex

        urls = [
            "https://" + domain
            + "/articles/" + ("healthy-eating", "healthy-sleep", "daily-exercise", "healthy-breakfast", "daily-walking")[index - 1]
            for index in range(1, count + 1)
        ]

        inventory, fingerprint = create_inventory(
            workspace_id,
            domain,
            urls,
        )

        predecessor = STORE.create_job(
            workspace_id=workspace_id,
            job_type="site_sources_stage",
            payload={
                "workspace_id": workspace_id,
                "domain": domain,
            },
            metadata={
                "coordination": {
                    "workflow_id": workflow_id,
                    "correlation_id": correlation_id,
                    "workflow_type": "connect_domain",
                    "stage_id": "site_sources",
                },
                "isolated_test_fixture": True,
            },
        )

        job_id = predecessor.job_id

        metadata = {
            **dict(predecessor.metadata),

            "runtime_registration_dispatch":
                "completed",

            "website_knowledge_inventory_evidence": {
                "evidence_available": True,
                "inventory_persisted": True,
                "workspace_id": workspace_id,
                "domain": domain,
                "site_sources_job_id": job_id,
                "inventory_fingerprint": fingerprint,
            },
        }

        jobs = STORE.load_jobs()

        jobs[job_id] = replace(
            jobs[job_id],
            status="completed",
            metadata=metadata,
        )

        STORE.save_jobs(jobs)

        return {
            "job_id": job_id,
            "workspace_id": workspace_id,
            "workflow_id": workflow_id,
            "correlation_id": correlation_id,
            "domain": domain,
            "fingerprint": fingerprint,
            "inventory": inventory,
            "urls": urls,
        }

    A = fixture("example.com", 3)
    B = fixture("example.org", 5)

    check(
        "T01",
        "Independent inventories persisted and read back",
        A["inventory"] != B["inventory"]
        and A["inventory"]["counts"]["input_count"] == 3
        and B["inventory"]["counts"]["input_count"] == 5,
    )

    check(
        "T02",
        "Two completed predecessor records persisted",
        len(STORE.load_jobs()) == 2
        and all(
            STORE.get_job(item["job_id"]).status
                == "completed"
            for item in (A, B)
        ),
    )

    # ==================================================
    # F. Execute actual collective continuation.
    #
    # No manual runtime registration.
    # No mocked workload preparation.
    # No mocked canonical submission.
    # ==================================================

    def acquisition_jobs():

        return {
            job_id: job
            for job_id, job in STORE.load_jobs().items()
            if job.job_type == "website_connection_batch"
        }

    def continue_from(item):

        return (
            WK
            .continue_website_knowledge_from_completed_job_v1(
                site_sources_job_id=item["job_id"],
            )
        )

    first = continue_from(A)

    print()
    print("First continuation receipt:")
    print(first)
    print()

    check(
        "T03",
        "Actual completed-job continuation succeeds",
        first["ok"] is True,
    )

    check(
        "T04",
        "Persisted dependency and inventory revision verified",
        first["dependency_completion_verified"] is True
        and first["inventory_revision_verified"] is True,
    )

    check(
        "T05",
        "Actual acquisition workloads submitted",
        first["runtime_submitted"] is True
        and len(first["job_ids"]) > 0,
    )

    registration = RT.get_runtime_registration(
        "website_connection_batch"
    )

    check(
        "T06",
        "Automatic acquisition registration resolved",
        registration is not None
        and registration["pipeline"]
            == "website_knowledge_pipeline",
    )

    check(
        "T07",
        "Actual acquisition jobs persisted",
        set(first["job_ids"]).issubset(
            acquisition_jobs()
        ),
    )

    check(
        "T08",
        "Submission does not falsely report acquisition completion",
        first["processing_started"] is False
        and first["acquisition_complete"] is False
        and first["downstream_release"] is False,
    )

    # ==================================================
    # G. Native workload dependency and URL coverage.
    # ==================================================

    assigned_urls = []

    for job_id in first["job_ids"]:

        job = STORE.get_job(job_id)

        canonical = job.metadata[
            "universal_runtime_submission"
        ]["canonical_job"]

        require(
            job.workspace_id == A["workspace_id"]
            and job.status == "queued",
            "Persisted acquisition identity mismatch",
        )

        require(
            canonical["dependency_job_ids"]
                == [A["job_id"]],
            "Persisted predecessor mismatch",
        )

        require(
            job.payload["inventory_fingerprint"]
                == A["fingerprint"],
            "Persisted inventory revision mismatch",
        )

        assigned_urls.extend(
            job.payload["assigned_urls"]
        )

    check(
        "T09",
        "Exact persisted workload and predecessor bindings verified",
        len(assigned_urls) == len(set(assigned_urls))
        and set(assigned_urls) == set(A["urls"]),
    )

    # ==================================================
    # H. Actual replay and reconciliation.
    # ==================================================

    before_replay = STORE.JOBS_FILE.read_bytes()

    replay = continue_from(A)

    check(
        "T10",
        "Repeated continuation reuses existing jobs",
        replay["created_job_count"] == 0
        and replay["reused_job_count"]
            == len(first["job_ids"]),
    )

    check(
        "T11",
        "Repeated continuation preserves canonical job identities",
        replay["job_ids"] == first["job_ids"],
    )

    check(
        "T12",
        "Repeated continuation creates no duplicate job records",
        STORE.JOBS_FILE.read_bytes()
            == before_replay,
    )

    # ==================================================
    # I. Independent website verification.
    # ==================================================

    second = continue_from(B)

    check(
        "T13",
        "Second independent website submits successfully",
        second["ok"] is True
        and second["runtime_submitted"] is True,
    )

    check(
        "T14",
        "Independent website workloads do not overlap",
        not set(first["job_ids"]).intersection(
            second["job_ids"]
        ),
    )

    expected_jobs = (
        len(first["job_ids"])
        + len(second["job_ids"])
    )

    second_urls = []

    for job_id in second["job_ids"]:

        job = STORE.get_job(job_id)

        require(
            job.workspace_id == B["workspace_id"]
            and job.payload["inventory_fingerprint"]
                == B["fingerprint"],
            "Second website workload binding mismatch",
        )

        second_urls.extend(
            job.payload["assigned_urls"]
        )

    check(
        "T15",
        "Both websites retain complete independent URL assignments",
        len(acquisition_jobs()) == expected_jobs
        and len(second_urls) == len(set(second_urls))
        and set(second_urls) == set(B["urls"]),
    )

    # ==================================================
    # J. Reject incomplete or stale predecessor evidence.
    # ==================================================

    original_job = STORE.get_job(A["job_id"])

    try:

        jobs = STORE.load_jobs()

        jobs[A["job_id"]] = replace(
            original_job,
            status="running",
        )

        STORE.save_jobs(jobs)

        rejected = False

        try:
            continue_from(A)

        except ValueError:
            rejected = True

        check(
            "T16",
            "Incomplete predecessor cannot submit acquisition",
            rejected
            and len(acquisition_jobs()) == expected_jobs,
        )

        altered = deepcopy(
            original_job.metadata
        )

        altered["website_knowledge_inventory_evidence"][
            "inventory_fingerprint"
        ] = "0" * 64

        jobs = STORE.load_jobs()

        jobs[A["job_id"]] = replace(
            original_job,
            metadata=altered,
        )

        STORE.save_jobs(jobs)

        rejected = False

        try:
            continue_from(A)

        except (ValueError, RuntimeError):
            rejected = True

        check(
            "T17",
            "Stale inventory revision cannot submit acquisition",
            rejected
            and len(acquisition_jobs()) == expected_jobs,
        )

    finally:

        jobs = STORE.load_jobs()
        jobs[A["job_id"]] = original_job
        STORE.save_jobs(jobs)

    # ==================================================
    # K. Existing implementation preservation.
    # ==================================================

    check(
        "S07",
        "Existing acquisition execution hold preserved",
        registration["metadata"][
            "production_execution_enabled"
        ] is False,
    )

    check(
        "S08",
        "All seven implementation files remain unchanged",
        all(
            path.read_bytes() == previous
            for path, previous in originals.items()
        ),
    )

    require(
        len(PASSED) == 25,
        "Unexpected verification count",
    )

    print()
    print("=" * 72)
    print("F.8 FUNCTIONAL CONNECTION GATE SUMMARY")
    print("=" * 72)

    print("Structural checks: 8/8 PASS")
    print("Functional checks: 17/17 PASS")
    print("Combined checks:", len(PASSED), "/25")

    print()
    print("Site Sources input contract: VERIFIED")
    print("Native inventory persistence: VERIFIED")
    print("Native inventory readback: VERIFIED")
    print("Actual completed-job continuation: EXECUTED")
    print("Actual acquisition workload preparation: EXECUTED")
    print("Automatic runtime registration: EXECUTED")
    print("Actual canonical submission: EXECUTED")
    print("Actual canonical job persistence: VERIFIED")
    print("Actual filesystem reconciliation: VERIFIED")
    print("Exact assigned URL coverage: VERIFIED")
    print("Stale inventory rejection: VERIFIED")

    print()
    print("Independent websites: 2")
    print("Independent inventories: 2")
    print("Total assigned URLs: 8")
    print("Persisted acquisition jobs:", expected_jobs)
    print("Duplicate acquisition jobs: 0")

    print()
    print("Implementation files modified: 0")
    print("Production workers activated: 0")
    print("Acquisition handlers executed: 0")

    print()
    print("Predecessor completion: ISOLATED FIXTURES")
    print("Completion invocation: PRIOR 33/33 EVIDENCE")
    print("Native partial-failure recovery: NOT CERTIFIED")
    print("Automatic recovery scheduling: NOT CERTIFIED")
    print("Production execution: NOT CERTIFIED")

    print()
    print("F.8 PERSISTED INVENTORY-TO-SUBMISSION GATE: PASS")

except Exception as error:

    import traceback

    print()
    print("=" * 72)
    print("F.8 FUNCTIONAL CONNECTION GATE - BLOCKED")
    print("=" * 72)

    print("Error type:", type(error).__name__)
    print("Error:", str(error))
    print("Successful checks:", len(PASSED))
    print("Passed check IDs:", PASSED)

    print()
    print("Existing implementations modified: 0")
    print("F.8 certification: NOT ACCEPTED")

    traceback.print_exc()

    raise

finally:

    os.chdir(original_cwd)
    temporary.cleanup()

print("=" * 72)
'@
    $Test | & ".\.venv\Scripts\python.exe" -B -
    if ($LASTEXITCODE -ne 0) {
        throw "F.8 functional connection gate requires review."
    }
}

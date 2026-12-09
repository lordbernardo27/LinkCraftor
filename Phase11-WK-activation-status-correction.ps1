& {
    $ErrorActionPreference = "Stop"
    $Patch = @'
import ast
import os
import sys
import json
import hashlib
import tempfile
import importlib

from pathlib import Path
from types import SimpleNamespace

ROOT = Path.cwd().resolve()
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

base = ROOT / "backend/server"

target = base / "pipelines/connect_domain/activation.py"

wk_path = (
    base / "pipelines/connect_domain/"
    "website_knowledge_pipeline/runtime_registration.py"
)

runtime_path = (
    base / "runtime/universal_runtime_registration.py"
)

coordinator_path = (
    base / "pipelines/connect_domain/"
    "four_pipeline_activation_coordinator.py"
)

protected = [wk_path, runtime_path, coordinator_path]

originals = {
    path: path.read_bytes()
    for path in [target] + protected
}

passed = []

def check(label, condition):
    if not condition:
        raise RuntimeError(label)

    passed.append(label)
    print("[PASS]", label)

def functions(source):
    return {
        node.name: node
        for node in ast.parse(source).body
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        )
    }

print("=" * 70)
print("LINKCRAFTOR - PHASE 11 V3.0")
print("WEBSITE KNOWLEDGE ACTIVATION STATUS CORRECTION")
print("CURRENT POSITION: WE ARE HERE")
print("=" * 70)

# ======================================================
# A. VERIFY EXISTING CONTINUATION CONNECTION
# ======================================================

source = originals[target].decode("utf-8-sig")

existing = functions(source)

wk_source = originals[wk_path].decode("utf-8-sig")
wk_functions = functions(wk_source)

runtime_source = originals[runtime_path].decode("utf-8-sig")
runtime_functions = functions(runtime_source)

name = "_website_knowledge_activation_from_submission_v1"

check(
    "S01 Existing Website Knowledge activation interface",
    name in existing,
)

continuation_name = (
    "continue_website_knowledge_from_completed_job_v1"
)

check(
    "S02 Existing completed Site Sources continuation",
    continuation_name in wk_functions,
)

continuation = ast.get_source_segment(
    wk_source,
    wk_functions[continuation_name],
)

check(
    "S03 Continuation uses existing acquisition submission",
    "continue_website_knowledge_from_site_sources_v1("
        in continuation
    and "submit_website_knowledge_acquisition_wave_v1"
        in continuation,
)

runtime_handler = ast.get_source_segment(
    runtime_source,
    runtime_functions["execute_registered_runtime_job_v1"],
)

check(
    "S04 Existing automatic runtime continuation connected",
    continuation_name + "(" in runtime_handler
    and "site_sources_stage" in runtime_handler
    and "complete_registered_job_v1(" in runtime_handler
    and runtime_handler.index("complete_registered_job_v1(")
        < runtime_handler.index(continuation_name + "("),
)

production_handler = ast.get_source_segment(
    wk_source,
    wk_functions[
        "execute_website_knowledge_acquisition_job_v1"
    ],
)

check(
    "S05 Existing production authorization restriction present",
    "WEBSITE_KNOWLEDGE_PRODUCTION_AUTHORIZATION_PENDING"
        in production_handler,
)

# ======================================================
# B. TARGETED ACTIVATION STATUS CORRECTION
# ======================================================

# Locate only the returned dictionary of the named function.
# AST offsets are UTF-8 byte offsets, not character offsets.
old_function = ast.get_source_segment(source, existing[name])
returns = [n.value for n in ast.walk(existing[name])
           if isinstance(n, ast.Return) and isinstance(n.value, ast.Dict)]
expected = {"status": "blocked", "activation_confirmed": False,
            "processing_started": False, "processing_complete": False,
            "runtime_submitted": False}
matched = []
for d in returns:
    fields = {k.value: v for k, v in zip(d.keys, d.values)
              if isinstance(k, ast.Constant) and isinstance(k.value, str)}
    if all(isinstance(fields.get(k), ast.Constant)
           and type(fields[k].value) is type(v)
           and fields[k].value == v for k, v in expected.items()):
        matched.append(fields)
check("S06 Exact outdated activation dictionary identified", len(matched) == 1)
fields = matched[0]
raw_source = source.encode("utf-8")
line_starts = [0]
for line in raw_source.splitlines(keepends=True):
    line_starts.append(line_starts[-1] + len(line))
changes = []
for key, value in (("status", '"waiting_for_dependency"'),
                   ("activation_confirmed", "True")):
    node = fields[key]
    start = line_starts[node.lineno - 1] + node.col_offset
    end = line_starts[node.end_lineno - 1] + node.end_col_offset
    changes.append((start, end, value.encode("utf-8")))
for start, end, value in sorted(changes, reverse=True):
    raw_source = raw_source[:start] + value + raw_source[end:]
candidate = raw_source.decode("utf-8")
new_function = ast.get_source_segment(candidate, functions(candidate)[name])

compile(candidate, str(target), "exec")

check(
    "S07 Candidate syntax verified",
    True,
)

updated = functions(candidate)

check(
    "S08 All unrelated activation functions preserved",
    set(existing) == set(updated)
    and all(
        ast.dump(existing[key]) == ast.dump(updated[key])
        for key in existing
        if key != name
    ),
)

expected_after = dict(expected, status="waiting_for_dependency", activation_confirmed=True)
returned = [n.value for n in ast.walk(updated[name])
            if isinstance(n, ast.Return) and isinstance(n.value, ast.Dict)]
def matches_after(d):
    fields = {k.value: v for k,v in zip(d.keys,d.values)
              if isinstance(k,ast.Constant) and isinstance(k.value,str)}
    return all(isinstance(fields.get(k),ast.Constant)
               and type(fields[k].value) is type(v)
               and fields[k].value == v for k,v in expected_after.items())
check("S09 No premature execution or submission introduced",
      sum(matches_after(d) for d in returned) == 1)

# ======================================================
# C. COLLECTIVE ACTIVATION REGRESSION
#
# Actual bridge, actual coordinator and actual readiness.
# Simulated submission evidence only.
# ======================================================

temporary = tempfile.TemporaryDirectory(
    prefix="linkcraftor_phase11_status_"
)

sandbox = Path(temporary.name).resolve()

def require_sandbox(value):
    if isinstance(value, int):
        raise PermissionError("Unexpected file descriptor")

    path = Path(os.fsdecode(value)).resolve()

    if path != sandbox and sandbox not in path.parents:
        raise PermissionError(
            "TEST_WRITE_BOUNDARY: " + str(path)
        )

def audit(event, args):

    if event == "open":

        path, mode, flags = args

        writing = (
            isinstance(mode, str)
            and any(marker in mode for marker in "wax+")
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
            require_sandbox(path)

    elif event in {
        "os.mkdir", "os.remove", "os.rmdir",
        "os.chmod", "os.utime", "os.truncate",
    }:
        require_sandbox(args[0])

    elif event in {"os.rename", "os.replace"}:
        require_sandbox(args[0])
        require_sandbox(args[1])

    elif event in {
        "socket.connect", "socket.getaddrinfo",
        "subprocess.Popen", "os.system",
        "os.link", "os.symlink",
    }:
        raise PermissionError(
            "TEST_OPERATION_BOUNDARY: " + event
        )

# The audit hook remains active during the test.
# Source commit is permitted only after successful checks.

commit_allowed = False

def guarded_audit(event, args):
    if not commit_allowed:
        audit(event, args)

sys.addaudithook(guarded_audit)

try:
    os.chdir(sandbox)

    ACT = importlib.import_module(
        "backend.server.pipelines.connect_domain.activation"
    )

    COORD = importlib.import_module(
        "backend.server.pipelines.connect_domain."
        "four_pipeline_activation_coordinator"
    )

    # Load only the candidate function into the actual
    # module namespace for this isolated process.
    # No production source has been modified yet.

    exec(
        compile(new_function, str(target), "exec"),
        ACT.__dict__,
    )

    def simulate(workspace_id, domain):

        workflow_id = "workflow_" + workspace_id
        correlation_id = "correlation_" + workspace_id

        directory = (
            Path("backend/server/data/workspaces")
            / workspace_id
        )

        directory.mkdir(parents=True, exist_ok=True)

        profile = {
            "workspace_id": workspace_id,
            "workspace_name": "Phase 11 Test",
            "workspace_mode": "domain",
            "domain": domain,
            "site_url": "https://" + domain,
        }

        (directory / "workspace_profile.json").write_text(
            json.dumps(profile),
            encoding="utf-8",
        )

        intent = SimpleNamespace(
            workspace_id=workspace_id,
            workspace_name="Phase 11 Test",
            domain=domain,
            site_url="https://" + domain,
            workflow_id=workflow_id,
            correlation_id=correlation_id,
        )

        stages = tuple(ACT.CONNECTED_DOMAIN_STAGE_IDS)

        jobs = tuple(
            "simulated_" + workspace_id + "_" + stage
            for stage in stages
        )

        evidence = {
            "connection":
                "runtime_workflow_submission_connection_v1",
            "canonical_bridge":
                "bridge_execution_plan_to_runtime",
            "canonical_mapper":
                "map_runtime_handoffs_to_job_requests",
            "canonical_submitter":
                "submit_runtime_execution_wave",
            "canonical_correlation":
                "WorkflowJobCorrelationRegistry",
            "direct_handler_dispatch": False,
            "second_queue_created": False,
            "second_registry_created": False,
            "second_submitter_created": False,
        }

        submission = SimpleNamespace(
            workflow_id=workflow_id,
            correlation_id=correlation_id,
            stage_ids=stages,
            job_ids=jobs,
            evidence=evidence,
            submission_result=SimpleNamespace(
                workflow_id=workflow_id,
                stage_ids=stages,
                job_ids=jobs,
            ),
        )

        result = (
            ACT._coordinate_four_pipeline_activation_v1(
                intent=intent,
                canonical_submission=submission,
            )
        )

        return intent, submission, result

    A, submission_a, result_a = simulate(
        "ws_phase11_status_test",
        "example.com",
    )

    pipelines = result_a["pipelines"]

    LT = pipelines["linking_target_pipeline"]
    WK = pipelines["website_knowledge_pipeline"]
    UD = pipelines["uploaded_document_pipeline"]
    SP = pipelines["smart_phrase_extractor_pipeline"]

    check(
        "T01 Linking Target activation preserved",
        LT["status"] == "submitted"
        and LT["activation_confirmed"] is True,
    )

    check(
        "T02 Website Knowledge waiting for dependency",
        WK["status"] == "waiting_for_dependency",
    )

    check(
        "T03 Website Knowledge activation confirmed",
        WK["activation_confirmed"] is True,
    )

    check(
        "T04 No premature Website Knowledge execution",
        WK["processing_started"] is False
        and WK["processing_complete"] is False
        and WK["runtime_submitted"] is False,
    )

    dependency = result_a["website_knowledge_dependency"]

    check(
        "T05 Correct Site Sources dependency preserved",
        dependency["dependency_reference_validated"] is True
        and dependency["site_sources_job_id"]
            == submission_a.job_ids[
                submission_a.stage_ids.index("site_sources")
            ],
    )

    check(
        "T06 No false dependency completion or authorization",
        dependency["dependency_completion_verified"] is False
        and dependency["inventory_availability_verified"] is False
        and dependency["production_authorized"] is False
        and dependency["downstream_release"] is False,
    )

    check(
        "T07 Uploaded Document readiness preserved",
        UD["status"] == "ready_awaiting_input"
        and UD["activation_confirmed"] is True,
    )

    check(
        "T08 Smart Phrase readiness preserved",
        SP["status"] == "ready_awaiting_input"
        and SP["activation_confirmed"] is True,
    )

    check(
        "T09 All four activation connections confirmed",
        result_a["confirmed_pipeline_count"] == 4
        and result_a["all_pipelines_activated"] is True
        and result_a["activation_status"]
            == "activation_confirmed",
    )

    check(
        "T10 No false processing completion",
        result_a["automatic_processing_complete"] is False,
    )

    check(
        "T11 Shared workspace identity preserved",
        all(
            state["workspace_id"] == A.workspace_id
            and state["domain"] == A.domain
            and state["workflow_id"] == A.workflow_id
            for state in pipelines.values()
        ),
    )

    replay = ACT._coordinate_four_pipeline_activation_v1(
        intent=A,
        canonical_submission=submission_a,
    )

    check(
        "T12 Repeat activation remains deterministic",
        replay == result_a,
    )

    B, submission_b, result_b = simulate(
        "ws_phase11_status_second",
        "example.org",
    )

    check(
        "T13 Independent second website succeeds",
        result_b["confirmed_pipeline_count"] == 4
        and result_b["workspace_id"] == B.workspace_id
        and result_b["domain"] == B.domain,
    )

    # Incorrect canonical dependency must not activate WK.

    invalid_submission = SimpleNamespace(
        **vars(submission_a)
    )

    invalid_submission.workflow_id = "incorrect_workflow"

    invalid_result = (
        ACT._coordinate_four_pipeline_activation_v1(
            intent=A,
            canonical_submission=invalid_submission,
        )
    )

    check(
        "T14 Invalid dependency cannot confirm activation",
        invalid_result["pipelines"][
            "website_knowledge_pipeline"
        ]["activation_confirmed"] is False,
    )

    check(
        "T15 Source files unchanged during candidate testing",
        all(
            path.read_bytes() == raw
            for path, raw in originals.items()
        ),
    )

    print()
    print("CORRECTED FOUR-PIPELINE ACTIVATION RESPONSE")
    print("-" * 70)

    for pipeline, state in pipelines.items():
        print(
            pipeline,
            "| status:", state["status"],
            "| confirmed:", state["activation_confirmed"],
        )

finally:
    os.chdir(ROOT)
    temporary.cleanup()

# ======================================================
# D. SAVE ONLY AFTER SUCCESSFUL VERIFICATION
# ======================================================

check(
    "S10 All pre-commit checks passed",
    len(passed) == 24,
)

raw = originals[target]

output = candidate.encode("utf-8")

if raw.startswith(b"\xef\xbb\xbf"):
    output = b"\xef\xbb\xbf" + output

temporary_path = None

try:
    commit_allowed = True

    if target.read_bytes() != raw:
        raise RuntimeError(
            "Concurrent activation source modification"
        )

    with tempfile.NamedTemporaryFile(
        mode="wb",
        dir=target.parent,
        prefix=".wk_status_correction_",
        suffix=".tmp",
        delete=False,
    ) as handle:

        temporary_path = Path(handle.name)
        handle.write(output)
        handle.flush()
        os.fsync(handle.fileno())

    os.replace(temporary_path, target)

finally:
    if temporary_path is not None:
        temporary_path.unlink(missing_ok=True)

    commit_allowed = False

check(
    "S11 Corrected activation implementation saved",
    target.read_bytes() == output,
)

check(
    "S12 Protected coordinator and runtime sources unchanged",
    all(
        path.read_bytes() == originals[path]
        for path in protected
    ),
)

print()
print("=" * 70)
print("WEBSITE KNOWLEDGE ACTIVATION CORRECTION SUMMARY")
print("=" * 70)

print("Structural checks: 12/12 PASS")
print("Functional checks: 15/15 PASS")
print("Combined checks:", len(passed), "/27")

print()
print("Website Knowledge activation: CONFIRMED")
print("Website Knowledge status: waiting_for_dependency")
print("Simulated activation connections confirmed: 4/4")
print("Existing continuation wiring: PRESERVED")
print("Production execution restriction: PRESERVED")
print("Production authorization granted: NO")
print("Production workers activated: 0")
print("Production jobs submitted: 0")
print("Implementation files modified: 1")
print("SHA256:", hashlib.sha256(output).hexdigest())

print()
print("WEBSITE KNOWLEDGE ACTIVATION CORRECTION: PASS")
print("=" * 70)
'@
    $Patch | & ".\.venv\Scripts\python.exe" -B -c "import sys; compile(sys.stdin.read(), '<wk-status-correction>', 'exec'); print('[PASS] Syntax preflight')"
    if ($LASTEXITCODE -ne 0) { throw 'Syntax preflight failed.' }
    $Patch | & ".\.venv\Scripts\python.exe" -B -
    if ($LASTEXITCODE -ne 0) { throw 'Website Knowledge activation correction requires review.' }
}

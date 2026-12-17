from pathlib import Path
from datetime import datetime, timezone

import ast
import hashlib
import json
import sys

assert sys.flags.optimize == 0

root = Path.cwd().resolve()
sys.path.insert(0, str(root))

reports = root / "certification_reports/phase12"
directory = reports / "storage_harnesses"

store = root / "backend/server/stores/workspace_session_store.py"
route = root / "backend/server/routes/workspace_autosave.py"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def passed(message):
    print("[PASS]", message, flush=True)

print("=" * 72)
print("12.6 - COORDINATED BACKEND STORAGE CORRECTION")
print("=" * 72, flush=True)

# ------------------------------------------------------------
# 1. RECONCILE CONFIRMED FAILURE EVIDENCE
# ------------------------------------------------------------

assessment_path = reports / (
    "PHASE12_6_STORAGE_ASSESSMENT_"
    "20261215_215534_485482.json"
)

assessment = load(assessment_path)

assert assessment["status"] == "STORAGE_CORRECTION_REQUIRED"
assert assessment["checks_executed"] == 18
assert assessment["checks_passed"] == 16
assert assessment["checks_failed"] == 2
assert assessment["checks_require_review"] == 0

assert {
    item["name"].split(" ", 1)[0]
    for item in assessment["checks"]
    if item["status"] == "FAIL"
} == {"S03", "S15"}

gate_path = reports / assessment["previous_gate"]

assert sha(gate_path.read_bytes()) == (
    assessment["previous_gate_sha256"]
)

gate = load(gate_path)

assert gate["phase12_5_integration_gate_passed"] is True
assert gate["cumulative_successful_checks"] == 903

protected = gate["protected_files"]

def verify_protected():
    for relative, expected in protected.items():
        path = (root / relative).resolve()
        assert path.is_relative_to(root)
        assert sha(path.read_bytes()) == expected, relative

verify_protected()

originals = {
    store: store.read_bytes(),
    route: route.read_bytes()
}

for path, raw in originals.items():
    relative = path.relative_to(root).as_posix()

    assert sha(raw) == (
        assessment["source_inventory"][relative]["sha256"]
    )

passed("Both confirmed defects reconciled")
passed("Installed 903-check baseline verified")
passed("Actual assessed backend source hashes verified")

# ------------------------------------------------------------
# 2. STRUCTURAL SOURCE PATCHING
# ------------------------------------------------------------

def source_function(path, name):
    raw = originals[path]
    text = raw.decode("utf-8-sig")

    nodes = [
        node for node in ast.parse(text).body
        if isinstance(node, ast.FunctionDef)
        and node.name == name
    ]

    assert len(nodes) == 1, name

    node = nodes[0]

    relative = path.relative_to(root).as_posix()

    actual = ast.get_source_segment(text, node)
    recorded = assessment["source_inventory"][relative]["functions"][name]

    def normalized(value):
        return value.replace("\r\n", "\n").replace("\r", "\n")

    assert normalized(actual) == normalized(recorded), name

    return text, node

def encode_like(raw, text):
    if raw.startswith(b"\xef\xbb\xbf"):
        return text.encode("utf-8-sig")
    return text.encode("utf-8")

def replace_function(path, name, replacement):
    text, node = source_function(path, name)

    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)

    updated = (
        "".join(lines[:node.lineno-1])
        + replacement.strip().replace("\n", nl)
        + nl
        + "".join(lines[node.end_lineno:])
    )

    raw = encode_like(originals[path], updated)

    compile(raw, str(path), "exec")

    return raw

# ------------------------------------------------------------
# S03: ATOMIC JSON WRITER
# ------------------------------------------------------------

writer = '''
def write_json(path: Path, data: Dict[str, Any] | List[Any]) -> None:
    import os
    import tempfile

    # Serialize before changing any destination storage.
    encoded = json.dumps(
        data, indent=2, ensure_ascii=False
    ).encode("utf-8")

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix="." + path.name + ".",
            suffix=".tmp",
            dir=str(path.parent),
            delete=False
        ) as handle:
            temporary = Path(handle.name)
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())

        # Same-directory replacement preserves the old file
        # if persistence fails before this commit operation.
        os.replace(temporary, path)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
'''

store_candidate = replace_function(
    store, "write_json", writer
)

passed("S03: Atomic JSON writer prepared")

# ------------------------------------------------------------
# S15: COMPLETE SESSION STORAGE VALIDATION
# ------------------------------------------------------------

required = [
    "manifest.json",
    "documents/documents.json",
    "imports/imported_sitemaps.json",
    "drafts/draft_topics.json",
    "engine/session_state.json",
    "decisions/decisions.json"
]

text, node = source_function(
    route, "_lc_revision_fingerprint"
)

assert node.args.args
assert node.args.args[0].arg == "root"

# Preserve the original revision algorithm.
# Insert required-file validation before fingerprinting.

body = node.body

if (
    isinstance(body[0], ast.Expr)
    and isinstance(body[0].value, ast.Constant)
    and isinstance(body[0].value.value, str)
):
    body = body[1:]

assert body

first_statement = body[0]
lines = text.splitlines(keepends=True)

nl = "\r\n" if "\r\n" in text else "\n"

guard = '''
    # LC_PHASE12_REQUIRED_STORAGE_V1_BEGIN
    for relative in __REQUIRED_FILES__:
        if not (root / relative).is_file():
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "session_storage_incomplete",
                    "message": "Required session storage is missing",
                    "file": relative
                }
            )
    # LC_PHASE12_REQUIRED_STORAGE_V1_END
'''

guard = guard.replace(
    "__REQUIRED_FILES__", repr(tuple(required))
)

position = first_statement.lineno - 1

updated_route = (
    "".join(lines[:position])
    + guard.strip("\n").replace("\n", nl)
    + nl
    + "".join(lines[position:])
)

route_candidate = encode_like(
    originals[route], updated_route
)

compile(route_candidate, str(route), "exec")

passed("S15: Required session storage validation prepared")
passed("Original revision fingerprint logic retained")

# ------------------------------------------------------------
# 3. PRESERVE BOTH CANDIDATES
# ------------------------------------------------------------

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

candidate_dir = reports / "storage_candidates"
candidate_dir.mkdir(exist_ok=True)

candidates = {}

for path, content in [
    (store, store_candidate),
    (route, route_candidate)
]:
    candidate = candidate_dir / (
        path.stem + ".phase12_6_" + stamp + ".candidate"
    )

    with candidate.open("xb") as handle:
        handle.write(content)

    assert candidate.read_bytes() == content

    candidates[path.relative_to(root).as_posix()] = {
        "path": str(candidate),
        "sha256": sha(content),
        "original_sha256": sha(originals[path])
    }

    passed("Candidate syntax and bytes verified: " + path.name)

    print("CANDIDATE:", candidate)

verify_protected()

# ------------------------------------------------------------
# 4. REUSE THE SUCCESSFULLY EXECUTED ASSESSMENT
# ------------------------------------------------------------

original_harness = directory / (
    "phase12_6_storage_assessment_"
    "20261215_215145_647.py"
)

harness_raw = original_harness.read_bytes()

code = harness_raw.decode("utf-8-sig").replace("\r\n", "\n")

def replace_once(old, new, label):
    global code

    assert code.count(old) == 1, label

    code = code.replace(old, new, 1)

    passed(label)

# The original harness must inspect the source candidates
# being tested, not the unchanged installed source.

replace_once(
    'text = path.read_text(encoding="utf-8-sig")',
    'text = candidate_sources.get(path, path.read_bytes()).decode("utf-8-sig")',
    "Candidate source inventory connected"
)

replace_once(
    '"sha256": sha(path.read_bytes()),',
    '"sha256": sha(candidate_sources.get(path, path.read_bytes())),',
    "Candidate source hashes connected"
)

# ------------------------------------------------------------
# 5. EIGHT EXTENDED STORAGE REGRESSIONS
# ------------------------------------------------------------

extra = '''
            print("\\n5 - EXTENDED STORAGE REGRESSIONS")

            required_files = __REQUIRED_FILES__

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

'''

extra = extra.replace(
    "__REQUIRED_FILES__", repr(required)
)

replace_once(
    'assert not isolated.exists()',
    extra + '\nassert not isolated.exists()',
    "Eight extended storage checks added"
)

# ------------------------------------------------------------
# 6. CANDIDATE-SPECIFIC QUALIFICATION REPORT
# ------------------------------------------------------------

replace_once(
    '"PHASE12_6_STORAGE_ASSESSMENT_" + stamp',
    '"PHASE12_6_STORAGE_QUALIFICATION_" + stamp',
    "Separate candidate qualification report"
)

replace_once(
    '"PASS_STORAGE_ASSESSMENT"',
    '"PASS_STORAGE_CORRECTION_CANDIDATES"',
    "Candidate qualification status defined"
)

replace_once(
    '    "phase": "12.6",',
    '''    "phase": "12.6",
    "assessment_report": ''' + repr(assessment_path.name) + ''',
    "assessment_report_sha256": ''' + repr(sha(assessment_path.read_bytes())) + ''',
    "candidate_files": candidate_records,
    "expected_checks": 26,
    "backend_candidates_installed": False,''',
    "Candidate evidence and installation boundaries recorded"
)

replace_once(
    'passed = sum(x["status"] == "PASS" for x in results)',
    '''assert len(results) == 26
assert {
    item["name"].split(" ", 1)[0] for item in results
} == {"S" + str(i).zfill(2) for i in range(1, 27)}

passed = sum(x["status"] == "PASS" for x in results)''',
    "All 26 checks mandatory"
)

code += '''

if failed or reviews or passed != 26:
    raise SystemExit(1)

print("Cumulative successful checks:", 903 + passed)
print("Backend candidate installation: READY")
print("Application files modified: 0")
'''

# ------------------------------------------------------------
# 7. LOAD EXACT CANDIDATE MODULES WITHOUT INSTALLATION
# ------------------------------------------------------------

# This loader is confined to the qualification subprocess.
# Both candidate files execute under their real module names.

prefix = '''
import sys
import hashlib
import importlib.abc
import importlib.util
import importlib.machinery
from pathlib import Path

root = Path.cwd().resolve()
sys.path.insert(0, str(root))

candidate_records = __CANDIDATE_RECORDS__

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

'''

prefix = prefix.replace(
    "__CANDIDATE_RECORDS__", repr(candidates)
)

replace_once(
    "results = []",
    '''assert loaded_candidates == set(module_sources)
print("[PASS] Both exact backend candidate modules loaded")

results = []''',
    "Actual candidate execution required"
)

complete_harness = prefix + "\n" + code

compile(
    complete_harness,
    "phase12_6_storage_qualification",
    "exec"
)

harness = directory / (
    "phase12_6_storage_qualification_" + stamp + ".py"
)

with harness.open("x", encoding="utf-8") as handle:
    handle.write(complete_harness)

passed("Complete qualification harness saved")

print("HARNESS:", harness)
print("HARNESS SHA256:", sha(harness.read_bytes()))

# ------------------------------------------------------------
# 8. EXECUTE AND VERIFY APPLICATION PROTECTION
# ------------------------------------------------------------

try:
    exec(
        compile(complete_harness, str(harness), "exec"),
        {
            "__name__": "__main__",
            "__file__": str(harness)
        }
    )

finally:
    verify_protected()

    for path, raw in originals.items():
        assert path.read_bytes() == raw, path

    assert original_harness.read_bytes() == harness_raw

    passed("All installed application files remain unchanged")
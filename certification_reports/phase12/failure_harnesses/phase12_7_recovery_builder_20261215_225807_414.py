from pathlib import Path
from datetime import datetime, timezone
import ast
import hashlib
import json
import sys
import textwrap

assert sys.flags.optimize == 0

root = Path.cwd().resolve()
sys.path.insert(0, str(root))

reports = root / "certification_reports/phase12"
directory = reports / "failure_harnesses"
route = root / "backend/server/routes/workspace_autosave.py"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def passed(message):
    print("[PASS]", message, flush=True)

assessment_path = reports / (
    "PHASE12_7_FAILURE_ASSESSMENT_"
    "20261215_224722_983971.json"
)

assessment = load(assessment_path)

assert assessment["status"] == "FAILURE_RECOVERY_CORRECTION_REQUIRED"
assert assessment["checks_executed"] == 20
assert assessment["checks_passed"] == 15
assert assessment["checks_failed"] == 5

assert {
    x["name"].split(" ", 1)[0]
    for x in assessment["checks"]
    if x["status"] == "FAIL"
} == {"F08", "F09", "F12", "F13", "F16"}

gate_path = reports / assessment["previous_gate"]

assert sha(gate_path.read_bytes()) == assessment["previous_gate_sha256"]

gate = load(gate_path)

assert gate["phase12_6_integration_gate_passed"] is True
assert gate["cumulative_successful_checks"] == 956

protected = gate["protected_files"]

def verify_protected():
    for relative, expected in protected.items():
        path = (root / relative).resolve()
        assert path.is_relative_to(root)
        assert sha(path.read_bytes()) == expected, relative

verify_protected()

raw = route.read_bytes()
source = raw.decode("utf-8-sig")
source = source.replace("\r\n", "\n").replace("\r", "\n")

passed("All five failures reconciled")
passed("Installed 956-check baseline verified")

# ============================================================
# 1. DISCOVER ACTUAL TRANSACTION BOUNDARIES
# ============================================================

tree = ast.parse(source)

def function(name):
    nodes = [
        n for n in tree.body
        if isinstance(n, ast.FunctionDef)
        and n.name == name
    ]
    assert len(nodes) == 1, name
    return nodes[0]

def contains_call(node, name):
    return any(
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id == name
        for n in ast.walk(node)
    )

def contains_string(node, value):
    return any(
        isinstance(n, ast.Constant)
        and n.value == value
        for n in ast.walk(node)
    )

save_node = function("autosave_workspace_session")
restore_node = function("load_saved_workspace_session")

def locked_body(node):
    matches = [
        n for n in ast.walk(node)
        if isinstance(n, ast.With)
        and any(
            contains_call(item.context_expr, "_lc_revision_lock")
            for item in n.items
        )
    ]

    assert len(matches) == 1, node.name
    return matches[0]

save_lock = locked_body(save_node)
restore_lock = locked_body(restore_node)

def revision_assignment(lock):
    matches = [
        n for n in lock.body
        if isinstance(n, ast.Assign)
        and contains_call(n, "_lc_revision_current")
    ]

    assert len(matches) == 1

    node = matches[0]

    assert len(node.targets) == 1
    assert isinstance(node.targets[0], ast.Name)

    call = node.value

    assert isinstance(call, ast.Call)
    assert len(call.args) == 3
    assert not call.keywords
    assert all(isinstance(arg, ast.Name) for arg in call.args)

    arguments = ", ".join(arg.id for arg in call.args)

    return node, arguments, node.targets[0].id

save_revision, save_args, base_variable = revision_assignment(save_lock)
restore_revision, restore_args, _ = revision_assignment(restore_lock)

writing = [
    n for n in save_lock.body
    if contains_string(n, "writing")
    and isinstance(n, (ast.Expr, ast.Assign))
]

assert len(writing) == 1, "Unique writing-marker boundary required"

first_write = writing[0]

assert first_write.lineno > save_revision.end_lineno

tail = [
    n for n in save_lock.body
    if n.lineno >= first_write.lineno
]

assert tail
assert isinstance(tail[-1], ast.Return)

assert any(
    contains_call(n, "_lc_phase12_native_save_unlocked")
    for n in tail
)

assert any(
    contains_string(n, "ready")
    for n in tail
)

print("[SOURCE] Save revision:", ast.get_source_segment(source, save_revision))
print("[SOURCE] Restore revision:", ast.get_source_segment(source, restore_revision))
print("[SOURCE] First write:", ast.get_source_segment(source, first_write))

passed("Actual locked save and restore boundaries verified")

# ============================================================
# 2. DURABLE RECOVERY JOURNAL
# ============================================================

helper = r'''

# LC_PHASE12_TRANSACTION_RECOVERY_V1_BEGIN

from contextlib import contextmanager as _lc_tx_contextmanager_v1

_LC_TX_FILES_V1 = (
    "manifest.json",
    "documents/documents.json",
    "imports/imported_sitemaps.json",
    "drafts/draft_topics.json",
    "engine/session_state.json",
    "decisions/decisions.json",
    ".lc_autosave_revision_v1.json",
)

def _lc_tx_error_v1(code):
    return HTTPException(
        status_code=503,
        detail={"code": code}
    )

def _lc_tx_journal_v1(root):
    return root.parent / (
        ".lc_recovery_v1_" + root.name + ".json"
    )

def _lc_tx_file_v1(root, relative):
    if relative not in _LC_TX_FILES_V1:
        raise _lc_tx_error_v1("invalid_recovery_file")

    path = root / relative

    for component in (path, *path.parents):
        if component == root.parent:
            break
        if component.is_symlink():
            raise _lc_tx_error_v1("unsafe_recovery_path")

    if not path.resolve().is_relative_to(root.resolve()):
        raise _lc_tx_error_v1("unsafe_recovery_path")

    return path

def _lc_tx_digest_v1(value):
    import hashlib
    import json

    raw = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True
    ).encode("utf-8")

    return hashlib.sha256(raw).hexdigest()

def _lc_tx_write_bytes_v1(path, raw):
    import os
    import tempfile

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=str(path.parent),
            prefix="." + path.name + ".recovery.",
            suffix=".tmp",
            delete=False
        ) as handle:
            temporary = Path(handle.name)
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())

        os.replace(temporary, path)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

def _lc_tx_prepare_v1(root, ws, sid, base_revision):
    import base64

    journal = _lc_tx_journal_v1(root)

    if journal.exists() or journal.is_symlink():
        raise _lc_tx_error_v1("recovery_journal_already_exists")

    files = {}

    for relative in _LC_TX_FILES_V1:
        path = _lc_tx_file_v1(root, relative)

        files[relative] = (
            base64.b64encode(path.read_bytes()).decode("ascii")
            if path.is_file() else None
        )

    if base_revision == "new":
        if root.exists() or any(v is not None for v in files.values()):
            raise _lc_tx_error_v1("unexpected_existing_session")
    else:
        if any(files[key] is None for key in _LC_TX_FILES_V1[:-1]):
            raise _lc_tx_error_v1("incomplete_recovery_baseline")

    body = {
        "version": 1,
        "workspace_id": ws,
        "session_id": sid,
        "base_revision": base_revision,
        "files": files
    }

    write_json(journal, {
        "body": body,
        "sha256": _lc_tx_digest_v1(body)
    })

    return journal

def _lc_tx_recover_v1(root, ws, sid):
    import base64
    import json
    import re

    journal = _lc_tx_journal_v1(root)

    if journal.is_symlink():
        raise _lc_tx_error_v1("unsafe_recovery_journal")

    if not journal.exists():
        return

    # Validate the complete journal before changing session files.
    try:
        data = json.loads(journal.read_text(encoding="utf-8"))
        body = data["body"]

        if (
            data["sha256"] != _lc_tx_digest_v1(body)
            or body["version"] != 1
            or body["workspace_id"] != ws
            or body["session_id"] != sid
            or set(body["files"]) != set(_LC_TX_FILES_V1)
        ):
            raise ValueError("Invalid recovery journal")

        revision = body["base_revision"]

        if revision != "new" and not (
            isinstance(revision, str)
            and re.fullmatch(r"r1-[0-9a-f]{64}", revision)
        ):
            raise ValueError("Invalid base revision")

        decoded = {
            key: (
                None if value is None
                else base64.b64decode(value, validate=True)
            )
            for key, value in body["files"].items()
        }

        if revision == "new":
            if any(value is not None for value in decoded.values()):
                raise ValueError("Invalid new-session journal")
        else:
            for key in _LC_TX_FILES_V1[:-1]:
                if decoded[key] is None:
                    raise ValueError("Incomplete recovery snapshot")

                if not isinstance(json.loads(decoded[key]), dict):
                    raise ValueError("Invalid recovered storage")

        paths = {
            key: _lc_tx_file_v1(root, key)
            for key in _LC_TX_FILES_V1
        }

    except Exception as error:
        raise _lc_tx_error_v1(
            "invalid_session_recovery_journal"
        ) from error

    try:
        if revision == "new":

            # Never recursively delete unknown session content.
            if root.exists():
                entries = list(root.rglob("*"))
                known = set(paths.values())

                for entry in entries:
                    if entry.is_symlink():
                        raise ValueError("Unsafe recovery entry")

                    if not entry.is_dir() and entry not in known:
                        raise ValueError("Unexpected session file")

                for path in paths.values():
                    path.unlink(missing_ok=True)

                for entry in sorted(
                    entries,
                    key=lambda p: len(p.parts),
                    reverse=True
                ):
                    if entry.is_dir():
                        entry.rmdir()

                root.rmdir()

        else:
            # Restore the previous revision marker LAST.
            # The journal survives any interrupted rollback.
            for key in _LC_TX_FILES_V1:
                path = paths[key]
                previous = decoded[key]

                if previous is None:
                    path.unlink(missing_ok=True)
                elif not path.is_file() or path.read_bytes() != previous:
                    _lc_tx_write_bytes_v1(path, previous)

        if _lc_revision_current(root, ws, sid) != revision:
            raise ValueError("Recovered revision mismatch")

        journal.unlink()

    except Exception as error:
        raise _lc_tx_error_v1(
            "session_recovery_incomplete"
        ) from error

@_lc_tx_contextmanager_v1
def _lc_tx_transaction_v1(root, ws, sid, base_revision):

    journal = _lc_tx_prepare_v1(
        root, ws, sid, base_revision
    )

    # An exception leaves the journal available for recovery.
    # The original session lock covers this entire operation.
    yield

    # A successful response cannot leave this boundary until
    # the new revision is committed and the undo journal removed.
    journal.unlink()

# LC_PHASE12_TRANSACTION_RECOVERY_V1_END

'''

assert "LC_PHASE12_TRANSACTION_RECOVERY_V1_BEGIN" not in source

# ============================================================
# 3. INSERT INTO EXISTING LOCKED OPERATIONS
# ============================================================

lines = source.splitlines(keepends=True)
edits = []

start = first_write.lineno - 1
end = tail[-1].end_lineno

indent = " " * first_write.col_offset

original_tail = "".join(lines[start:end])

wrapped = (
    indent +
    "with _lc_tx_transaction_v1(" +
    save_args + ", " + base_variable + "):\n"
    + textwrap.indent(original_tail, "    ")
)

edits.append((start, end, wrapped))

for node, arguments in [
    (save_revision, save_args),
    (restore_revision, restore_args)
]:
    position = node.lineno - 1

    insertion = (
        " " * node.col_offset
        + "_lc_tx_recover_v1("
        + arguments
        + ")\n"
    )

    edits.append((position, position, insertion))

for start, end, replacement in sorted(
    edits, key=lambda item: item[0], reverse=True
):
    lines[start:end] = [replacement]

updated = "".join(lines) + "\n" + helper

compile(updated, str(route), "exec")

candidate_tree = ast.parse(updated)

for name in [
    "_lc_revision_lock",
    "_lc_revision_current",
    "_lc_revision_fingerprint",
    "_lc_phase12_native_save_unlocked",
    "_lc_phase12_native_restore_unlocked"
]:
    old = function(name)

    matches = [
        n for n in candidate_tree.body
        if isinstance(n, ast.FunctionDef)
        and n.name == name
    ]

    assert len(matches) == 1

    assert ast.dump(old) == ast.dump(matches[0]), name

    passed("Existing function preserved: " + name)

candidate_raw = updated.encode(
    "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
)

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%d_%H%M%S_%f"
)

candidate_dir = reports / "failure_candidates"
candidate_dir.mkdir(exist_ok=True)

candidate = candidate_dir / (
    "workspace_autosave.phase12_7_" + stamp + ".candidate"
)

with candidate.open("xb") as handle:
    handle.write(candidate_raw)

assert candidate.read_bytes() == candidate_raw

passed("Transaction recovery candidate prepared")
print("CANDIDATE:", candidate)

# ============================================================
# 4. REUSE ORIGINAL 20-CHECK HARNESS
# ============================================================

original_harness = directory / (
    "phase12_7_failure_assessment_"
    "20261215_224705_713.py"
)

harness_raw = original_harness.read_bytes()
code = harness_raw.decode("utf-8-sig").replace("\r\n", "\n")

def replace_once(old, new):
    global code
    assert code.count(old) == 1, repr(old)
    code = code.replace(old, new, 1)

loader = '''
import types

candidate_path = Path(__CANDIDATE_PATH__)
candidate_raw = candidate_path.read_bytes()

assert sha(candidate_raw) == __CANDIDATE_HASH__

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
'''

loader = loader.replace(
    "__CANDIDATE_PATH__", repr(str(candidate))
).replace(
    "__CANDIDATE_HASH__", repr(sha(candidate_raw))
)

replace_once(
    "from backend.server.routes import workspace_autosave as routes",
    loader
)

# ============================================================
# 5. EXTEND FAILURE QUALIFICATION
# ============================================================

extra = r'''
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

            assert restore(sid).status_code == 200

            check(
                "F28 Recovery journals cleaned and independent session preserved",
                not list(data_root.rglob(".lc_recovery_v1_*.json"))
                and snapshot(session_path(independent)) == independent_before
                and restored_text(restore(independent)) == "Independent article"
            )

'''

replace_once(
    "assert not isolated.exists()",
    extra + "\nassert not isolated.exists()"
)

replace_once(
    "assert len(results) == 20",
    "assert len(results) == 28"
)

replace_once(
    "for i in range(1, 21)",
    "for i in range(1, 29)"
)

replace_once(
    '"PHASE12_7_FAILURE_ASSESSMENT_" + stamp',
    '"PHASE12_7_RECOVERY_QUALIFICATION_" + stamp'
)

replace_once(
    '"PASS_FAILURE_RESILIENCE_ASSESSMENT"',
    '"PASS_TRANSACTION_RECOVERY_CANDIDATE"'
)

replace_once(
    '"phase": "12.7",',
    '''"phase": "12.7",
    "assessment_report": ''' + repr(assessment_path.name) + ''',
    "assessment_report_sha256": ''' + repr(sha(assessment_path.read_bytes())) + ''',
    "candidate_path": ''' + repr(str(candidate)) + ''',
    "candidate_sha256": ''' + repr(sha(candidate_raw)) + ''',
    "installed_route_sha256": ''' + repr(sha(raw)) + ''',
    "candidate_installed": False,
    "expected_checks": 28,'''
)

code += '''

if failed or passed != 28:
    raise SystemExit(1)

print("Cumulative successful checks:", 956 + passed)
print("Recovery candidate installation: READY")
'''

compile(code, "phase12_7_recovery_qualification", "exec")

harness = directory / (
    "phase12_7_recovery_qualification_" + stamp + ".py"
)

with harness.open("x", encoding="utf-8") as handle:
    handle.write(code)

passed("Complete 28-check qualification harness prepared")

print("HARNESS:", harness)
print("HARNESS SHA256:", sha(harness.read_bytes()))

verify_protected()

try:
    exec(
        compile(code, str(harness), "exec"),
        {
            "__name__":"__main__",
            "__file__":str(harness)
        }
    )
finally:
    verify_protected()
    assert route.read_bytes() == raw
    assert original_harness.read_bytes() == harness_raw
    assert candidate.read_bytes() == candidate_raw

    passed("Installed application remains unchanged")

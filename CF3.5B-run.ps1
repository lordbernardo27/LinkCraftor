& {
    $ErrorActionPreference = "Stop"
    $env:PYTHONIOENCODING = "utf-8"
    @'
import ast, os, sys, hashlib, tempfile, subprocess
from pathlib import Path

project = Path.cwd().resolve()
target = project / "backend/server/stores/source_lifecycle_control.py"
original_bytes = target.read_bytes()
original_stat = target.stat()
original = original_bytes.decode("utf-8-sig")
tree = ast.parse(original)
functions = {n.name:n for n in tree.body if isinstance(n, ast.FunctionDef)}
required = {"register_or_update_source", "editor_delete_source", "_plan_source_version_registration_v1"}
helper_name = "_validate_source_document_membership_v1"
assert required <= functions.keys() and helper_name not in functions, "Unexpected installed implementation state"
helper = """
def _validate_source_document_membership_v1(*, registry, source_key, document_ids):
    # Workspace-scoped ownership; source membership may precede version registration.
    if document_ids is None:
        document_ids = []
    if not isinstance(document_ids, list) or any(
        not isinstance(v, str) or not v or v != v.strip() for v in document_ids
    ):
        raise ValueError("INVALID_SOURCE_DOCUMENT_MEMBERSHIP")
    requested = sorted(set(document_ids))
    if not isinstance(registry, dict):
        raise ValueError("INVALID_LIFECYCLE_REGISTRY")
    sources = registry.get("sources")
    if not isinstance(sources, dict):
        raise ValueError("INVALID_LIFECYCLE_SOURCE_REGISTRY")
    requested_set = set(requested)
    for owner_key, owner in sources.items():
        if not isinstance(owner, dict):
            raise ValueError("INVALID_SOURCE_MEMBERSHIP_OWNER")
        members = owner.get("document_ids", [])
        if not isinstance(members, list) or any(
            not isinstance(v, str) or not v or v != v.strip() for v in members
        ) or len(set(members)) != len(members):
            raise ValueError("INVALID_EXISTING_SOURCE_MEMBERSHIP")
        if owner_key == source_key:
            continue
        if requested_set.intersection(members):
            raise ValueError("DOCUMENT_MEMBERSHIP_OWNED_BY_ANOTHER_SOURCE")
        versions = owner.get("versions", [])
        if not isinstance(versions, list):
            raise ValueError("INVALID_VERSION_OWNER_REGISTRY")
        for version in versions:
            if not isinstance(version, dict):
                raise ValueError("INVALID_VERSION_OWNER_RECORD")
            version_members = _validate_version_document_ids_v1(version.get("document_ids"))
            if requested_set.intersection(version_members):
                raise ValueError("DOCUMENT_VERSION_OWNED_BY_ANOTHER_SOURCE")
    return requested
"""
validation = "    document_ids = _validate_source_document_membership_v1(registry=registry, source_key=key, document_ids=document_ids)"
positions = []
for name in ("register_or_update_source", "editor_delete_source"):
    matches = [n for n in functions[name].body if isinstance(n, ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id=="key" and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name) and n.value.func.id=="_source_key"]
    assert len(matches)==1, name + ": ambiguous source key anchor"
    positions.append(matches[0].end_lineno)
planner = functions["_plan_source_version_registration_v1"]
matches = [n for n in planner.body if isinstance(n, ast.If) and isinstance(n.test, ast.Compare) and isinstance(n.test.left, ast.Name) and n.test.left.id=="reusable" and len(n.test.ops)==1 and isinstance(n.test.ops[0], ast.IsNot) and len(n.test.comparators)==1 and isinstance(n.test.comparators[0], ast.Constant) and n.test.comparators[0].value is None and any(isinstance(s, ast.Return) and isinstance(s.value, ast.Dict) and any(isinstance(k, ast.Constant) and k.value=="action" and isinstance(v, ast.Constant) and v.value=="REUSED" for k,v in zip(s.value.keys,s.value.values)) for s in n.body)]
assert len(matches)==1, "Ambiguous version reuse anchor"
positions.append(matches[0].lineno-1)
newline = "\r\n" if "\r\n" in original else "\n"
lines = original.splitlines(keepends=True)
for i in sorted(positions, reverse=True):
    lines.insert(i, validation + newline)
candidate = "".join(lines).rstrip() + newline*2 + helper.replace("\n",newline) + newline
compile(candidate, str(target), "exec")
newtree = ast.parse(candidate)
newfuncs = {n.name:n for n in newtree.body if isinstance(n, ast.FunctionDef)}
assert set(newfuncs)-set(functions)=={helper_name}
assert set(functions)<=set(newfuncs)
assert {n for n in functions if ast.dump(functions[n])!=ast.dump(newfuncs[n])}==required
# Verify all other top-level statements are untouched.
assert [ast.dump(n) for n in tree.body if not isinstance(n,ast.FunctionDef)] == [ast.dump(n) for n in newtree.body if not isinstance(n,ast.FunctionDef)]
print("PASS | Structural anchors verified; exactly three existing functions and one new helper")

def inventory():
    data=project / "backend/server/data"
    return {p:(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mtime_ns) for name in ("source_lifecycle_controls","universal_unified_content_documents","universal_article_body_store","uploaded_document_unified_content") for p in (data/name).rglob("*") if p.is_file()}

before=inventory()
print("Production evidence captured:",len(before))
backup=Path(tempfile.mkdtemp(prefix="linkcraftor_cf35b_backup_"))/target.name
backup.write_bytes(original_bytes)
print("Backup:",backup)

def publish(payload):
    fd,name=tempfile.mkstemp(prefix=".cf35b_",suffix=".tmp",dir=target.parent)
    staged=Path(name)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(payload); f.flush(); os.fsync(f.fileno())
        os.replace(staged,target)
    finally:
        staged.unlink(missing_ok=True)

candidate_bytes=candidate.encode("utf-8-sig" if original_bytes.startswith(b"\xef\xbb\xbf") else "utf-8")

regression = 'import copy\nimport hashlib\nimport tempfile\n\nfrom pathlib import Path\nfrom unittest.mock import patch\n\nfrom backend.server.stores import (\n    source_lifecycle_control as lc,\n)\n\npassed = 0\n\ndef check(label, condition):\n\n    global passed\n\n    if not condition:\n        raise RuntimeError("FAIL | " + label)\n\n    passed += 1\n    print("PASS |", label, flush=True)\n\ndef digest(value):\n\n    return hashlib.sha256(\n        value.encode("utf-8")\n    ).hexdigest()\n\ndef doc(value):\n\n    return "uucd_" + value * 32\n\nwith tempfile.TemporaryDirectory(\n    prefix="linkcraftor_cf35b_regression_"\n) as temporary:\n\n    root = Path(temporary).resolve()\n\n    registry_dir = (\n        root\n        / "backend/server/data/source_lifecycle_controls"\n    )\n\n    with patch.object(\n        lc,\n        "LIFECYCLE_CONTROL_DIR",\n        registry_dir,\n    ):\n\n        def identity(ws, source):\n\n            return {\n                "workspace_id": ws,\n                "source_type": "uploaded_document",\n                "source_id": source,\n            }\n\n        def register(ws, source, members):\n\n            return lc.register_or_update_source(\n                **identity(ws, source),\n                document_ids=members,\n            )\n\n        def update(ws, source, members, content):\n\n            return lc.update_source_version(\n                **identity(ws, source),\n                document_ids=members,\n                content_hash=content,\n            )\n\n        def delete(ws, source, members=None):\n\n            return lc.editor_delete_source(\n                **identity(ws, source),\n                document_ids=members,\n                reason="Isolated regression",\n            )\n\n        def source(ws, source_id):\n\n            return lc.load_lifecycle_control(\n                ws\n            )["sources"][\n                lc._source_key(\n                    "uploaded_document",\n                    source_id,\n                )\n            ]\n\n        def state(ws):\n\n            path = lc.lifecycle_control_path(ws)\n\n            if not path.exists():\n                return None\n\n            return (\n                path.read_bytes(),\n                path.stat().st_mtime_ns,\n            )\n\n        def ready(ws, source_id, member, content):\n\n            return lc.evaluate_source_semantic_readiness(\n                **identity(ws, source_id),\n                document_id=member,\n                content_hash=content,\n            )\n\n        def seed(ws, source_id, members, content):\n\n            register(ws, source_id, members)\n\n            lc.authorize_source(\n                **identity(ws, source_id),\n                authorization_basis="cf35b_regression",\n            )\n\n            result = update(\n                ws,\n                source_id,\n                members,\n                content,\n            )\n\n            lc.authorize_semantic_processing(\n                **identity(ws, source_id),\n            )\n\n            return result\n\n        def reject(label, ws, operation, error):\n\n            before = state(ws)\n\n            try:\n\n                operation()\n\n            except ValueError as exc:\n\n                check(\n                    label + ": expected rejection",\n                    str(exc) == error,\n                )\n\n            else:\n\n                raise RuntimeError(\n                    "FAIL | " + label\n                    + ": conflicting operation accepted"\n                )\n\n            check(\n                label + ": registry unchanged",\n                state(ws) == before,\n            )\n\n        print("\\n--- B.1 SHARED INPUT VALIDATION ---")\n\n        invalid_inputs = (\n            ("blank", [""]),\n            ("whitespace", ["   "]),\n            ("non-string", [123]),\n            ("padded", [" " + doc("a")]),\n            ("string container", doc("a")),\n            ("tuple container", (doc("a"),)),\n            ("mapping container", {"id": doc("a")}),\n        )\n\n        for label, members in invalid_inputs:\n\n            ws = "ws_cf35b_invalid"\n\n            reject(\n                "Registration invalid " + label,\n                ws,\n                lambda: register(\n                    ws,\n                    "source_a",\n                    members,\n                ),\n                "INVALID_SOURCE_DOCUMENT_MEMBERSHIP",\n            )\n\n            reject(\n                "Deletion invalid " + label,\n                ws,\n                lambda: delete(\n                    ws,\n                    "source_a",\n                    members,\n                ),\n                "INVALID_SOURCE_DOCUMENT_MEMBERSHIP",\n            )\n\n        ws = "ws_cf35b_empty"\n\n        register(ws, "empty_source", None)\n\n        check(\n            "Optional source membership remains supported",\n            source(ws, "empty_source")["document_ids"]\n            == [],\n        )\n\n        register(\n            ws,\n            "empty_source",\n            [doc("a"), doc("a")],\n        )\n\n        check(\n            "Source-level repeated IDs remain deduplicated",\n            source(ws, "empty_source")["document_ids"]\n            == [doc("a")],\n        )\n\n        print("\\n--- B.2 SOURCE OWNERSHIP CORRECTION ---")\n\n        ws = "ws_cf35b_source_owner"\n\n        seed(\n            ws,\n            "owner_a",\n            [doc("a")],\n            digest("owner a"),\n        )\n\n        reject(\n            "CF3-F06 foreign registered ownership",\n            ws,\n            lambda: register(\n                ws,\n                "owner_b",\n                [doc("a")],\n            ),\n            "DOCUMENT_MEMBERSHIP_OWNED_BY_ANOTHER_SOURCE",\n        )\n\n        register(\n            ws,\n            "owner_b",\n            [doc("b")],\n        )\n\n        reject(\n            "Existing second source cannot claim foreign member",\n            ws,\n            lambda: register(\n                ws,\n                "owner_b",\n                [doc("a"), doc("c")],\n            ),\n            "DOCUMENT_MEMBERSHIP_OWNED_BY_ANOTHER_SOURCE",\n        )\n\n        check(\n            "Original source ownership retained",\n            source(ws, "owner_a")["document_ids"]\n            == [doc("a")],\n        )\n\n        check(\n            "Rejected mixed membership adds no partial members",\n            source(ws, "owner_b")["document_ids"]\n            == [doc("b")],\n        )\n\n        print("\\n--- B.3 VERSION OWNERSHIP CORRECTION ---")\n\n        ws = "ws_cf35b_pending_owner"\n\n        register(\n            ws,\n            "pending_owner",\n            [doc("c")],\n        )\n\n        reject(\n            "CF3-F07 foreign unversioned ownership",\n            ws,\n            lambda: update(\n                ws,\n                "different_owner",\n                [doc("c")],\n                digest("foreign version"),\n            ),\n            "DOCUMENT_MEMBERSHIP_OWNED_BY_ANOTHER_SOURCE",\n        )\n\n        result = update(\n            ws,\n            "pending_owner",\n            [doc("c")],\n            digest("valid pending version"),\n        )\n\n        check(\n            "Legitimate owner can complete version registration",\n            result["version_action"]\n            == "VERSION_REGISTERED",\n        )\n\n        reject(\n            "Original foreign version ownership protection retained",\n            ws,\n            lambda: update(\n                ws,\n                "different_owner",\n                [doc("c")],\n                digest("foreign version"),\n            ),\n            "DOCUMENT_VERSION_OWNED_BY_ANOTHER_SOURCE",\n        )\n\n        print("\\n--- B.4 EDITOR DELETION CORRECTION ---")\n\n        ws = "ws_cf35b_delete_owner"\n\n        seed(\n            ws,\n            "owner_a",\n            [doc("a")],\n            digest("first owner"),\n        )\n\n        seed(\n            ws,\n            "owner_b",\n            [doc("b")],\n            digest("second owner"),\n        )\n\n        reject(\n            "CF3-F08 foreign Editor deletion membership",\n            ws,\n            lambda: delete(\n                ws,\n                "owner_b",\n                [doc("a")],\n            ),\n            "DOCUMENT_MEMBERSHIP_OWNED_BY_ANOTHER_SOURCE",\n        )\n\n        reject(\n            "Unknown deleted source cannot claim foreign membership",\n            ws,\n            lambda: delete(\n                ws,\n                "unknown_owner",\n                [doc("a")],\n            ),\n            "DOCUMENT_MEMBERSHIP_OWNED_BY_ANOTHER_SOURCE",\n        )\n\n        check(\n            "Rejected deletion preserves source active status",\n            source(ws, "owner_b")["status"]\n            == "active",\n        )\n\n        check(\n            "Rejected deletion preserves semantic eligibility",\n            ready(\n                ws,\n                "owner_b",\n                doc("b"),\n                digest("second owner"),\n            )["eligible"] is True,\n        )\n\n        delete(\n            ws,\n            "owner_b",\n            [doc("b")],\n        )\n\n        check(\n            "Valid Editor deletion remains supported",\n            source(ws, "owner_b")["status"]\n            == "deleted",\n        )\n\n        check(\n            "Valid deletion preserves original membership",\n            source(ws, "owner_b")["document_ids"]\n            == [doc("b")],\n        )\n\n        check(\n            "Deleted source is semantically excluded",\n            ready(\n                ws,\n                "owner_b",\n                doc("b"),\n                digest("second owner"),\n            )["eligible"] is False,\n        )\n\n        check(\n            "Other source remains active and eligible",\n            ready(\n                ws,\n                "owner_a",\n                doc("a"),\n                digest("first owner"),\n            )["eligible"] is True,\n        )\n\n        reject(\n            "Deleted source membership remains reserved",\n            ws,\n            lambda: register(\n                ws,\n                "owner_c",\n                [doc("b")],\n            ),\n            "DOCUMENT_MEMBERSHIP_OWNED_BY_ANOTHER_SOURCE",\n        )\n\n        print("\\n--- B.5 COMBINED MEMBERSHIP REGRESSION ---")\n\n        ws = "ws_cf35b_multi"\n\n        first = [doc("1"), doc("2")]\n        second = [doc("3"), doc("4")]\n\n        h1 = digest("first multi-member version")\n        h2 = digest("second multi-member version")\n\n        seed(\n            ws,\n            "multi_source",\n            first,\n            h1,\n        )\n\n        initial = copy.deepcopy(\n            source(ws, "multi_source")\n        )\n\n        check(\n            "Valid multi-document source membership preserved",\n            set(initial["document_ids"]) == set(first),\n        )\n\n        check(\n            "Valid multi-document version membership preserved",\n            set(initial["versions"][0]["document_ids"])\n            == set(first),\n        )\n\n        for member in first:\n\n            check(\n                "Current member initially eligible: " + member,\n                ready(\n                    ws,\n                    "multi_source",\n                    member,\n                    h1,\n                )["eligible"] is True,\n            )\n\n        before = state(ws)\n\n        repeated = update(\n            ws,\n            "multi_source",\n            list(reversed(first)),\n            h1,\n        )\n\n        check(\n            "Equivalent membership retry reuses version",\n            repeated["version_action"] == "REUSED",\n        )\n\n        check(\n            "Equivalent membership retry rewrites no registry",\n            state(ws) == before,\n        )\n\n        reject(\n            "Duplicate version membership",\n            ws,\n            lambda: update(\n                ws,\n                "multi_source",\n                [first[0], first[0]],\n                h1,\n            ),\n            "DUPLICATE_VERSION_DOCUMENT_MEMBERSHIP",\n        )\n\n        reject(\n            "Immutable membership reduction",\n            ws,\n            lambda: update(\n                ws,\n                "multi_source",\n                [first[0]],\n                h1,\n            ),\n            "CONTENT_VERSION_MEMBERSHIP_CONFLICT",\n        )\n\n        reject(\n            "Immutable membership expansion",\n            ws,\n            lambda: update(\n                ws,\n                "multi_source",\n                first + [doc("5")],\n                h1,\n            ),\n            "CONTENT_VERSION_MEMBERSHIP_CONFLICT",\n        )\n\n        reject(\n            "Cross-version document reuse",\n            ws,\n            lambda: update(\n                ws,\n                "multi_source",\n                [first[0]],\n                h2,\n            ),\n            "DOCUMENT_VERSION_CONTENT_CONFLICT",\n        )\n\n        result = update(\n            ws,\n            "multi_source",\n            second,\n            h2,\n        )\n\n        check(\n            "Independent new version accepted",\n            result["version_action"]\n            == "VERSION_REGISTERED",\n        )\n\n        current = source(ws, "multi_source")\n\n        check(\n            "All four source memberships preserved",\n            set(current["document_ids"])\n            == set(first + second),\n        )\n\n        check(\n            "Historical version evidence unchanged",\n            current["versions"][0]\n            == initial["versions"][0],\n        )\n\n        check(\n            "Exactly two independent versions retained",\n            len(current["versions"]) == 2,\n        )\n\n        for member in first:\n\n            result = ready(\n                ws,\n                "multi_source",\n                member,\n                h1,\n            )\n\n            check(\n                "Historical member excluded: " + member,\n                result["eligible"] is False\n                and result["version_role"] == "HISTORICAL",\n            )\n\n        for member in second:\n\n            result = ready(\n                ws,\n                "multi_source",\n                member,\n                h2,\n            )\n\n            check(\n                "Current member eligible: " + member,\n                result["eligible"] is True\n                and result["version_role"] == "CURRENT",\n            )\n\n        before = state(ws)\n\n        retry = update(\n            ws,\n            "multi_source",\n            first,\n            h1,\n        )\n\n        check(\n            "Historical retry remains historical",\n            retry["version_action"] == "REUSED"\n            and retry["version_role"] == "HISTORICAL",\n        )\n\n        check(\n            "Historical retry rewrites no registry",\n            state(ws) == before,\n        )\n\n        reject(\n            "Historical member remains owned by original source",\n            ws,\n            lambda: register(\n                ws,\n                "another_source",\n                [first[0]],\n            ),\n            "DOCUMENT_MEMBERSHIP_OWNED_BY_ANOTHER_SOURCE",\n        )\n\n        lc.disconnect_source(\n            **identity(ws, "multi_source"),\n            reason="Isolated lifecycle regression",\n        )\n\n        reject(\n            "Disconnected membership remains reserved",\n            ws,\n            lambda: register(\n                ws,\n                "another_source",\n                [second[0]],\n            ),\n            "DOCUMENT_MEMBERSHIP_OWNED_BY_ANOTHER_SOURCE",\n        )\n\n        check(\n            "Disconnected source remains excluded",\n            ready(\n                ws,\n                "multi_source",\n                second[0],\n                h2,\n            )["eligible"] is False,\n        )\n\n        print("\\n--- WORKSPACE ISOLATION ---")\n\n        for ws in (\n            "ws_cf35b_isolation_a",\n            "ws_cf35b_isolation_b",\n        ):\n\n            seed(\n                ws,\n                "same_source",\n                [doc("9")],\n                digest("isolated content"),\n            )\n\n            check(\n                "Independent workspace ownership: " + ws,\n                ready(\n                    ws,\n                    "same_source",\n                    doc("9"),\n                    digest("isolated content"),\n                )["eligible"] is True,\n            )\n\n        check(\n            "Workspace registries remain physically independent",\n            lc.lifecycle_control_path(\n                "ws_cf35b_isolation_a"\n            ) != lc.lifecycle_control_path(\n                "ws_cf35b_isolation_b"\n            ),\n        )\n\n        check(\n            "All registry artifacts isolated",\n            all(\n                path.resolve().is_relative_to(root)\n                for path in registry_dir.rglob("*")\n                if path.is_file()\n            ),\n        )\n\n        check(\n            "No unresolved temporary staging files",\n            not list(registry_dir.rglob("*.tmp")),\n        )\n\nprint("REGRESSION_ASSERTIONS=" + str(passed))\nprint("STATUS: CF3_5B_TARGETED_REGRESSION_PASSED")'

installed=False
try:
    assert target.read_bytes()==original_bytes, "Source changed after baseline"
    publish(candidate_bytes)
    installed=True
    print("PASS | Patch installed")
    result=subprocess.run([sys.executable,"-B","-c",regression],cwd=str(project),capture_output=True,text=True,encoding="utf-8",env={**os.environ,"PYTHONIOENCODING":"utf-8"})
    print(result.stdout)
    if result.stderr: print(result.stderr)
    assert result.returncode==0 and "STATUS: CF3_5B_TARGETED_REGRESSION_PASSED" in result.stdout, "Regression failed"
    counts=[int(s.split("=",1)[1]) for s in result.stdout.splitlines() if s.startswith("REGRESSION_ASSERTIONS=")]
    assert len(counts)==1 and counts[0]>0
    assert inventory()==before,"Production evidence changed"
    assert target.read_bytes()==candidate_bytes,"Installed candidate mismatch"
except BaseException:
    if installed:
        publish(original_bytes)
        os.utime(target,ns=(original_stat.st_atime_ns,original_stat.st_mtime_ns))
        assert target.read_bytes()==original_bytes
        print("ROLLBACK: Original implementation restored")
    raise
passed=counts[0]
print("PASS | Production evidence unchanged; exact candidate retained")
print("Successful targeted regression assertions:",passed)
print("CF3-F06 through CF3-F09: CORRECTED_AND_REGRESSION_VERIFIED")
print("Implementation files modified in this step: 1")
print("Existing functions modified in this step: 3")
print("New functions introduced in this step: 1")
print("New modules created: 0")
print("Production data modifications: 0")
print("Successful CF3 assertions including regression:",1035+passed)
print("Successful Part C assertions including regression:",3322+passed)
print("Previously certified CF3 assertions: 980")
print("Previously certified Part C assertions: 3267")
print("STATUS: CF3_5B_CONSOLIDATED_CORRECTION_PASSED")
print("NEXT: CF3_5C_FINAL_MEMBERSHIP_CERTIFICATION")
print("PRODUCTION ACTIVATION: NO-GO")

'@ | python -B -
    if ($LASTEXITCODE -ne 0) { throw "CF3.5B correction requires review." }
}

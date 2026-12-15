& {
    $ErrorActionPreference = "Stop"
    Set-Location "C:\Users\HP\Documents\LinkCraftor"

@'
import ast
import copy
import json
import hashlib
import tempfile
import types
import os

from pathlib import Path
from datetime import datetime

ROOT = Path.cwd().resolve()
SERVER = ROOT / "backend/server"

PACKAGE = (
    SERVER / "universal_unified_content_document"
)

DIRECTORY = ROOT / "qualification_evidence/part3"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

BASELINE = DIRECTORY / (
    "LC_PART3_CORRECTION_A1_EVIDENCE_"
    "20261215_000213_206252.json"
)

TARGET = PACKAGE / "uucd_corpus_deduplication_v1.py"

REPORT = DIRECTORY / (
    "LC_PART3_CORRECTION_A2_REPORT_" + STAMP + ".json"
)

RESULTS = []

def require(condition, message):
    if not condition:
        raise AssertionError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def check(label, operation):
    try:
        detail = operation()
        RESULTS.append({
            "status": "PASS",
            "label": label,
            "detail": detail,
        })
        print("[PASS]", label)
        return detail
    except Exception as exc:
        RESULTS.append({
            "status": "FAIL",
            "label": label,
            "detail": str(exc),
        })
        print("[FAIL]", label, "|", str(exc))
        raise

print("=" * 72)
print("PART 3 - CORRECTION A2")
print("NATIVE UUCD CORPUS DEDUPLICATION")
print("=" * 72)

require(BASELINE.is_file(), "A1 evidence unavailable")

baseline = json.loads(
    BASELINE.read_text(encoding="utf-8-sig")
)

require(
    baseline["decision"]
    == "DEDUPLICATION_CORRECTION_EVIDENCE_READY",
    "A1 qualification incomplete",
)

require(
    not baseline["record_integrity_errors"],
    "Unresolved corpus integrity errors",
)

for filename, expected in (
    baseline["source_fingerprints"].items()
):
    path = Path(filename).resolve()

    require(
        path.is_relative_to(SERVER.resolve()),
        "Unexpected source location",
    )

    require(
        path.is_file() and sha(path) == expected,
        "Qualified application source changed: " + str(path),
    )

print("[PASS] A1 source baseline preserved")

require(
    not TARGET.exists(),
    "Deduplication module already exists; "
    "refusing to overwrite existing authority",
)

SOURCE = r'''
from __future__ import annotations

import hashlib
import json
import re

from collections import defaultdict
from copy import deepcopy
from pathlib import Path
from typing import Iterable, Mapping, Any

from backend.server.universal_unified_content_document.uucd_persistence_v1 import (
    verify_persisted_record_integrity_v1,
)

from backend.server.universal_article_body_store.body_store_manager_v1 import (
    verify_stored_body,
)

UUCD_CORPUS_DEDUPLICATION_VERSION = (
    "uucd_corpus_deduplication_v1"
)


class UUCDCorpusDeduplicationError(ValueError):
    pass


def _require_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise UUCDCorpusDeduplicationError(
            "Invalid " + field
        )
    return value


def _require_workspace(workspace_id):
    workspace_id = _require_text(
        workspace_id, "workspace_id"
    )
    if not re.fullmatch(
        r"ws_[A-Za-z0-9_-]+", workspace_id
    ):
        raise UUCDCorpusDeduplicationError(
            "Invalid workspace identity"
        )
    return workspace_id


def _group_identity(workspace_id, content_hash):
    identity = json.dumps(
        [workspace_id, content_hash],
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return "content_" + hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()


def _verify_record(record, workspace_id, project_root):

    if not isinstance(record, Mapping):
        raise UUCDCorpusDeduplicationError(
            "Canonical UUCD record required"
        )

    if record.get("workspace_id") != workspace_id:
        raise UUCDCorpusDeduplicationError(
            "Foreign workspace record"
        )

    if (
        record.get("schema_version")
        != "universal_unified_content_document_v2"
    ):
        raise UUCDCorpusDeduplicationError(
            "Unsupported canonical UUCD schema"
        )

    if record.get("body_status") != "STORED_AND_VERIFIED":
        raise UUCDCorpusDeduplicationError(
            "Unverified article body"
        )

    if "content_body" in record:
        raise UUCDCorpusDeduplicationError(
            "Permanent record must remain bodyless"
        )

    content_hash = _require_text(
        record.get("content_hash"),
        "content_hash",
    )

    if not re.fullmatch(r"[a-f0-9]{64}", content_hash):
        raise UUCDCorpusDeduplicationError(
            "Invalid content fingerprint"
        )

    document_id = _require_text(
        record.get("document_id"),
        "document_id",
    )

    expected_ref = (
        "backend/server/data/"
        "universal_unified_content_documents/"
        + workspace_id
        + "/documents/"
        + document_id
        + ".json"
    )

    if record.get("content_ref") != expected_ref:
        raise UUCDCorpusDeduplicationError(
            "Noncanonical document reference"
        )

    root = Path(project_root).resolve()

    expected_directory = (
        root / "backend/server/data/"
        "universal_unified_content_documents"
        / workspace_id / "documents"
    ).resolve()

    path = (root / expected_ref).resolve()

    if not path.is_relative_to(expected_directory):
        raise UUCDCorpusDeduplicationError(
            "Document reference escaped workspace"
        )

    if not path.is_file():
        raise UUCDCorpusDeduplicationError(
            "Permanent UUCD record unavailable"
        )

    disk = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    if disk != dict(record):
        raise UUCDCorpusDeduplicationError(
            "Record differs from permanent authority"
        )

    verify_persisted_record_integrity_v1(record)

    result = verify_stored_body(
        project_root=root,
        workspace_id=workspace_id,
        body_ref=record["body_ref"],
        expected_content_hash=content_hash,
        expected_body_length=record["body_length"],
        expected_body_word_count=record["body_word_count"],
    )

    if result.get("verification_status") != "VERIFIED":
        raise UUCDCorpusDeduplicationError(
            "Physical body verification failed"
        )


def build_verified_content_corpus_v1(
    records: Iterable[Mapping[str, Any]],
    *,
    workspace_id: str,
    project_root: str | Path,
) -> dict[str, Any]:
    """Group verified identical bodies without merging source identities.

    This inventory does not grant semantic processing authority,
    select active generations, or authorize downstream execution.
    """

    workspace_id = _require_workspace(workspace_id)

    groups = defaultdict(list)
    document_ids = set()
    source_versions = set()

    for record in records:

        _verify_record(
            record,
            workspace_id,
            project_root,
        )

        document_id = record["document_id"]

        if document_id in document_ids:
            raise UUCDCorpusDeduplicationError(
                "Repeated physical document identity"
            )

        source_type = _require_text(
            record.get("source_type"), "source_type"
        )

        source_id = _require_text(
            record.get("source_id"), "source_id"
        )

        identity = (
            source_type,
            source_id,
            record["content_hash"],
        )

        if identity in source_versions:
            raise UUCDCorpusDeduplicationError(
                "Repeated logical source version"
            )

        document_ids.add(document_id)
        source_versions.add(identity)

        member = {
            "document_id": document_id,
            "source_type": source_type,
            "source_id": source_id,
            "source_identity": deepcopy(
                record["source_identity"]
            ),
            "content_ref": record["content_ref"],
            "body_ref": record["body_ref"],
            "content_hash": record["content_hash"],
            "canonical_url": record.get("canonical_url"),
            "title": record.get("title"),
            "h1": record.get("h1"),
            "headings": deepcopy(record.get("headings")),
            "structure": deepcopy(record.get("structure")),
            "lifecycle": deepcopy(record.get("lifecycle")),
            "versioning": deepcopy(record.get("versioning")),
            "provenance": deepcopy(record.get("provenance")),
            "processing_authority_granted": False,
        }

        groups[record["content_hash"]].append(member)

    corpus = []

    for content_hash in sorted(groups):

        members = sorted(
            groups[content_hash],
            key=lambda item: (
                item["source_type"],
                item["source_id"],
                item["document_id"],
            ),
        )

        corpus.append({
            "content_group_id": _group_identity(
                workspace_id,
                content_hash,
            ),
            "content_hash": content_hash,
            "member_count": len(members),
            "members": members,
            "representative_body_ref":
                members[0]["body_ref"],
            "representative_grants_processing_authority":
                False,
        })

    return {
        "schema_version": "verified_content_corpus_v1",
        "engine_version":
            UUCD_CORPUS_DEDUPLICATION_VERSION,
        "workspace_id": workspace_id,
        "status": "VERIFIED_CONTENT_CORPUS_COMPLETE",
        "source_record_count": len(document_ids),
        "unique_content_count": len(corpus),
        "redundant_content_count":
            len(document_ids) - len(corpus),
        "duplicate_group_count": sum(
            group["member_count"] > 1
            for group in corpus
        ),
        "groups": corpus,
        "source_records_deleted": False,
        "semantic_processing_authorized": False,
        "runtime_executed": False,
    }


def load_verified_workspace_content_corpus_v1(
    *,
    workspace_id: str,
    project_root: str | Path,
) -> dict[str, Any]:

    workspace_id = _require_workspace(workspace_id)
    root = Path(project_root).resolve()

    store_root = (
        root / "backend/server/data/"
        "universal_unified_content_documents"
    ).resolve()

    documents = (
        store_root / workspace_id / "documents"
    ).resolve()

    if not documents.is_relative_to(store_root):
        raise UUCDCorpusDeduplicationError(
            "Unsafe workspace storage path"
        )

    if not documents.is_dir():
        raise UUCDCorpusDeduplicationError(
            "Permanent workspace corpus unavailable"
        )

    def read_records():
        for path in sorted(documents.glob("*.json")):
            if path.resolve().parent != documents:
                raise UUCDCorpusDeduplicationError(
                    "Unsafe permanent record path"
                )

            yield json.loads(
                path.read_text(encoding="utf-8-sig")
            )

    return build_verified_content_corpus_v1(
        read_records(),
        workspace_id=workspace_id,
        project_root=root,
    )
'''

compiled = compile(
    SOURCE,
    str(TARGET),
    "exec",
)

candidate = types.ModuleType(
    "uucd_corpus_deduplication_candidate"
)

exec(compiled, candidate.__dict__)

print("[PASS] Candidate compiles and loads")

# ======================================================
# A - ACTUAL CORPUS QUALIFICATION
# ======================================================

WORKSPACES = baseline["workspace_populations"]
POPULATIONS = {}

def live_snapshot():
    data = SERVER / "data"
    return {
        path.relative_to(data).as_posix(): (
            path.stat().st_size,
            path.stat().st_mtime_ns,
        )
        for name in (
            "universal_unified_content_documents",
            "universal_article_body_store",
            "source_lifecycle_controls",
        )
        for path in (data / name).rglob("*")
        if path.is_file()
        and not path.name.endswith(".lock")
    }

before = live_snapshot()

for workspace, expected in WORKSPACES.items():

    def qualify_workspace(
        workspace=workspace,
        expected=expected,
    ):

        corpus = (
            candidate
            .load_verified_workspace_content_corpus_v1(
                workspace_id=workspace,
                project_root=ROOT,
            )
        )

        require(
            corpus["source_record_count"]
            == expected["verified_records"],
            "Source population changed",
        )

        require(
            corpus["unique_content_count"]
            == expected["unique_content_groups"],
            "Unique content population differs",
        )

        require(
            corpus["redundant_content_count"]
            == expected["redundant_content_instances"],
            "Redundant content population differs",
        )

        require(
            corpus["duplicate_group_count"]
            == expected["duplicate_content_groups"],
            "Duplicate group population differs",
        )

        members = [
            member
            for group in corpus["groups"]
            for member in group["members"]
        ]

        require(
            len(members)
            == corpus["source_record_count"],
            "Source membership lost",
        )

        require(
            len({
                member["document_id"]
                for member in members
            }) == len(members),
            "Duplicate physical member identity",
        )

        require(
            all(
                member["processing_authority_granted"]
                is False
                for member in members
            ),
            "Unexpected processing authorization",
        )

        result = {
            key: value
            for key, value in corpus.items()
            if key != "groups"
        }

        POPULATIONS[workspace] = result

        return result

    result = check(
        "Actual corpus: " + workspace,
        qualify_workspace,
    )

    print(json.dumps(result, indent=2))

# ======================================================
# B - GROUPING CONTRACT TESTS
# ======================================================
#
# Physical integrity was exercised above.
# These isolated tests substitute only the verification
# prerequisite to qualify grouping behavior independently.
# No installed verification function is modified.

original_verifier = candidate._verify_record

try:

    candidate._verify_record = (
        lambda record, workspace, root:
            require(
                record["workspace_id"] == workspace,
                "Foreign workspace record",
            )
    )

    WS = "ws_deduplication_fixture"

    HASH_A = hashlib.sha256(
        b"identical article body"
    ).hexdigest()

    HASH_B = hashlib.sha256(
        b"changed article body"
    ).hexdigest()

    def fixture(doc, kind, source, fingerprint):

        return {
            "workspace_id": WS,
            "document_id": doc,
            "source_type": kind,
            "source_id": source,
            "source_identity": {
                "source_record_id": source,
            },
            "content_hash": fingerprint,
            "content_ref": "synthetic/" + doc + ".json",
            "body_ref": "synthetic/" + doc + ".txt",
            "lifecycle": {
                "authorization_status": "PENDING",
            },
            "versioning": {},
            "provenance": {
                "source_id": source,
            },
        }

    fixtures = [

        fixture("a", "website", "url_a", HASH_A),

        fixture("b", "website", "url_b", HASH_A),

        fixture(
            "c", "uploaded_document", "upload_a", HASH_A
        ),

        fixture("d", "website", "url_a", HASH_B),

    ]

    untouched = copy.deepcopy(fixtures)

    def group(records):
        return candidate.build_verified_content_corpus_v1(
            records,
            workspace_id=WS,
            project_root=ROOT,
        )

    def cross_source():
        result = group(fixtures)

        require(
            result["source_record_count"] == 4,
            "Source record count differs",
        )

        require(
            result["unique_content_count"] == 2,
            "Cross-source grouping failed",
        )

        require(
            result["redundant_content_count"] == 2,
            "Duplicate accounting failed",
        )

        require(
            sorted(
                item["member_count"]
                for item in result["groups"]
            ) == [1, 3],
            "Content group sizes differ",
        )

        return True

    check(
        "Cross-source and distinct-URL grouping",
        cross_source,
    )

    def deterministic():
        require(
            group(fixtures) == group(
                list(reversed(fixtures))
            ),
            "Grouping depends on input ordering",
        )

    check(
        "Deterministic retained group representative",
        deterministic,
    )

    def preserve_history():

        result = group(fixtures)

        versions = [
            member
            for item in result["groups"]
            for member in item["members"]
            if member["source_id"] == "url_a"
        ]

        require(
            len(versions) == 2,
            "Historical content version lost",
        )

    check(
        "Different content versions preserved",
        preserve_history,
    )

    def expect_rejection(records):

        try:
            group(records)

        except ValueError:
            return True

        except AssertionError:
            return True

        raise AssertionError(
            "Invalid grouping request accepted"
        )

    check(
        "Repeated physical identity rejected",
        lambda: expect_rejection(
            fixtures + [copy.deepcopy(fixtures[0])]
        ),
    )

    duplicate_version = copy.deepcopy(fixtures[0])
    duplicate_version["document_id"] = "duplicate"

    check(
        "Repeated logical source version rejected",
        lambda: expect_rejection(
            fixtures + [duplicate_version]
        ),
    )

    foreign = copy.deepcopy(fixtures[0])
    foreign["workspace_id"] = "ws_foreign"

    check(
        "Foreign workspace grouping rejected",
        lambda: expect_rejection([foreign]),
    )

    check(
        "Workspace-specific content identity",
        lambda: require(
            candidate._group_identity(WS, HASH_A)
            != candidate._group_identity(
                "ws_foreign", HASH_A
            ),
            "Cross-workspace content identity collision",
        ),
    )

    check(
        "Original source fixtures unchanged",
        lambda: require(
            fixtures == untouched,
            "Original source records mutated",
        ),
    )

finally:
    candidate._verify_record = original_verifier

# ======================================================
# C - INSTALLATION SAFETY GATE
# ======================================================

check(
    "Live storage remains unchanged",
    lambda: require(
        live_snapshot() == before,
        "Operational storage changed",
    ),
)

for filename, expected in (
    baseline["source_fingerprints"].items()
):

    require(
        sha(Path(filename)) == expected,
        "Previously qualified source changed",
    )

require(
    not TARGET.exists(),
    "Conflicting deduplication authority appeared",
)

# Install only the tested candidate.
# No existing source files are overwritten.

payload = SOURCE.lstrip().encode("utf-8")

staging = None

try:

    with tempfile.NamedTemporaryFile(
        mode="wb",
        dir=PACKAGE,
        prefix=".dedup_candidate_",
        suffix=".tmp",
        delete=False,
    ) as handle:

        staging = Path(handle.name)

        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())

    os.link(staging, TARGET)

finally:

    if staging is not None and staging.exists():
        staging.unlink()

require(
    TARGET.read_bytes() == payload,
    "Installed source differs from tested candidate",
)

compile(
    TARGET.read_text(encoding="utf-8"),
    str(TARGET),
    "exec",
)

print("[PASS] Native deduplication component installed")
print("FILE:", TARGET)
print("SHA256:", sha(TARGET))

# ======================================================
# D - QUALIFICATION EVIDENCE
# ======================================================

output = {
    "part": "PART3_UUCD_CONVERGENCE",
    "correction": "A2",
    "substep": "3.5.7",
    "decision":
        "NATIVE_CORPUS_DEDUPLICATION_COMPONENT_QUALIFIED",
    "results": RESULTS,
    "workspace_populations": POPULATIONS,
    "installed_component": str(TARGET),
    "installed_sha256": sha(TARGET),
    "physical_corpus_integrity_tested": True,
    "synthetic_grouping_tested": True,
    "synthetic_grouping_verifier_substituted": True,
    "existing_source_files_modified": False,
    "existing_source_records_deleted": False,
    "live_storage_modified": False,
    "canonical_consumer_connection_complete": False,
    "deduplication_finally_certified": False,
    "runtime_integration_performed": False,
    "section_3_11_authorized": False,
    "production_activation_authorized": False,
}

with REPORT.open("x", encoding="utf-8") as handle:
    json.dump(output, handle, indent=2)

print("\n" + "=" * 72)
print("CORRECTION A2 RESULTS")
print("=" * 72)
print("PASS:", len(RESULTS))
print("FAIL: 0")

for workspace, result in POPULATIONS.items():

    print("\nWORKSPACE:", workspace)
    print("SOURCE RECORDS:", result["source_record_count"])
    print("UNIQUE CONTENT:", result["unique_content_count"])
    print("REDUNDANT CONTENT:", result["redundant_content_count"])
    print("DUPLICATE GROUPS:", result["duplicate_group_count"])

print("\nNATIVE COMPONENT: INSTALLED")
print("CANONICAL CONSUMER CONNECTION: PENDING")
print("3.5.7 FINAL CERTIFICATION: PENDING")
print("3.11: BLOCKED")
print("PRODUCTION ACTIVATION: NO-GO")
print("REPORT:", REPORT)
print("DECISION:", output["decision"])
print("=" * 72)

'@ | & ".\.venv\Scripts\python.exe" -B -u -
    if ($LASTEXITCODE -ne 0) {
        throw "Correction A2 stopped. Resolve failure before advancing."
    }
}

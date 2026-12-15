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

# LC_CANONICAL_CORPUS_SELECTION_V1

def _semantic_input_fingerprint_v1(member):

    # Source-neutral equivalence classification.
    # This is not authorization to reuse semantic results.

    fields = {
        "content_hash": member["content_hash"],
        "title": member.get("title"),
        "canonical_url": member.get("canonical_url"),
        "h1": member.get("h1"),
        "headings": member.get("headings"),
        "structure": member.get("structure"),
    }

    encoded = json.dumps(
        fields,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


def _select_verified_corpus_members_v1(
    corpus,
    *,
    readiness_by_document,
):

    if (
        corpus.get("schema_version")
        != "verified_content_corpus_v1"
        or corpus.get("status")
        != "VERIFIED_CONTENT_CORPUS_COMPLETE"
    ):
        raise UUCDCorpusDeduplicationError(
            "Verified content corpus required"
        )

    workspace_id = _require_workspace(
        corpus.get("workspace_id")
    )

    eligible = []
    blocked = []
    selected_groups = []
    semantic_groups = defaultdict(list)
    seen = set()

    for group in corpus["groups"]:

        group_members = []

        if group["member_count"] != len(group["members"]):
            raise UUCDCorpusDeduplicationError(
                "Content group population mismatch"
            )

        for member in group["members"]:

            document_id = member["document_id"]

            if document_id in seen:
                raise UUCDCorpusDeduplicationError(
                    "Repeated corpus document identity"
                )

            seen.add(document_id)

            if member["content_hash"] != group["content_hash"]:
                raise UUCDCorpusDeduplicationError(
                    "Content group fingerprint mismatch"
                )

            readiness = readiness_by_document.get(
                document_id
            )

            if not isinstance(readiness, Mapping):
                raise UUCDCorpusDeduplicationError(
                    "Independent source readiness unavailable"
                )

            entry = deepcopy(member)

            entry["workspace_id"] = workspace_id

            entry["content_group_id"] = (
                group["content_group_id"]
            )

            entry["source_readiness"] = deepcopy(
                readiness
            )

            # A content group cannot grant authority.
            entry["processing_authority_granted"] = False

            if (
                readiness.get("eligible") is True
                and readiness.get("readiness_status") == "READY"
            ):

                fingerprint = (
                    _semantic_input_fingerprint_v1(member)
                )

                entry["semantic_input_fingerprint"] = (
                    fingerprint
                )

                eligible.append(entry)
                group_members.append(entry)

                semantic_groups[fingerprint].append(
                    document_id
                )

            else:
                blocked.append(entry)

        if group_members:

            selected_groups.append({
                "content_group_id":
                    group["content_group_id"],
                "content_hash":
                    group["content_hash"],
                "eligible_member_count":
                    len(group_members),
                "eligible_document_ids": [
                    item["document_id"]
                    for item in group_members
                ],
                "representative_body_ref":
                    group_members[0]["body_ref"],
                "representative_document_id":
                    group_members[0]["document_id"],
                "processing_authority_granted": False,
            })

    if len(seen) != corpus["source_record_count"]:
        raise UUCDCorpusDeduplicationError(
            "Corpus membership population mismatch"
        )

    if set(readiness_by_document) != seen:
        raise UUCDCorpusDeduplicationError(
            "Readiness evidence population mismatch"
        )

    return {
        "schema_version":
            "canonical_uucd_corpus_selection_v1",

        "workspace_id": workspace_id,

        "status":
            "CANONICAL_CORPUS_SELECTION_COMPLETE",

        "source_record_count":
            corpus["source_record_count"],

        "unique_verified_content_count":
            corpus["unique_content_count"],

        "eligible_source_count": len(eligible),

        "blocked_source_count": len(blocked),

        "eligible_unique_content_count":
            len(selected_groups),

        "eligible_redundant_body_count":
            len(eligible) - len(selected_groups),

        "semantic_input_group_count":
            len(semantic_groups),

        "eligible_sources": eligible,

        "blocked_sources": blocked,

        "selected_content_groups": selected_groups,

        "semantic_input_groups": [
            {
                "semantic_input_fingerprint": key,
                "document_ids": sorted(value),
            }
            for key, value in sorted(
                semantic_groups.items()
            )
        ],

        "source_records_deleted": False,

        "semantic_result_reuse_performed": False,

        "semantic_processing_authorized": False,

        "runtime_executed": False,
    }


def load_canonical_uucd_corpus_selection_v1(
    *,
    workspace_id: str,
    project_root: str | Path,
) -> dict[str, Any]:

    # Bind lifecycle evaluation to the same native project.
    # Never combine another project's records with the
    # installed application's lifecycle registry.

    from backend.server.stores import (
        source_lifecycle_control as lifecycle,
    )

    root = Path(project_root).resolve()

    native_root = Path(__file__).resolve().parents[3]

    if root != native_root:
        raise UUCDCorpusDeduplicationError(
            "Corpus selection requires native project root"
        )

    workspace_id = _require_workspace(workspace_id)

    expected_registry = (
        root / "backend/server/data/"
        "source_lifecycle_controls"
    ).resolve()

    if (
        Path(lifecycle.LIFECYCLE_CONTROL_DIR).resolve()
        != expected_registry
    ):
        raise UUCDCorpusDeduplicationError(
            "Lifecycle registry project boundary differs"
        )

    corpus = load_verified_workspace_content_corpus_v1(
        workspace_id=workspace_id,
        project_root=root,
    )

    # Reuse native validated registry loading.
    # Read the registry once per corpus selection.

    _, registry = (
        lifecycle._load_validated_lifecycle_registry_v1(
            workspace_id=workspace_id,
        )
    )

    if registry is None:
        registry = {"sources": {}}

    readiness = {}

    for group in corpus["groups"]:

        for member in group["members"]:

            document_id = member["document_id"]

            readiness[document_id] = (
                lifecycle
                ._evaluate_source_semantic_readiness_from_registry_v1(
                    registry=registry,
                    workspace_id=workspace_id,
                    source_type=member["source_type"],
                    source_id=member["source_id"],
                    document_id=document_id,
                    content_hash=member["content_hash"],
                )
            )

    return _select_verified_corpus_members_v1(
        corpus,
        readiness_by_document=readiness,
    )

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

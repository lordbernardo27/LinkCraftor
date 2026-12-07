"""Independent Website Knowledge URL inventory storage."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

DEFAULT_ROOT = Path(
    "backend/server/data/website_knowledge_url_inventory"
)

SCHEMA = "website_knowledge_url_inventory_v2"


def _safe_workspace(workspace_id):
    value = str(workspace_id or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value):
        raise ValueError("Unsafe workspace identity")
    return value


def inventory_path(workspace_id, *, data_root=DEFAULT_ROOT):
    workspace_id = _safe_workspace(workspace_id)
    return (
        Path(data_root)
        / f"website_knowledge_urls_v2_{workspace_id}.json"
    )


def _validate(payload, workspace_id):
    import hashlib

    if not isinstance(payload, dict):
        raise ValueError("Inventory must be an object")

    if payload.get("schema_version") != SCHEMA:
        raise ValueError("Inventory schema mismatch")

    if payload.get("workspace_id") != workspace_id:
        raise ValueError("Inventory workspace mismatch")

    if payload.get("source") != "site_sources":
        raise ValueError("Inventory source mismatch")

    if payload.get("classification_authority") != (
        "website_knowledge_pipeline.url_cleaner"
    ):
        raise ValueError("Cleaner authority mismatch")

    domain = payload.get("domain")
    if not isinstance(domain, str) or not re.fullmatch(
        r"[a-z0-9.-]+", domain
    ):
        raise ValueError("Inventory domain invalid")

    items = payload.get("items")
    evidence = payload.get("rejection_evidence")
    counts = payload.get("counts")

    if not isinstance(items, list):
        raise ValueError("Inventory items invalid")
    if not isinstance(evidence, list):
        raise ValueError("Rejection evidence invalid")
    if not isinstance(counts, dict):
        raise ValueError("Inventory counts invalid")

    seen_urls = set()
    seen_occurrences = set()
    totals = {"ACCEPT": 0, "REVIEW": 0, "REJECT": 0}
    total_occurrences = 0

    def verify_occurrence(value):
        if not isinstance(value, dict):
            raise ValueError("Occurrence must be an object")

        indices = (
            value.get("source_index"),
            value.get("url_index"),
        )
        if any(
            type(index) is not int or index < 0
            for index in indices
        ):
            raise ValueError("Occurrence indices invalid")

        fingerprint = value.get("original_url_sha256")
        if not isinstance(fingerprint, str) or not re.fullmatch(
            r"[0-9a-f]{64}", fingerprint
        ):
            raise ValueError("Occurrence fingerprint invalid")

        if indices in seen_occurrences:
            raise ValueError("Duplicate source occurrence")

        seen_occurrences.add(indices)

    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Inventory record invalid")

        if (
            item.get("workspace_id") != workspace_id
            or item.get("domain") != domain
        ):
            raise ValueError("Record identity mismatch")

        decision = item.get("decision")
        if decision not in totals:
            raise ValueError("Unknown URL decision")

        if not isinstance(item.get("reason"), str) or not item["reason"]:
            raise ValueError("Missing decision reason")

        if not isinstance(item.get("category"), str):
            raise ValueError("Invalid URL category")

        url = item.get("url")
        if not isinstance(url, str) or not url:
            raise ValueError("Invalid inventory URL")

        try:
            parsed = urlsplit(url)
            valid_url = (
                parsed.scheme == "https"
                and parsed.hostname == domain
                and parsed.port is None
                and not parsed.username
                and not parsed.password
                and not parsed.fragment
                and item.get("normalized_key") == url
            )
        except ValueError:
            valid_url = False

        if not valid_url or url in seen_urls:
            raise ValueError("Canonical URL invalid or duplicated")

        seen_urls.add(url)

        occurrences = item.get("occurrences")
        if not isinstance(occurrences, list) or not occurrences:
            raise ValueError("Missing URL provenance")

        for occurrence in occurrences:
            verify_occurrence(occurrence)

        total_occurrences += len(occurrences)
        totals[decision] += 1

    for entry in evidence:
        if not isinstance(entry, dict):
            raise ValueError("Rejection record invalid")

        if entry.get("decision") != "REJECT":
            raise ValueError("Rejection decision invalid")

        if not isinstance(entry.get("reason"), str) or not entry["reason"]:
            raise ValueError("Rejection reason missing")

        verify_occurrence(entry)

    def count(name):
        value = counts.get(name, 0)
        if type(value) is not int or value < 0:
            raise ValueError("Inventory count invalid")
        return value

    if count("unique_count") != len(items):
        raise ValueError("Unique URL count mismatch")

    for decision, total in totals.items():
        if count(decision.lower() + "_count") != total:
            raise ValueError("Decision count mismatch")

    if count("duplicate_count") != total_occurrences - len(items):
        raise ValueError("Duplicate count mismatch")

    if count("unresolved_rejection_count") != len(evidence):
        raise ValueError("Rejection evidence count mismatch")

    if count("input_count") != total_occurrences + len(evidence):
        raise ValueError("Input count mismatch")

    expected_keys = {
        "input_count", "unique_count", "duplicate_count",
        "unresolved_rejection_count",
        "accept_count", "review_count", "reject_count",
    }
    if set(counts) - expected_keys:
        raise ValueError("Unexpected count fields")

    return payload


def save_inventory(payload, *, data_root=DEFAULT_ROOT):
    workspace_id = _safe_workspace(
        payload.get("workspace_id") if isinstance(payload, dict)
        else None
    )
    _validate(payload, workspace_id)

    destination = inventory_path(
        workspace_id, data_root=data_root
    )
    destination.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=destination.parent,
            prefix=destination.name + ".",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(payload, temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")

        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return destination


def load_inventory(workspace_id, *, data_root=DEFAULT_ROOT):
    workspace_id = _safe_workspace(workspace_id)
    path = inventory_path(workspace_id, data_root=data_root)

    payload = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    return _validate(payload, workspace_id)

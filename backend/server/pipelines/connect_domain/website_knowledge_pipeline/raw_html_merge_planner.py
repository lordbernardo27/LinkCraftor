"""Offline-only, fail-closed Knowledge Raw HTML merge planning."""

from __future__ import annotations

import copy
import re

from backend.server.stores.raw_website_html_store import (
    html_id_for_url_v1,
)
from backend.server.pipelines.connect_domain.website_knowledge_pipeline.html_preparation_handoff import (
    prepare_and_classify_knowledge_batch,
)


def _equivalent(a, b):
    """Ignore capture time only; preserve evidence identity."""
    if not isinstance(a, dict) or not isinstance(b, dict):
        return False
    x = copy.deepcopy(a)
    y = copy.deepcopy(b)
    x.pop("captured_at_utc", None)
    y.pop("captured_at_utc", None)
    return x == y


def plan_knowledge_raw_html_merge(
    existing_store,
    acquisition_batch,
    *,
    expected_workspace_id,
    expected_domain,
):
    """Plan a merge without touching disk, network or runtime."""
    if (
        not isinstance(expected_workspace_id, str)
        or not re.fullmatch(
            r"[A-Za-z0-9_-]+", expected_workspace_id
        )
    ):
        raise ValueError("Noncanonical workspace ID")

    if (
        not isinstance(existing_store, dict)
        or existing_store.get("version")
        != "raw_website_html_store_v1"
        or existing_store.get("workspace_id")
        != expected_workspace_id
        or not isinstance(existing_store.get("pages"), dict)
    ):
        raise ValueError("Invalid existing Raw HTML store")

    if (
        not isinstance(acquisition_batch, dict)
        or acquisition_batch.get("workspace_id")
        != expected_workspace_id
    ):
        raise ValueError("Acquisition workspace mismatch")

    current_pages = existing_store["pages"]

    for key, record in current_pages.items():
        if (
            not isinstance(key, str)
            or not isinstance(record, dict)
            or record.get("html_id") != key
            or record.get("workspace_id")
            != expected_workspace_id
            or not isinstance(record.get("url"), str)
            or html_id_for_url_v1(record["url"]) != key
        ):
            raise ValueError("Invalid existing store record")

    classification = prepare_and_classify_knowledge_batch(
        acquisition_batch,
        expected_domain=expected_domain,
    )

    if (
        not classification["complete"]
        or classification["counts"]["unresolved"] != 0
    ):
        raise ValueError("Acquisition batch not fully verified")

    results = classification["classification"]["results"]
    incoming = acquisition_batch["store_preview"]["pages"]

    # A REVIEW record is never silently persisted as ACCEPT.
    if any(
        result.get("html_decision") != "ACCEPT"
        for result in results.values()
    ):
        raise ValueError("Unapproved classification in batch")

    if set(results) != set(incoming):
        raise ValueError("Unclassified incoming Raw HTML record")

    merged = copy.deepcopy(existing_store)
    inserts = []
    duplicates = []
    conflicts = []

    for html_id in sorted(incoming):
        record = incoming[html_id]
        if html_id not in current_pages:
            merged["pages"][html_id] = copy.deepcopy(record)
            inserts.append(html_id)
        elif _equivalent(current_pages[html_id], record):
            duplicates.append(html_id)
        else:
            conflicts.append(html_id)

    if conflicts:
        raise ValueError(
            "Raw HTML ID conflict; merge denied: "
            + ", ".join(conflicts)
        )

    return {
        "contract": "knowledge_raw_html_merge_plan_offline_v1",
        "workspace_id": expected_workspace_id,
        "inserts": inserts,
        "duplicates": duplicates,
        "conflicts": conflicts,
        "planned_store": merged,
        "counts": {
            "existing": len(current_pages),
            "incoming": len(incoming),
            "inserts": len(inserts),
            "duplicates": len(duplicates),
            "total": len(merged["pages"]),
        },
        "persisted": False,
        "runtime_submitted": False,
        "downstream_dispatch_enabled": False,
        "production_ready": False,
    }

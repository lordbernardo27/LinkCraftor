"""Website Knowledge HTML classification adapter.

Uses the existing Universal Page Type Classifier.
Pure in-memory processing; no network, storage or runtime jobs.
Requires cleaned HTML from the existing HTML Cleaner.
"""

from __future__ import annotations

from collections.abc import Mapping

from backend.server.stores.universal_page_type_classifier import (
    classify_website_page_v1,
)

ALLOWED_ROUTES = {
    "website_unified_content",
    "website_commerce_store",
}


def classify_knowledge_html_record(
    record,
    *,
    cleaned_html,
):
    """Classify a validated Knowledge raw-HTML record."""
    if not isinstance(record, dict):
        raise ValueError("Invalid Raw HTML record")

    metadata = record.get("metadata")

    if not isinstance(metadata, dict):
        raise ValueError("Missing acquisition metadata")

    if (
        metadata.get("input_source")
        != "website_knowledge_url_inventory_v2"
        or metadata.get("decision")
        not in ("ACCEPT", "REVIEW")
    ):
        raise ValueError("Unapproved Knowledge provenance")

    if (
        record.get("source_type") != "website_crawl"
        or not isinstance(record.get("url"), str)
        or not record["url"]
        or not isinstance(record.get("html"), str)
        or not record["html"].strip()
    ):
        raise ValueError("Invalid acquisition record")

    if (
        not isinstance(cleaned_html, str)
        or not cleaned_html.strip()
    ):
        raise ValueError("Cleaned HTML is required")

    result = classify_website_page_v1(
        url=record.get("final_url") or record["url"],
        cleaned_html=cleaned_html,
        title=record.get("title", ""),
    )

    if not isinstance(result, dict):
        raise ValueError("Invalid classifier result")

    page_type = result.get("page_type")
    group = result.get("page_group")
    route = result.get("route")
    confidence = result.get("confidence")

    if (
        not isinstance(page_type, str)
        or not isinstance(group, str)
        or not isinstance(route, str)
        or type(confidence) not in (int, float)
        or not 0 <= confidence <= 1
    ):
        raise ValueError("Malformed classifier evidence")

    if (
        route in ALLOWED_ROUTES
        and group in ("knowledge", "commerce")
        and (
            (group == "knowledge"
             and route == "website_unified_content")
            or
            (group == "commerce"
             and route == "website_commerce_store")
        )
    ):
        decision = "ACCEPT"
        reason = "html_page_type_supported"
    else:
        decision = "REVIEW"
        reason = "html_classification_requires_review"

    return {
        "contract": "knowledge_html_classification_v1",
        "html_id": record.get("html_id"),
        "url": record["url"],
        "url_decision": metadata["decision"],
        "html_decision": decision,
        "decision_reason": reason,
        "page_type": page_type,
        "page_group": group,
        "classifier_route": route,
        "confidence": confidence,
        "classifier_reasons": result.get("reasons", []),
        "classifier_signals": result.get("signals", {}),
        "review_pending": decision == "REVIEW",
        "downstream_dispatch_enabled": False,
        "persisted": False,
    }


def classify_knowledge_batch_preview(
    batch,
    *,
    cleaned_html_by_id,
):
    """Classify an offline acquisition batch, without mutation."""
    if (
        not isinstance(batch, dict)
        or batch.get("contract")
        != "knowledge_raw_html_batch_offline_v1"
        or batch.get("persisted") is not False
        or batch.get("runtime_submitted") is not False
        or not isinstance(cleaned_html_by_id, Mapping)
    ):
        raise ValueError("Invalid offline batch contract")

    store = batch.get("store_preview")

    if not isinstance(store, dict):
        raise ValueError("Invalid store preview")

    pages = store.get("pages")

    if not isinstance(pages, dict):
        raise ValueError("Invalid Raw HTML pages")

    results = {}
    failures = {}

    for html_id, record in pages.items():
        try:
            if not isinstance(record, dict):
                raise ValueError("Invalid record")

            if (
                html_id != record.get("html_id")
                or record.get("workspace_id")
                != batch.get("workspace_id")
            ):
                raise ValueError("Record identity mismatch")

            classification = classify_knowledge_html_record(
                record,
                cleaned_html=cleaned_html_by_id.get(html_id),
            )

            results[html_id] = classification
        except Exception as exc:
            failures[html_id] = {
                "error_type": type(exc).__name__,
                "requires_review": True,
            }

    return {
        "contract": "knowledge_html_classification_batch_v1",
        "workspace_id": batch.get("workspace_id"),
        "results": results,
        "failures": failures,
        "counts": {
            "classified": len(results),
            "accepted": sum(
                x["html_decision"] == "ACCEPT"
                for x in results.values()
            ),
            "review": sum(
                x["html_decision"] == "REVIEW"
                for x in results.values()
            ),
            "errors": len(failures),
        },
        "persisted": False,
        "downstream_dispatch_enabled": False,
    }

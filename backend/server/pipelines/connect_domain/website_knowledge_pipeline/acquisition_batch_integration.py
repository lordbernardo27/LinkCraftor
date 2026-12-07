"""Offline Website Knowledge acquisition batch integration.

Builds a Raw HTML Store-compatible in-memory result.
The caller supplies a fetch operation explicitly.
No persistence, runtime submission or automatic networking.
Not a production acquisition entry point.
"""

from __future__ import annotations

from backend.server.pipelines.connect_domain.website_knowledge_pipeline.acquisition_handoff import (
    prepare_knowledge_acquisition_handoff,
)
from backend.server.pipelines.connect_domain.website_knowledge_pipeline.raw_html_compatibility import (
    build_knowledge_raw_html_record,
)


def assemble_knowledge_raw_html_batch(
    inventory,
    *,
    workspace_id,
    fetch_html,
):
    """Validate inventory and assemble compatible records in memory."""
    if not callable(fetch_html):
        raise ValueError("Explicit fetch operation required")

    handoff = prepare_knowledge_acquisition_handoff(
        inventory,
        workspace_id=workspace_id,
    )

    pages = {}
    successes = []
    failures = []

    eligible = handoff["acquire"] + handoff["inspect"]

    for item in eligible:
        url = item["url"]

        try:
            fetched = fetch_html(url, handoff["domain"])

            record = build_knowledge_raw_html_record(
                inventory,
                workspace_id=workspace_id,
                url=url,
                fetch_result=fetched,
            )

            html_id = record["html_id"]

            if html_id in pages:
                raise ValueError("Duplicate Raw HTML ID")

            record["metadata"]["review_pending"] = (
                item["decision"] == "REVIEW"
            )

            pages[html_id] = record
            successes.append({
                "url": url,
                "html_id": html_id,
                "decision": item["decision"],
            })

        except Exception as exc:
            # Fail this page without inserting incomplete HTML.
            failures.append({
                "url": url,
                "decision": item["decision"],
                "error_type": type(exc).__name__,
            })

    return {
        "contract": "knowledge_raw_html_batch_offline_v1",
        "workspace_id": workspace_id,
        "source": "website_knowledge_url_inventory_v2",
        "store_preview": {
            "version": "raw_website_html_store_v1",
            "workspace_id": workspace_id,
            "pages": pages,
        },
        "successes": successes,
        "failures": failures,
        "counts": {
            "eligible": len(eligible),
            "succeeded": len(successes),
            "failed": len(failures),
            "rejected": len(handoff["rejected"]),
            "unresolved_rejections": len(
                handoff["unresolved_rejection_evidence"]
            ),
        },
        "persisted": False,
        "runtime_submitted": False,
        "production_ready": False,
    }

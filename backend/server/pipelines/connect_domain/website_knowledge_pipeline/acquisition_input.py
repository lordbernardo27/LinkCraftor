"""Independent Website Knowledge acquisition input adapter.

Reads the canonical Website Knowledge URL inventory.
Never reads Linking Target Site Pages.
Does not fetch HTML, write stores, or submit jobs.
"""

from __future__ import annotations

import hashlib

from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_inventory_repository import (
    load_inventory,
)
from backend.server.pipelines.connect_domain.website_knowledge_pipeline.acquisition_handoff import (
    prepare_knowledge_acquisition_handoff,
)


def load_knowledge_acquisition_pages_v1(
    workspace_id: str,
    *,
    data_root=None,
) -> list[dict]:
    """Return ACCEPT and REVIEW URLs in legacy-compatible page shape."""

    if data_root is None:
        inventory = load_inventory(workspace_id)
    else:
        inventory = load_inventory(
            workspace_id,
            data_root=data_root,
        )

    handoff = prepare_knowledge_acquisition_handoff(
        inventory,
        workspace_id=workspace_id,
    )

    pages = []
    seen = set()

    for item in handoff["acquire"] + handoff["inspect"]:
        url = item["url"]

        if url in seen:
            raise ValueError("Duplicate acquisition URL")

        seen.add(url)

        html_id = "raw_html_" + hashlib.sha256(
            url.encode("utf-8")
        ).hexdigest()[:16]

        pages.append({
            "url": url,
            "html_id": html_id,
            "workspace_id": handoff["workspace_id"],
            "domain": handoff["domain"],
            "decision": item["decision"],
            "reason": item["reason"],
            "category": item["category"],
            "normalized_key": item["normalized_key"],
            "review_pending": item["decision"] == "REVIEW",
            "source": "website_knowledge_url_inventory_v2",
        })

    return pages
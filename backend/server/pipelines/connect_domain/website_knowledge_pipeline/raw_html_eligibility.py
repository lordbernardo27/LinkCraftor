"""Website Knowledge Raw HTML eligibility reconciliation."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping

from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_inventory_repository import (
    inventory_path,
    load_inventory,
)

KNOWLEDGE_SOURCE = "website_knowledge_url_inventory_v2"


def require_knowledge_raw_html_eligible(
    workspace_id,
    record,
    *,
    data_root=None,
):
    """Reconcile a Raw HTML record against trusted URL decisions."""

    if not isinstance(record, Mapping):
        raise ValueError("Raw HTML record must be a mapping")

    if record.get("workspace_id") != workspace_id:
        raise ValueError("Raw HTML workspace mismatch")

    url = record.get("url")
    if not isinstance(url, str) or not url:
        raise ValueError("Raw HTML URL missing")

    metadata = record.get("metadata")
    metadata = metadata if isinstance(metadata, Mapping) else {}

    nested = metadata.get("site_pages_record")
    nested_source = (
        nested.get("source")
        if isinstance(nested, Mapping)
        else None
    )

    knowledge_evidence = (
        metadata.get("input_source") == KNOWLEDGE_SOURCE
        or "review_pending" in metadata
        or nested_source == KNOWLEDGE_SOURCE
    )

    kwargs = {}
    if data_root is not None:
        kwargs["data_root"] = data_root

    location = inventory_path(workspace_id, **kwargs)

    if not location.is_file():
        if location.exists():
            raise ValueError("Inventory path is not a file")
        if knowledge_evidence:
            raise ValueError("Website Knowledge inventory missing")
        return None

    inventory = load_inventory(workspace_id, **kwargs)

    matching = [
        item for item in inventory["items"]
        if item["url"] == url
    ]

    if not matching:
        if knowledge_evidence:
            raise ValueError("Knowledge URL absent from inventory")
        return None

    item = matching[0]

    if item["decision"] != "ACCEPT":
        raise ValueError("Knowledge URL is not ACCEPT")

    if (
        metadata.get("input_source") != KNOWLEDGE_SOURCE
        or metadata.get("decision") != "ACCEPT"
        or metadata.get("review_pending") is not False
        or metadata.get("category") != item["category"]
        or metadata.get("reason") != item["reason"]
        or metadata.get("domain") != inventory["domain"]
    ):
        raise ValueError(
            "Raw HTML classification disagrees with inventory"
        )

    # Require complete acquisition evidence for inventory URLs.
    # Nested evidence must agree with the authoritative inventory.
    expected_id = "raw_html_" + hashlib.sha256(
        url.encode("utf-8")
    ).hexdigest()[:16]

    if not isinstance(nested, Mapping):
        raise ValueError("Knowledge acquisition evidence missing")

    expected_nested = {
        "workspace_id": workspace_id,
        "html_id": expected_id,
        "url": url,
        "domain": inventory["domain"],
        "source": KNOWLEDGE_SOURCE,
        "decision": "ACCEPT",
        "category": item["category"],
        "reason": item["reason"],
        "review_pending": False,
    }

    if any(
        nested.get(field) != expected
        for field, expected in expected_nested.items()
    ):
        raise ValueError(
            "Nested acquisition evidence disagrees with inventory"
        )

    if record.get("html_id") != expected_id:
        raise ValueError("Raw HTML identity mismatch")

    return None

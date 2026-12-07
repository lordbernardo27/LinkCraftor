"""Independent Website Knowledge URL inventory.

Reads Site Sources discovery evidence.
Does not consume Linking Target Site Pages.
No network calls, jobs, or persistent data writes.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from urllib.parse import urlsplit





def _normalize_domain(value):
    text = str(value or "").strip().lower()
    parsed = urlsplit(
        text if "://" in text else "https://" + text
    )

    host = (parsed.hostname or "").removeprefix("www.")

    if (
        not host
        or "." not in host
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
        or parsed.port is not None
    ):
        raise ValueError("Invalid connected domain")

    return host


def _read_url(item):
    if isinstance(item, str):
        return item.strip()

    if isinstance(item, Mapping):
        return str(
            item.get("url")
            or item.get("loc")
            or item.get("canonical_url")
            or item.get("source_url")
            or ""
        ).strip()

    return ""






def build_website_knowledge_url_inventory(
    site_sources,
    *,
    workspace_id,
    domain,
):
    """Build v2 inventory using the standalone cleaner only."""
    import hashlib
    from urllib.parse import urlsplit

    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_cleaner import (
        classify_knowledge_url,
    )

    workspace_id = str(workspace_id or "").strip()

    if not workspace_id:
        raise ValueError("Workspace identity required")

    domain = _normalize_domain(domain)

    if not isinstance(site_sources, Mapping):
        raise ValueError("Site Sources must be a mapping")

    if _normalize_domain(site_sources.get("domain")) != domain:
        raise ValueError("Site Sources domain mismatch")

    if str(site_sources.get("workspace_id") or "").strip() != workspace_id:
        raise ValueError("Site Sources workspace mismatch")

    sources = site_sources.get("sources")

    if not isinstance(sources, list):
        raise ValueError("Site Sources records must be a list")

    records = {}
    rejection_evidence = []
    counts = Counter()

    for source_index, source in enumerate(sources):
        if not isinstance(source, Mapping):
            raise ValueError("Invalid source record")

        source_domain = source.get("domain")

        if (
            source_domain
            and _normalize_domain(source_domain) != domain
        ):
            raise ValueError("Source record domain mismatch")

        urls = source.get("sitemap_urls")

        if not isinstance(urls, list):
            raise ValueError("sitemap_urls must be a list")

        for url_index, source_item in enumerate(urls):
            counts["input_count"] += 1
            raw_url = _read_url(source_item)

            verdict = classify_knowledge_url(raw_url, domain)

            if verdict.decision not in (
                "ACCEPT", "REVIEW", "REJECT"
            ):
                raise ValueError("Unexpected cleaner decision")

            occurrence = {
                "source_index": source_index,
                "url_index": url_index,
                "original_url_sha256": hashlib.sha256(
                    raw_url.encode("utf-8")
                ).hexdigest(),
            }

            if not verdict.url:
                counts["unresolved_rejection_count"] += 1
                rejection_evidence.append({
                    **occurrence,
                    "decision": "REJECT",
                    "reason": verdict.reason,
                })
                continue

            parsed = urlsplit(verdict.url)

            if (
                parsed.scheme != "https"
                or (parsed.hostname or "").lower() != domain
                or parsed.username
                or parsed.password
                or parsed.port is not None
            ):
                raise ValueError(
                    "Cleaner returned an invalid canonical URL"
                )

            key = verdict.url
            existing = records.get(key)

            if existing is not None:
                counts["duplicate_count"] += 1
                existing["occurrences"].append(occurrence)

                if (
                    existing["decision"] != verdict.decision
                    or existing["reason"] != verdict.reason
                    or existing["category"] != verdict.category
                ):
                    raise ValueError(
                        "Conflicting decisions for canonical URL"
                    )

                continue

            records[key] = {
                "workspace_id": workspace_id,
                "domain": domain,
                "url": verdict.url,
                "normalized_key": key,
                "decision": verdict.decision,
                "reason": verdict.reason,
                "category": verdict.category,
                "occurrences": [occurrence],
            }

    items = sorted(
        records.values(),
        key=lambda item: item["normalized_key"],
    )

    for item in items:
        counts[
            item["decision"].lower() + "_count"
        ] += 1

    counts["unique_count"] = len(items)

    return {
        "schema_version": "website_knowledge_url_inventory_v2",
        "workspace_id": workspace_id,
        "domain": domain,
        "source": "site_sources",
        "classification_authority": (
            "website_knowledge_pipeline.url_cleaner"
        ),
        "counts": dict(counts),
        "items": items,
        "rejection_evidence": rejection_evidence,
    }

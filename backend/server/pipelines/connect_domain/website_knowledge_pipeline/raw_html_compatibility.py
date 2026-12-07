"""Website Knowledge Raw HTML compatibility.

Pure record construction only. No fetching, storage or job submission.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from urllib.parse import urlsplit

from backend.server.pipelines.connect_domain.website_knowledge_pipeline.acquisition_handoff import (
    prepare_knowledge_acquisition_handoff,
)
from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_cleaner import (
    classify_knowledge_url,
)


def build_knowledge_raw_html_record(
    inventory,
    *,
    workspace_id,
    url,
    fetch_result,
):
    """Create a legacy-compatible record from approved Knowledge evidence."""
    handoff = prepare_knowledge_acquisition_handoff(
        inventory,
        workspace_id=workspace_id,
    )

    candidates = handoff["acquire"] + handoff["inspect"]

    item = next(
        (entry for entry in candidates if entry["url"] == url),
        None,
    )

    if item is None:
        raise ValueError("URL is not eligible for Knowledge acquisition")

    if not isinstance(fetch_result, dict):
        raise ValueError("Invalid fetch result")

    if fetch_result.get("ok") is not True:
        raise ValueError("Fetch was not successful")

    status = fetch_result.get("status_code")

    if type(status) is not int or not 200 <= status < 300:
        raise ValueError("Invalid HTTP success status")

    content_type = fetch_result.get("content_type")

    if (
        not isinstance(content_type, str)
        or content_type.split(";", 1)[0].strip().lower()
        not in ("text/html", "application/xhtml+xml")
    ):
        raise ValueError("Invalid HTML content type")

    html = fetch_result.get("html")

    if not isinstance(html, str) or not html.strip():
        raise ValueError("Empty HTML content")

    if len(html.encode("utf-8")) > 5 * 1024 * 1024:
        raise ValueError("HTML exceeds compatibility size limit")

    # Secure Fetch reports the original downloaded size.
    # Enterprise Fetch also supplies that size separately.
    downloaded_byte_length = fetch_result.get(
        "downloaded_byte_length",
        fetch_result.get("byte_length"),
    )

    if (
        type(downloaded_byte_length) is not int
        or not 0 < downloaded_byte_length <= 5 * 1024 * 1024
    ):
        raise ValueError("Invalid downloaded HTML byte length")

    # Canonical storage measures the decoded HTML as UTF-8.
    byte_length = len(html.encode("utf-8"))

    if not 0 < byte_length <= 5 * 1024 * 1024:
        raise ValueError("Invalid stored HTML byte length")

    # If an Enterprise-style result explicitly supplies both
    # counts, its declared storage length must be accurate.
    if "downloaded_byte_length" in fetch_result:
        declared_storage_length = fetch_result.get("byte_length")

        if (
            type(declared_storage_length) is not int
            or declared_storage_length != byte_length
        ):
            raise ValueError("Inconsistent stored HTML byte length")

    final_url = fetch_result.get("final_url")

    if not isinstance(final_url, str) or not final_url:
        raise ValueError("Invalid final URL")

    verdict = classify_knowledge_url(
        final_url,
        inventory["domain"],
    )

    if (
        verdict.url != final_url
        or verdict.decision not in ("ACCEPT", "REVIEW")
        or urlsplit(final_url).scheme != "https"
        or urlsplit(final_url).hostname != inventory["domain"]
        or urlsplit(final_url).port not in (None, 443)
    ):
        raise ValueError("Final URL fails Knowledge policy")

    digest = hashlib.sha256(
        url.encode("utf-8")
    ).hexdigest()[:16]

    return {
        "html_id": f"raw_html_{digest}",
        "workspace_id": workspace_id,
        "url": url,
        "final_url": final_url,
        "title": "",
        "source_type": "website_crawl",
        "status_code": status,
        "content_type": content_type,
        "html": html,
        "html_sha256": hashlib.sha256(
            html.encode("utf-8")
        ).hexdigest(),
        "html_length": len(html),
        "byte_length": byte_length,
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "metadata": {
            "acquisition_engine": "website_knowledge_secure_fetch_v1",
            "downloaded_byte_length": downloaded_byte_length,
            "input_source": "website_knowledge_url_inventory_v2",
            "domain": inventory["domain"],
            "decision": item["decision"],
            "category": item["category"],
            "reason": item["reason"],
            "source_occurrence_count": item["source_occurrence_count"],
            "redirected": final_url != url,
            "final_url_decision": verdict.decision,
        },
    }

"""Independent Website Knowledge URL inventory.

Reads Site Sources discovery evidence.
Does not consume Linking Target Site Pages.
No network calls, jobs, or persistent data writes.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from urllib.parse import urlsplit, urlunsplit


NON_HTML_EXTENSIONS = (
    ".jpg", ".jpeg", ".png", ".gif", ".webp",
    ".svg", ".pdf", ".xml", ".zip", ".mp4",
    ".mp3", ".css", ".js",
)

REVIEW_PREFIXES = {
    "author", "authors", "reviewers",
    "category", "categories", "tag", "tags",
    "topic", "topics", "about", "contact",
    "privacy", "privacy-policy", "terms",
    "login", "signup", "account", "search",
    "faq", "community", "tools",
    "due-date-calculator", "conception-date",
}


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


def _normalize_url(raw, domain):
    try:
        parsed = urlsplit(raw)
        host = (parsed.hostname or "").lower()

        if (
            parsed.scheme.lower() not in ("http", "https")
            or not host
            or parsed.username
            or parsed.password
            or parsed.port not in (None, 80, 443)
        ):
            return None, "invalid_url"

        if host.removeprefix("www.") != domain:
            return None, "external_domain"

        path = parsed.path or "/"
        normalized_path = path.rstrip("/") or "/"

        key = domain + normalized_path
        if parsed.query:
            key += "?" + parsed.query

        normalized_url = urlunsplit((
            parsed.scheme.lower(),
            host,
            path,
            parsed.query,
            "",
        ))

        return (
            key,
            normalized_url,
            parsed,
        ), None

    except (ValueError, TypeError):
        return None, "invalid_url"


def _classify(parsed):
    path = parsed.path.lower()
    first = path.strip("/").split("/")[0]

    if path.rstrip("/").endswith(NON_HTML_EXTENSIONS):
        return "excluded", "non_html_resource"

    if (
        path in ("", "/")
        or first in REVIEW_PREFIXES
        or parsed.query
    ):
        return "review", "requires_content_classification"

    return "candidate", "potential_html_content"


def build_website_knowledge_url_inventory(
    site_sources,
    *,
    workspace_id,
    domain,
):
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
    counts = Counter()

    for source in sources:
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

        for item in urls:
            counts["input_count"] += 1

            resolved, error = _normalize_url(
                _read_url(item),
                domain,
            )

            if error:
                counts[error] += 1
                continue

            key, url, parsed = resolved

            if key in records:
                counts["duplicate_count"] += 1

                existing = records[key]["url"]

                def preference(value):
                    parsed_value = urlsplit(value)
                    return (
                        parsed_value.scheme == "https",
                        not (
                            parsed_value.hostname or ""
                        ).startswith("www."),
                    )

                if preference(url) > preference(existing):
                    records[key]["url"] = url

                continue

            eligibility, reason = _classify(parsed)

            records[key] = {
                "workspace_id": workspace_id,
                "domain": domain,
                "url": url,
                "normalized_key": key,
                "eligibility": eligibility,
                "reason": reason,
            }

    items = sorted(
        records.values(),
        key=lambda record: record["normalized_key"],
    )

    for item in items:
        counts[item["eligibility"] + "_count"] += 1

    return {
        "schema_version": "website_knowledge_url_inventory_v1",
        "workspace_id": workspace_id,
        "domain": domain,
        "source": "site_sources",
        "counts": dict(counts),
        "items": items,
    }

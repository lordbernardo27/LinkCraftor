"""Standalone Website Knowledge URL Cleaner.

URL-only classification; does not certify webpage content.
Independent of the Linking Target URL Cleaner.
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import (
    parse_qsl, unquote, urlencode, urlsplit, urlunsplit,
)


@dataclass(frozen=True)
class KnowledgeURLVerdict:
    decision: str
    reason: str
    url: str
    category: str


ASSET_EXTENSIONS = (
    ".jpg", ".jpeg", ".png", ".gif", ".webp",
    ".svg", ".pdf", ".doc", ".docx", ".xls",
    ".xlsx", ".zip", ".mp3", ".mp4", ".css",
    ".js", ".woff", ".woff2", ".ico", ".xml",
)

SYSTEM_ROOTS = {
    "cart", "checkout", "account", "login",
    "signup", "register", "admin", "api",
    "search", "orders", "order", "wp-admin",
    "wp-json", "privacy-policy", "terms",
    "terms-of-service", "cookie-policy",
    "contact", "sitemap", "robots.txt",
}

REVIEW_ROOTS = {
    "author", "authors", "reviewers", "category",
    "categories", "tag", "tags", "topic",
    "topics", "community", "forum", "forums",
    "quiz", "quizzes", "calculator",
    "calculators", "tools", "assessment",
    "assessments", "pricing", "careers",
    "about", "locations", "store-locator",
    "videos", "podcast",
}

TRACKING_KEYS = {
    "fbclid", "gclid", "msclkid",
    "ref", "ref_src", "mc_cid", "mc_eid",
}


def _domain(value):
    raw = str(value or "").strip().lower()
    parsed = urlsplit(
        raw if "://" in raw else "https://" + raw
    )
    host = (parsed.hostname or "").rstrip(".")
    if host.startswith("www."):
        host = host[4:]

    if (
        parsed.scheme not in ("http", "https")
        or not host
        or "." not in host
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
        or parsed.port is not None
    ):
        raise ValueError("Invalid connected domain")

    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError("IP address cannot be a connected domain")

    return host


def classify_knowledge_url(raw_url, domain):
    connected = _domain(domain)
    raw = str(raw_url or "").strip()

    def verdict(decision, reason, url="", category=""):
        return KnowledgeURLVerdict(
            decision, reason, url, category
        )

    try:
        parsed = urlsplit(raw)
        host = (parsed.hostname or "").lower().rstrip(".")

        if (
            parsed.scheme.lower() not in ("http", "https")
            or not host
            or parsed.username
            or parsed.password
            or parsed.port not in (None, 80, 443)
        ):
            return verdict("REJECT", "invalid_or_unsafe_url")

        comparable = (
            host[4:] if host.startswith("www.") else host
        )
        if comparable != connected:
            return verdict("REJECT", "external_domain")

        path = parsed.path or "/"

        # Decode for security inspection before classification.
        # Preserve the original path for output canonicalization.
        if re.search(r"%(?:2f|5c)", path, re.IGNORECASE):
            return verdict("REJECT", "encoded_path_separator")

        inspected = path

        for _ in range(4):
            if re.search(r"%(?![0-9a-fA-F]{2})", inspected):
                return verdict("REJECT", "invalid_percent_encoding")

            decoded = unquote(
                inspected, encoding="utf-8", errors="strict"
            )

            if decoded == inspected:
                break

            inspected = decoded

            # Recheck separators exposed by nested decoding.
            if re.search(r"%(?:2f|5c)", inspected, re.IGNORECASE):
                return verdict("REJECT", "encoded_path_separator")
        else:
            if "%" in inspected:
                return verdict(
                    "REJECT", "excessive_path_encoding"
                )

        if (
            any(ord(ch) < 32 or ord(ch) == 127 for ch in inspected)
            or "\\" in inspected
            or "?" in inspected
            or "#" in inspected
        ):
            return verdict(
                "REJECT", "unsafe_decoded_path_character"
            )

        segments = inspected.split("/")

        if any(segment in (".", "..") for segment in segments):
            return verdict("REJECT", "path_traversal")

        lowered = inspected.lower().rstrip("/")
        parts = lowered.strip("/").split("/")
        first = parts[0]

        query_pairs = parse_qsl(
            parsed.query, keep_blank_values=True
        )
        content_query = [
            (key, value)
            for key, value in query_pairs
            if not (
                key.lower().startswith("utm_")
                or key.lower() in TRACKING_KEYS
            )
        ]

        clean_query = urlencode(
            sorted(content_query), doseq=True
        )
        canonical_path = path.rstrip("/") or "/"

        canonical = urlunsplit((
            "https",
            connected,
            canonical_path,
            clean_query,
            "",
        ))

        if lowered.endswith(ASSET_EXTENSIONS):
            return verdict(
                "REJECT", "non_html_resource",
                canonical, "technical",
            )

        if first in SYSTEM_ROOTS:
            return verdict(
                "REJECT", "system_or_utility_page",
                canonical, "technical",
            )

        # Parameterized variants and collection filters
        # must not be silently treated as unique pages.
        if content_query:
            return verdict(
                "REVIEW", "query_requires_canonical_review",
                canonical, "parameterized_page",
            )

        if canonical_path == "/":
            return verdict(
                "REVIEW", "homepage_requires_inspection",
                canonical, "homepage",
            )

        # Conservative handling of ambiguous index and utility URLs.
        if first == "feed" and len(parts) == 1:
            return verdict(
                "REJECT", "known_feed_endpoint",
                canonical, "technical",
            )

        if first in ("404", "products", "guides") and len(parts) == 1:
            return verdict(
                "REVIEW", "index_or_status_page_requires_inspection",
                canonical, "review",
            )

        if (
            len(parts) >= 2
            and parts[-2] == "page"
            and parts[-1].isdigit()
        ):
            return verdict(
                "REVIEW", "pagination_requires_inspection",
                canonical, "review",
            )

        if first == "collections":
            if "products" in parts[1:]:
                return verdict(
                    "REVIEW", "nested_product_canonical_review",
                    canonical, "product",
                )
            return verdict(
                "ACCEPT", "product_collection",
                canonical, "G2",
            )

        if first == "products":
            return verdict(
                "ACCEPT", "product_detail",
                canonical, "G1",
            )

        if first in ("brands", "brand"):
            return verdict(
                "ACCEPT", "brand_page",
                canonical, "G3",
            )

        if first in ("services", "service"):
            return verdict(
                "ACCEPT", "service_page",
                canonical, "G6",
            )

        if first in ("reviews", "compare", "comparisons"):
            return verdict(
                "ACCEPT", "commercial_editorial",
                canonical, "G4",
            )

        if first in ("guides", "tutorials", "docs"):
            return verdict(
                "ACCEPT", "educational_guide",
                canonical, "A_G4",
            )

        if first in ("faq", "faqs", "help"):
            return verdict(
                "ACCEPT", "educational_support_candidate",
                canonical, "A_G5",
            )

        if first in REVIEW_ROOTS:
            return verdict(
                "REVIEW", "page_type_requires_inspection",
                canonical, "review",
            )

        if first == "pages":
            slug = parts[-1]
            if any(term in slug for term in (
                "size-guide", "size-chart", "fit-guide",
                "compatibility", "material-guide",
                "product-care",
            )):
                return verdict(
                    "ACCEPT", "product_support_content",
                    canonical, "G5",
                )
            return verdict(
                "REVIEW", "commercial_page_requires_inspection",
                canonical, "G7",
            )

        # URL structure alone is insufficient to certify
        # content; plausible HTML pages remain candidates.
        return verdict(
            "ACCEPT", "plausible_content_candidate",
            canonical, "A",
        )

    except (ValueError, TypeError):
        return verdict("REJECT", "invalid_or_unsafe_url")

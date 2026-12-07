"""Offline Knowledge HTML preparation/classification handoff.

Raw acquisition record -> structural HTML preparation -> page classification.
No persistence, networking, runtime submission or downstream dispatch.
"""

from __future__ import annotations

import hashlib

from urllib.parse import urlsplit

from backend.server.stores.raw_website_html_store import (
    html_id_for_url_v1,
)
from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_cleaner import (
    classify_knowledge_url,
)

from backend.server.pipelines.connect_domain.website_knowledge_pipeline.html_structure_preparation import (
    prepare_knowledge_html_structure,
)
from backend.server.pipelines.connect_domain.website_knowledge_pipeline.content_classification import (
    classify_knowledge_batch_preview,
)


def prepare_and_classify_knowledge_batch(batch, *, expected_domain):
    """Process a validated offline acquisition batch in memory."""
    if not isinstance(batch, dict):
        raise ValueError("Invalid acquisition batch")

    if (
        batch.get("contract")
        != "knowledge_raw_html_batch_offline_v1"
        or batch.get("persisted") is not False
        or batch.get("runtime_submitted") is not False
        or batch.get("production_ready") is not False
    ):
        raise ValueError("Unsupported acquisition batch contract")

    workspace_id = batch.get("workspace_id")
    store = batch.get("store_preview")

    if (
        not isinstance(workspace_id, str)
        or not workspace_id
        or not isinstance(store, dict)
        or store.get("version") != "raw_website_html_store_v1"
        or store.get("workspace_id") != workspace_id
        or not isinstance(store.get("pages"), dict)
    ):
        raise ValueError("Invalid Raw HTML store preview")

    if (
        not isinstance(expected_domain, str)
        or not expected_domain
        or expected_domain != expected_domain.strip().lower()
        or "://" in expected_domain
        or "/" in expected_domain
        or ":" in expected_domain
    ):
        raise ValueError("Trusted expected_domain is required")

    pages = store["pages"]
    prepared = {}
    preparation_failures = {}

    for html_id, record in pages.items():
        try:
            if (
                not isinstance(html_id, str)
                or not isinstance(record, dict)
                or html_id != record.get("html_id")
                or record.get("workspace_id") != workspace_id
            ):
                raise ValueError("Raw HTML record identity mismatch")

            metadata = record.get("metadata")

            if not isinstance(metadata, dict):
                raise ValueError("Missing Knowledge provenance")

            if (
                metadata.get("input_source")
                != "website_knowledge_url_inventory_v2"
                or metadata.get("acquisition_engine")
                != "website_knowledge_secure_fetch_v1"
                or metadata.get("domain") != expected_domain
                or metadata.get("decision") not in ("ACCEPT", "REVIEW")
                or metadata.get("final_url_decision")
                not in ("ACCEPT", "REVIEW")
                or record.get("source_type") != "website_crawl"
            ):
                raise ValueError("Unapproved Knowledge provenance")

            source_url = record.get("url")
            final_url = record.get("final_url")

            if not isinstance(source_url, str) or not isinstance(
                final_url, str
            ):
                raise ValueError("Invalid acquisition URLs")

            verdicts = []

            for candidate in (source_url, final_url):
                parsed = urlsplit(candidate)
                verdict = classify_knowledge_url(
                    candidate, expected_domain
                )

                if (
                    parsed.scheme != "https"
                    or parsed.hostname != expected_domain
                    or parsed.port not in (None, 443)
                    or verdict.url != candidate
                    or verdict.decision not in ("ACCEPT", "REVIEW")
                ):
                    raise ValueError("Knowledge URL policy failed")

                verdicts.append(verdict)

            if (
                metadata.get("decision") != verdicts[0].decision
                or metadata.get("final_url_decision")
                != verdicts[1].decision
                or metadata.get("redirected")
                is not (source_url != final_url)
                or html_id != html_id_for_url_v1(source_url)
            ):
                raise ValueError("Acquisition evidence mismatch")

            html = record.get("html")

            if not isinstance(html, str) or not html.strip():
                raise ValueError("Invalid HTML content")

            actual_bytes = len(html.encode("utf-8"))

            if (
                type(record.get("html_length")) is not int
                or record["html_length"] != len(html)
                or type(record.get("byte_length")) is not int
                or record["byte_length"] != actual_bytes
                or actual_bytes > 5 * 1024 * 1024
                or type(record.get("status_code")) is not int
                or not 200 <= record["status_code"] < 300
                or not isinstance(record.get("content_type"), str)
                or record["content_type"].split(";", 1)[0]
                    .strip().lower()
                    not in ("text/html", "application/xhtml+xml")
            ):
                raise ValueError("Raw HTML evidence mismatch")

            digest = record.get("html_sha256")

            if (
                not isinstance(digest, str)
                or len(digest) != 64
                or any(character not in "0123456789abcdef"
                       for character in digest)
                or digest != hashlib.sha256(
                    html.encode("utf-8")
                ).hexdigest()
            ):
                raise ValueError("Raw HTML SHA-256 integrity mismatch")

            prepared[html_id] = prepare_knowledge_html_structure(
                html
            )

        except Exception as exc:
            preparation_failures[str(html_id)] = {
                "error_type": type(exc).__name__,
                "requires_review": True,
            }

    classification = classify_knowledge_batch_preview(
        batch,
        cleaned_html_by_id=prepared,
    )

    classification_failures = classification["failures"]

    unresolved_ids = sorted(
        set(preparation_failures)
        | set(classification_failures)
    )

    return {
        "contract": "knowledge_html_preparation_handoff_offline_v1",
        "workspace_id": workspace_id,
        "classification": classification,
        "preparation_failures": preparation_failures,
        "unresolved_ids": unresolved_ids,
        "counts": {
            "input": len(pages),
            "prepared": len(prepared),
            "classified": classification["counts"]["classified"],
            "accepted": classification["counts"]["accepted"],
            "review": classification["counts"]["review"],
            "unresolved": len(unresolved_ids),
        },
        "complete": (
            len(unresolved_ids) == 0
            and classification["counts"]["classified"] == len(pages)
        ),
        "persisted": False,
        "runtime_submitted": False,
        "downstream_dispatch_enabled": False,
        "production_ready": False,
    }

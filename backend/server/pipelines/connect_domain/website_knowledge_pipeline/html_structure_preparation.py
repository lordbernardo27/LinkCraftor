"""Offline, structure-preserving HTML preparation.

Provides classification-ready HTML from an acquired HTML body.
Does not fetch, persist, render, dispatch or execute scripts.
Not a browser-safe HTML sanitizer or production stage.
"""

from __future__ import annotations

from bs4 import BeautifulSoup

MAX_HTML_CHARACTERS = 5_000_000

_REMOVABLE = frozenset({
    "style",
    "template",
})

def prepare_knowledge_html_structure(raw_html: str) -> str:
    """Retain semantic HTML structure for page classification."""
    if not isinstance(raw_html, str):
        raise ValueError("Raw HTML must be a string")

    if not raw_html.strip():
        raise ValueError("Raw HTML is empty")

    if len(raw_html) > MAX_HTML_CHARACTERS:
        raise ValueError("Raw HTML exceeds preparation limit")

    soup = BeautifulSoup(raw_html, "html.parser")

    for node in list(soup.find_all(True)):
        if node.parent is None:
            continue

        if node.name in _REMOVABLE:
            node.decompose()
            continue

        if node.name == "script":
            script_type = str(
                node.get("type") or ""
            ).strip().lower().split(";", 1)[0]

            if script_type != "application/ld+json":
                node.decompose()
                continue

        # Remove executable event attributes and active URL values.
        for attribute in list(node.attrs):
            if attribute.lower().startswith("on"):
                del node.attrs[attribute]
                continue

            if attribute.lower() in ("href", "src", "action"):
                value = node.get(attribute)
                if isinstance(value, str) and (
                    value.lstrip().lower().startswith(
                        ("javascript:", "vbscript:")
                    )
                ):
                    del node.attrs[attribute]

    prepared = str(soup).strip()

    if not prepared:
        raise ValueError("HTML preparation produced empty output")

    return prepared

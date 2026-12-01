"""Independent Website Knowledge URL inventory storage."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

DEFAULT_ROOT = Path(
    "backend/server/data/website_knowledge_url_inventory"
)

SCHEMA = "website_knowledge_url_inventory_v1"


def _safe_workspace(workspace_id):
    value = str(workspace_id or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value):
        raise ValueError("Unsafe workspace identity")
    return value


def inventory_path(workspace_id, *, data_root=DEFAULT_ROOT):
    workspace_id = _safe_workspace(workspace_id)
    return (
        Path(data_root)
        / f"website_knowledge_urls_{workspace_id}.json"
    )


def _validate(payload, workspace_id):
    if not isinstance(payload, dict):
        raise ValueError("Inventory must be an object")

    if payload.get("schema_version") != SCHEMA:
        raise ValueError("Inventory schema mismatch")

    if payload.get("workspace_id") != workspace_id:
        raise ValueError("Inventory workspace mismatch")

    if payload.get("source") != "site_sources":
        raise ValueError("Inventory provenance mismatch")

    domain = payload.get("domain")
    if not isinstance(domain, str) or not domain:
        raise ValueError("Inventory domain missing")

    if not isinstance(payload.get("counts"), dict):
        raise ValueError("Inventory counts invalid")

    items = payload.get("items")
    if not isinstance(items, list):
        raise ValueError("Inventory items invalid")

    seen = set()
    eligibility_counts = {
        "candidate": 0,
        "review": 0,
        "excluded": 0,
    }

    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Inventory record invalid")

        if (
            item.get("workspace_id") != workspace_id
            or item.get("domain") != domain
        ):
            raise ValueError("Inventory record identity mismatch")

        eligibility = item.get("eligibility")
        if eligibility not in eligibility_counts:
            raise ValueError("Inventory eligibility invalid")

        url = item.get("url")
        if not isinstance(url, str):
            raise ValueError("Inventory URL invalid")

        parsed = urlsplit(url)
        if (
            parsed.scheme not in ("http", "https")
            or (parsed.hostname or "").lower().removeprefix("www.")
            != domain
            or parsed.username
            or parsed.password
            or parsed.port not in (None, 80, 443)
        ):
            raise ValueError("Inventory URL domain mismatch")

        key = item.get("normalized_key")
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError("Inventory URL identity invalid")

        seen.add(key)
        eligibility_counts[eligibility] += 1

    counts = payload["counts"]
    for category, count in eligibility_counts.items():
        if counts.get(category + "_count", 0) != count:
            raise ValueError("Inventory classification count mismatch")

    return payload


def save_inventory(payload, *, data_root=DEFAULT_ROOT):
    workspace_id = _safe_workspace(
        payload.get("workspace_id") if isinstance(payload, dict)
        else None
    )
    _validate(payload, workspace_id)

    destination = inventory_path(
        workspace_id, data_root=data_root
    )
    destination.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=destination.parent,
            prefix=destination.name + ".",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(payload, temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")

        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return destination


def load_inventory(workspace_id, *, data_root=DEFAULT_ROOT):
    workspace_id = _safe_workspace(workspace_id)
    path = inventory_path(workspace_id, data_root=data_root)

    payload = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    return _validate(payload, workspace_id)

"""Independent Website Knowledge acquisition-to-merge preview."""

from __future__ import annotations

from backend.server.pipelines.connect_domain.website_knowledge_pipeline.acquisition_batch_integration import (
    assemble_knowledge_raw_html_batch,
)
from backend.server.pipelines.connect_domain.website_knowledge_pipeline.raw_html_merge_planner import (
    plan_knowledge_raw_html_merge,
)


def preview_knowledge_acquisition_merge(
    inventory,
    existing_store,
    *,
    workspace_id,
    expected_domain,
    fetch_html,
):
    """Validate, acquire and plan without persistent side effects."""
    if (
        not isinstance(inventory, dict)
        or inventory.get("contract")
        not in (None, "website_knowledge_url_inventory_v2")
        or inventory.get("workspace_id") != workspace_id
        or inventory.get("domain") != expected_domain
    ):
        raise ValueError("Knowledge inventory contract mismatch")

    if not callable(fetch_html):
        raise ValueError("Explicit fetch operation required")

    # Fail closed BEFORE invoking any acquisition callback.
    from backend.server.stores.raw_html_transaction_guard import (
        _validate_record,
        _validate_workspace,
    )

    _validate_workspace(workspace_id)

    if (
        not isinstance(existing_store, dict)
        or existing_store.get("version")
        != "raw_website_html_store_v1"
        or existing_store.get("workspace_id") != workspace_id
        or not isinstance(existing_store.get("pages"), dict)
    ):
        raise ValueError(
            "Raw HTML store workspace/contract mismatch "
            "before acquisition"
        )

    for html_id, record in existing_store["pages"].items():
        _validate_record(workspace_id, html_id, record)

    # No Linking Target Site Pages are loaded or consulted.
    batch = assemble_knowledge_raw_html_batch(
        inventory,
        workspace_id=workspace_id,
        fetch_html=fetch_html,
    )

    # Failed acquisitions must not be mistaken for a complete batch.
    if (
        batch.get("counts", {}).get("failed") != 0
        or batch.get("failures")
    ):
        raise ValueError("Knowledge acquisition contains failures")

    plan = plan_knowledge_raw_html_merge(
        existing_store,
        batch,
        expected_workspace_id=workspace_id,
        expected_domain=expected_domain,
    )

    return {
        "contract": "knowledge_acquisition_merge_preview_offline_v1",
        "workspace_id": workspace_id,
        "acquisition": batch,
        "merge_plan": plan,
        "persisted": False,
        "runtime_submitted": False,
        "downstream_dispatch_enabled": False,
        "production_ready": False,
    }

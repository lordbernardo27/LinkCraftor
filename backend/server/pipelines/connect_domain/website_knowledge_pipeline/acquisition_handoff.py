"""Website Knowledge acquisition handoff ? preparation only.

Consumes independently validated V2 inventories.
Never fetches URLs, creates jobs, or writes customer stores.
"""

from __future__ import annotations

from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_inventory_repository import (
    _safe_workspace,
    _validate,
)


def prepare_knowledge_acquisition_handoff(
    inventory,
    *,
    workspace_id,
):
    """Separate ACCEPT, REVIEW and REJECT without side effects."""
    workspace_id = _safe_workspace(workspace_id)
    _validate(inventory, workspace_id)

    # Never trust inventory classifications without rechecking
    # against the authoritative Website Knowledge URL Cleaner.
    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_cleaner import (
        classify_knowledge_url,
    )

    for item in inventory["items"]:
        verdict = classify_knowledge_url(
            item["url"],
            inventory["domain"],
        )

        if (
            verdict.url != item["url"]
            or verdict.decision != item["decision"]
            or verdict.reason != item["reason"]
            or verdict.category != item["category"]
        ):
            raise ValueError(
                "Knowledge inventory classification integrity mismatch"
            )

    acquire = []
    inspect = []
    rejected = []

    for item in inventory["items"]:
        decision = item["decision"]

        entry = {
            "workspace_id": workspace_id,
            "domain": inventory["domain"],
            "url": item["url"],
            "decision": decision,
            "reason": item["reason"],
            "category": item["category"],
            "normalized_key": item["normalized_key"],
            "source_occurrence_count": len(
                item["occurrences"]
            ),
        }

        if decision == "ACCEPT":
            acquire.append(entry)
        elif decision == "REVIEW":
            inspect.append(entry)
        elif decision == "REJECT":
            rejected.append(entry)
        else:
            raise ValueError("Unknown URL decision")

    return {
        "contract": "knowledge_acquisition_handoff_v1",
        "workspace_id": workspace_id,
        "domain": inventory["domain"],
        "source_schema": inventory["schema_version"],
        "source": "website_knowledge_url_inventory_v2",
        "acquisition_ready": False,
        "runtime_submission_enabled": False,
        "acquire": acquire,
        "inspect": inspect,
        "rejected": rejected,
        "unresolved_rejection_evidence": [
            dict(item)
            for item in inventory["rejection_evidence"]
        ],
        "counts": {
            "acquire": len(acquire),
            "inspect": len(inspect),
            "rejected": len(rejected),
            "unresolved_rejections": len(
                inventory["rejection_evidence"]
            ),
        },
    }

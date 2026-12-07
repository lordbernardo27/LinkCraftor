"""
Website Knowledge -> WUC -> UUCD -> Body Store convergence.

Explicit invocation only. No queue submission, runtime activation,
customer discovery, or automatic production execution.
"""

from pathlib import Path
from typing import Any, Mapping

from backend.server.website_unified_content.website_unified_content_engine_v1 import (
    build_transient_website_unified_content_v1,
)
from backend.server.universal_unified_content_document.uucd_engine_v1 import (
    build_transient_uucd_from_wuc_v1,
    validate_universal_handoff_envelope_v1,
)
from backend.server.universal_article_body_store.body_store_runtime_v1 import (
    execute_body_store_runtime_v1,
)
from backend.server.universal_unified_content_document.uucd_persistence_v1 import (
    persist_finalized_uucd_v1,
)


def _converge_certified_website_article_v1(
    *,
    certified_source: Mapping[str, Any],
    project_root: str | Path,
    storage_enabled: bool = False,
) -> dict[str, Any]:
    """
    Converge one certified website article using canonical engines.

    Storage is opt-in. No automatic runtime or coordination work.
    """

    if not isinstance(certified_source, Mapping):
        raise TypeError("certified_source must be a mapping.")

    if not isinstance(storage_enabled, bool):
        raise TypeError("storage_enabled must be boolean.")

    if not storage_enabled:
        raise PermissionError(
            "Website Knowledge storage requires explicit opt-in."
        )

    root = Path(project_root).resolve(strict=True)

    wuc = build_transient_website_unified_content_v1(
        certified_source=certified_source,
    )

    envelope = build_transient_uucd_from_wuc_v1(wuc)

    validate_universal_handoff_envelope_v1(envelope)

    body_result = execute_body_store_runtime_v1(
        {
            "operation": "store",
            "payload": {
                "envelope": envelope,
                "overwrite": False,
            },
        },
        project_root=root,
        raise_on_failure=True,
    )

    if (
        body_result.get("success") is not True
        or body_result.get("runtime_status") != "COMPLETED"
    ):
        raise RuntimeError("Body Store operation did not complete.")

    stored = body_result.get("result")

    if (
        not isinstance(stored, Mapping)
        or stored.get("write_status") != "STORED_AND_VERIFIED"
    ):
        raise RuntimeError("Body Store verification failed.")

    finalized = stored.get("finalized_uucd_record")

    if not isinstance(finalized, Mapping):
        raise RuntimeError("Finalized UUCD record is missing.")

    if (
        finalized.get("body_status") != "STORED_AND_VERIFIED"
        or finalized.get("metadata", {}).get("persistence_status")
        != "READY_FOR_UUCD_PERSISTENCE"
    ):
        raise RuntimeError("UUCD record is not ready for persistence.")

    persisted = persist_finalized_uucd_v1(
        finalized,
        project_root=root,
        overwrite=False,
    )

    if persisted.get("persistence_status") != "PERSISTED_AND_VERIFIED":
        raise RuntimeError("UUCD persistence verification failed.")

    if (
        persisted.get("persisted_uucd_record", {}).get("document_id")
        != finalized.get("document_id")
    ):
        raise RuntimeError("Persisted document identity mismatch.")

    return {
        "status": "STORED_AND_PERSISTED",
        "workspace_id": finalized["workspace_id"],
        "document_id": finalized["document_id"],
        "body_ref": finalized["body_ref"],
        "content_hash": finalized["content_hash"],
        "uucd_path": persisted["uucd_path"],
        "body_write_status": stored["write_status"],
        "uucd_persistence_status": persisted["persistence_status"],
        "runtime_job_submitted": False,
        "semantic_processing_performed": False,
    }


def converge_certified_wuc_descriptor_v1(
    *,
    workspace_id: str,
    descriptor: Mapping[str, Any],
    project_root: str | Path,
    storage_enabled: bool = False,
) -> dict[str, Any]:
    """
    Connect a certified Website Knowledge source descriptor
    to the existing WUC/UUCD/Body Store adapter.

    Explicit execution only. No automatic runtime submission.
    """

    if not isinstance(storage_enabled, bool):
        raise TypeError("storage_enabled must be boolean.")

    if not storage_enabled:
        raise PermissionError(
            "Website Knowledge convergence is disabled by default."
        )

    if not isinstance(workspace_id, str) or not workspace_id.strip():
        raise ValueError("workspace_id must be nonempty.")

    if not isinstance(descriptor, Mapping):
        raise TypeError("descriptor must be a mapping.")

    descriptor_workspace = descriptor.get("workspace_id")

    if descriptor_workspace != workspace_id:
        raise ValueError(
            "Certified descriptor workspace identity mismatch."
        )

    from backend.server.website_unified_content.certified_wuc_input import (
        load_article_validation_pass_contract_v1,
        load_transient_certified_wuc_source_v1,
    )

    # Only the authoritative Article Validation PASS contract
    # may establish certified source provenance.
    contract = load_article_validation_pass_contract_v1(
        workspace_id
    )

    if not isinstance(contract, Mapping):
        raise ValueError(
            "Authoritative certification contract is invalid."
        )

    if contract.get("workspace_id") != workspace_id:
        raise ValueError(
            "Authoritative certification workspace mismatch."
        )

    approved_descriptors = contract.get("descriptors")

    if not isinstance(approved_descriptors, list):
        raise ValueError(
            "Authoritative PASS descriptors are missing."
        )

    source_id = descriptor.get("source_record_id")

    matches = [
        item
        for item in approved_descriptors
        if isinstance(item, Mapping)
        and item.get("source_record_id") == source_id
    ]

    if len(matches) != 1:
        raise PermissionError(
            "Article is not uniquely present in the "
            "authoritative PASS manifest."
        )

    authoritative_descriptor = dict(matches[0])

    # Exact equality prevents the caller from substituting
    # a different file, fingerprint, workspace or certificate.
    if dict(descriptor) != authoritative_descriptor:
        raise PermissionError(
            "Supplied descriptor does not match the "
            "authoritative certified article."
        )

    if authoritative_descriptor.get(
        "article_validation_status"
    ) != "PASS":
        raise PermissionError(
            "Article Validation status is not PASS."
        )

    if (
        authoritative_descriptor.get(
            "article_validation_run_id"
        )
        != contract.get("article_validation_run_id")
        or authoritative_descriptor.get(
            "article_validation_certificate_id"
        )
        != contract.get("article_validation_certificate_id")
    ):
        raise PermissionError(
            "Article Validation provenance identifiers mismatch."
        )

    certified_source = load_transient_certified_wuc_source_v1(
        authoritative_descriptor
    )

    if not isinstance(certified_source, Mapping):
        raise TypeError(
            "Certified-source loader returned an invalid result."
        )

    loaded_descriptor = certified_source.get("descriptor")

    if not isinstance(loaded_descriptor, Mapping):
        raise ValueError("Loaded certified descriptor is missing.")

    if loaded_descriptor.get("workspace_id") != workspace_id:
        raise ValueError(
            "Loaded certified article workspace identity mismatch."
        )

    result = _converge_certified_website_article_v1(
        certified_source=certified_source,
        project_root=project_root,
        storage_enabled=True,
    )

    if result.get("workspace_id") != workspace_id:
        raise RuntimeError(
            "Persisted Website Knowledge workspace mismatch."
        )

    return result

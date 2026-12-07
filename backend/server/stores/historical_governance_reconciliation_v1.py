
"""Explicit, non-executing historical governance reconciliation."""

import hashlib
import json
import os
import re
import stat
import tempfile

from pathlib import Path
from datetime import datetime, timezone

from backend.server.stores import rebuild_governance
from backend.server.stores import reload_governance


SCHEMA = "historical_governance_disposition_v1"

CURRENT_RELOAD_LAYERS = [
    "backend_state_reload",
    "runtime_refresh",
    "highlight_repaint",
    "panel_refresh",
]


def _canonical_json(value):

    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _fingerprint(value):

    return hashlib.sha256(
        _canonical_json(value)
    ).hexdigest()


def _require_workspace(workspace_id):

    if (
        not isinstance(workspace_id, str)
        or re.fullmatch(
            r"ws_[a-z0-9_]+",
            workspace_id
        ) is None
    ):
        raise ValueError("Invalid reconciliation workspace.")

    return workspace_id


def _require_kind(kind):

    if kind not in ("rebuild", "reload"):
        raise ValueError("Invalid governance kind.")

    return kind


def classify_historical_record_v1(
    *,
    kind,
    workspace_id,
    record,
):

    _require_workspace(workspace_id)
    _require_kind(kind)

    if not isinstance(record, dict):
        raise ValueError("Invalid historical record.")

    if (
        record.get("event_id") is not None
        or record.get("operation_id") is not None
    ):
        raise ValueError(
            "Identified operations cannot be historically disposed."
        )

    if record.get("workspace_id") != workspace_id:
        raise ValueError("Historical workspace mismatch.")

    if record.get("status") != "queued":
        raise ValueError("Unsupported historical status.")

    allowed_fields = {
        "workspace_id",
        "trigger",
        "affected_layers",
        "status",
        "created_at",
        "metadata",
        "event_id",
        "operation_id",
    }

    if set(record) - allowed_fields:
        raise ValueError(
            "Historical record contains unreviewed fields."
        )

    created_at = record.get("created_at")

    if not isinstance(created_at, str):
        raise ValueError("Historical timestamp missing.")

    parsed = datetime.fromisoformat(
        created_at.replace("Z", "+00:00")
    )

    if parsed.tzinfo is None:
        raise ValueError(
            "Historical timestamp must be timezone-aware."
        )

    if not isinstance(record.get("metadata"), dict):
        raise ValueError("Invalid historical metadata.")

    layers = record.get("affected_layers")

    if (
        not isinstance(layers, list)
        or any(
            not isinstance(layer, str)
            or not layer
            for layer in layers
        )
        or len(set(layers)) != len(layers)
    ):
        raise ValueError("Invalid historical layer structure.")

    trigger = record.get("trigger")

    if kind == "rebuild":

        if trigger not in (
            "document_changed",
            "clear_session",
        ):
            raise ValueError(
                "Unreviewed historical rebuild trigger."
            )

        if not layers:
            raise ValueError(
                "Unreviewed empty historical rebuild."
            )

        category = "historical_rebuild"

        reason = (
            "Original execution identity and completion "
            "cannot be established."
        )

    elif trigger == "rebuild_processed":

        if layers != CURRENT_RELOAD_LAYERS:
            raise ValueError(
                "Unreviewed historical reload layer contract."
            )

        category = "historical_rebuild_notification"

        reason = (
            "Historical notification lacks verified "
            "operation and completion identity."
        )

    elif trigger == "active_phrase_pool_changed":

        if not layers:

            category = "historical_invalid_notification"

            reason = (
                "Historical notification has no affected layers."
            )

        elif layers == CURRENT_RELOAD_LAYERS:

            category = "historical_obsolete_notification"

            reason = (
                "Historical notification uses an obsolete trigger."
            )

        else:

            raise ValueError(
                "Unreviewed obsolete notification layer contract."
            )

    else:

        raise ValueError(
            "Unreviewed historical reload trigger."
        )

    return {
        "category": category,
        "disposition": "retained_as_non_executable_evidence",
        "reason": reason,
        "execution_performed_by_reconciliation": False,
        "completion_verified": False,
        "completion_receipt_created": False,
        "operationally_eligible": False,
        "record_fingerprint": _fingerprint(record),
    }


def _backend(kind):

    _require_kind(kind)

    if kind == "rebuild":

        return (
            rebuild_governance,
            rebuild_governance.load_rebuild_queue,
            rebuild_governance.save_rebuild_queue,
            rebuild_governance._rebuild_queue_mutation,
        )

    return (
        reload_governance,
        reload_governance.load_reload_queue,
        reload_governance.save_reload_queue,
        reload_governance._reload_queue_mutation,
    )


def _reject_path_redirection(path):

    path = Path(path).absolute()

    for component in (
        *reversed(path.parents),
        path,
    ):

        try:
            metadata = component.lstat()

        except FileNotFoundError:
            continue

        if (
            stat.S_ISLNK(metadata.st_mode)
            or getattr(
                metadata,
                "st_file_attributes",
                0
            ) & 0x400
        ):
            raise RuntimeError(
                "Unsafe historical reconciliation path."
            )


def historical_disposition_path_v1(
    *,
    kind,
    workspace_id,
):

    _require_workspace(workspace_id)

    module, _, _, _ = _backend(kind)

    path = (
        Path(module.DATA_DIR)
        / f"historical_disposition_{workspace_id}.json"
    )

    _reject_path_redirection(path)

    return path


def _strict_load(path):

    def reject_duplicates(pairs):

        result = {}

        for key, value in pairs:

            if key in result:
                raise ValueError("Duplicate JSON key.")

            result[key] = value

        return result

    def reject_constant(value):

        raise ValueError("Invalid JSON constant.")

    return json.loads(
        path.read_text(encoding="utf-8-sig"),
        object_pairs_hook=reject_duplicates,
        parse_constant=reject_constant,
    )


def _build_evidence(
    *,
    kind,
    workspace_id,
    records,
):

    if not isinstance(records, list) or not records:
        raise ValueError(
            "Explicit historical record list required."
        )

    entries = []

    for position, record in enumerate(records):

        classification = classify_historical_record_v1(
            kind=kind,
            workspace_id=workspace_id,
            record=record,
        )

        entries.append({
            "historical_position": position,
            "record": record,
            **classification,
        })

    payload = {
        "schema": SCHEMA,
        "workspace_id": workspace_id,
        "governance_kind": kind,
        "record_count": len(entries),
        "source_records_fingerprint": _fingerprint(records),
        "records": entries,
        "historical_completion_certified": False,
    }

    return payload


def _validate_evidence(
    *,
    kind,
    workspace_id,
    evidence,
):

    if not isinstance(evidence, dict):
        raise RuntimeError("Invalid historical evidence.")

    entries = evidence.get("records")

    if not isinstance(entries, list) or not entries:
        raise RuntimeError("Historical evidence records missing.")

    records = []

    for entry in entries:

        if not isinstance(entry, dict):
            raise RuntimeError("Invalid evidence entry.")

        records.append(entry.get("record"))

    expected = _build_evidence(
        kind=kind,
        workspace_id=workspace_id,
        records=records,
    )

    if evidence != expected:
        raise RuntimeError(
            "Historical evidence integrity mismatch."
        )

    return records


def _persist_evidence_once(path, evidence):

    _reject_path_redirection(path)

    if path.exists():
        raise RuntimeError(
            "Historical evidence already exists."
        )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    encoded = json.dumps(
        evidence,
        indent=2,
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")

    fd, name = tempfile.mkstemp(
        prefix=".historical_disposition_",
        suffix=".tmp",
        dir=path.parent,
    )

    temporary = Path(name)

    try:

        with os.fdopen(fd, "wb") as handle:

            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())

        if temporary.read_bytes() != encoded:
            raise RuntimeError("Evidence staging mismatch.")

        _reject_path_redirection(path)

        # Publish without overwriting existing evidence.
        os.link(temporary, path)

        if path.read_bytes() != encoded:
            raise RuntimeError("Evidence readback mismatch.")

    finally:

        if temporary.exists():
            temporary.unlink()


def reconcile_historical_governance_v1(
    *,
    kind,
    workspace_id,
    expected_records,
):

    _require_workspace(workspace_id)

    module, load_queue, save_queue, transaction = (
        _backend(kind)
    )

    expected = _build_evidence(
        kind=kind,
        workspace_id=workspace_id,
        records=expected_records,
    )

    @transaction
    def reconcile_locked(workspace_id):

        path = historical_disposition_path_v1(
            kind=kind,
            workspace_id=workspace_id,
        )

        queue = load_queue(workspace_id)

        historical = [
            record for record in queue
            if record.get("event_id") is None
        ]

        active = [
            record for record in queue
            if record.get("event_id") is not None
        ]

        existing = path.exists()

        if existing:

            persisted = _strict_load(path)

            _validate_evidence(
                kind=kind,
                workspace_id=workspace_id,
                evidence=persisted,
            )

            if persisted != expected:
                raise RuntimeError(
                    "Existing historical evidence conflicts "
                    "with the approved reconciliation."
                )

        if not historical:

            if not existing:
                raise RuntimeError(
                    "Expected historical records are missing."
                )

            return {
                "ok": True,
                "workspace_id": workspace_id,
                "kind": kind,
                "status": "already_reconciled",
                "historical_preserved": len(expected_records),
                "historical_removed_from_queue": 0,
                "active_records_preserved": len(active),
                "historical_executed": 0,
                "completion_receipts_created": 0,
            }

        # Preserve order and multiplicity, including duplicates.
        if historical != expected_records:
            raise RuntimeError(
                "Historical queue differs from approved records."
            )

        if not existing:

            _persist_evidence_once(
                path,
                expected,
            )

        persisted = _strict_load(path)

        _validate_evidence(
            kind=kind,
            workspace_id=workspace_id,
            evidence=persisted,
        )

        if persisted != expected:
            raise RuntimeError(
                "Historical evidence verification failed."
            )

        # Remove historical queue membership only after
        # exact evidence has been persisted and verified.
        save_queue(workspace_id, active)

        if load_queue(workspace_id) != active:
            raise RuntimeError(
                "Operational queue verification failed."
            )

        return {
            "ok": True,
            "workspace_id": workspace_id,
            "kind": kind,
            "status": "reconciled",
            "historical_preserved": len(expected_records),
            "historical_removed_from_queue": len(historical),
            "active_records_preserved": len(active),
            "historical_executed": 0,
            "completion_receipts_created": 0,
        }

    return reconcile_locked(workspace_id)

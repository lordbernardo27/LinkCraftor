"""Canonical UUCD Option 3 engine.

The engine converts one frozen WUC package into a Universal Handoff
Envelope containing:

1. A canonical UUCD record without content_body.
2. A transient Universal Body Payload containing the exact full body.
3. A binding record proving both components belong together.

No persistence, Body Store writing, runtime execution, queueing,
semantic processing, truncation, or summarization occurs here.
"""

from __future__ import annotations

import hashlib
import re
from copy import deepcopy
from typing import Any, Mapping


UUCD_SCHEMA_VERSION = (
    "universal_unified_content_document_v2"
)

BODY_PAYLOAD_SCHEMA_VERSION = (
    "universal_body_payload_v1"
)

HANDOFF_ENVELOPE_SCHEMA_VERSION = (
    "universal_handoff_envelope_v1"
)

UUCD_ENGINE_VERSION = (
    "uucd_engine_v1_option3_bound_body_payload"
)

SUPPORTED_SOURCE_TYPES = {
    "website",
    "uploaded_document",
    "pdf",
    "api",
    "database",
}

REQUIRED_WUC_FIELDS = {
    "schema_version",
    "engine_version",
    "content_id",
    "document_id",
    "workspace_id",
    "source_type",
    "source_format",
    "source_identity",
    "title",
    "h1",
    "headings",
    "canonical_url",
    "content_body",
    "content_hash",
    "body_length",
    "body_word_count",
    "structure",
    "metadata",
    "handoff",
}

REQUIRED_WUC_HANDOFF_FIELDS = {
    "next_stage",
    "eligible_for_uucd",
    "body_field",
    "full_body_handoff",
}

REQUIRED_UUCD_RECORD_FIELDS = {
    "schema_version",
    "engine_version",
    "document_id",
    "workspace_id",
    "source_id",
    "source_type",
    "source_name",
    "source_format",
    "source_identity",
    "title",
    "h1",
    "headings",
    "canonical_url",
    "structure",
    "content_hash",
    "content_ref",
    "body_ref",
    "body_status",
    "body_length",
    "body_word_count",
    "metadata",
    "lifecycle",
    "versioning",
    "provenance",
    "handoff",
}

REQUIRED_BODY_PAYLOAD_FIELDS = {
    "payload_schema_version",
    "document_id",
    "workspace_id",
    "source_type",
    "content_body",
    "content_hash",
    "body_length",
    "body_word_count",
    "body_ref",
    "content_encoding",
}

REQUIRED_BINDING_FIELDS = {
    "document_id",
    "workspace_id",
    "source_type",
    "content_hash",
    "body_length",
    "body_word_count",
    "body_ref",
    "binding_hash",
    "binding_status",
}

BINDING_FIELD_NAMES = (
    "document_id",
    "workspace_id",
    "source_type",
    "content_hash",
    "body_length",
    "body_word_count",
    "body_ref",
)


class UUCDContractError(
    ValueError
):
    """Raised when a WUC package or handoff envelope is invalid."""


def _require_mapping(
    value: Any,
    *,
    field_name: str,
) -> Mapping[str, Any]:
    if not isinstance(
        value,
        Mapping,
    ):
        raise UUCDContractError(
            field_name
            + " must be a mapping."
        )

    return value


def _require_non_empty_string(
    value: Any,
    *,
    field_name: str,
) -> str:
    if not isinstance(
        value,
        str,
    ):
        raise UUCDContractError(
            field_name
            + " must be a string."
        )

    normalized = value.strip()

    if not normalized:
        raise UUCDContractError(
            field_name
            + " must not be empty."
        )

    return normalized


def _optional_string(
    value: Any,
) -> str:
    if value is None:
        return ""

    return str(
        value
    ).strip()


def _slugify(
    value: str,
) -> str:
    slug = re.sub(
        r"[^a-zA-Z0-9]+",
        "-",
        value,
    ).strip(
        "-"
    ).lower()

    return (
        slug[
            :100
        ]
        or "document"
    )


def compute_canonical_content_hash_v1(
    content_body: str,
) -> str:
    """Hash the exact body without normalization."""

    if not isinstance(
        content_body,
        str,
    ):
        raise UUCDContractError(
            "content_body must be a string."
        )

    if not content_body:
        raise UUCDContractError(
            "content_body must not be empty."
        )

    return hashlib.sha256(
        content_body.encode(
            "utf-8"
        )
    ).hexdigest()


def _stable_document_id(
    *,
    workspace_id: str,
    source_type: str,
    source_record_id: str,
) -> str:
    identity = "\x00".join(
        (
            workspace_id,
            source_type,
            source_record_id,
        )
    )

    digest = hashlib.sha256(
        identity.encode(
            "utf-8"
        )
    ).hexdigest()

    return (
        "uucd_"
        + digest[
            :32
        ]
    )


def _stable_content_ref(
    *,
    workspace_id: str,
    document_id: str,
) -> str:
    return (
        "backend/server/data/"
        "universal_unified_content_documents/"
        + workspace_id
        + "/documents/"
        + document_id
        + ".json"
    )


def _stable_body_ref(
    *,
    workspace_id: str,
    document_id: str,
    title: str,
) -> str:
    filename = (
        _slugify(
            title
        )
        + "_"
        + document_id[
            -12:
        ]
        + ".txt"
    )

    return (
        "backend/server/data/"
        "universal_article_body_store/"
        + workspace_id
        + "/bodies/"
        + filename
    )


def _binding_hash(
    values: Mapping[str, Any],
) -> str:
    serialized = "\x00".join(
        str(
            values[
                field
            ]
        )
        for field in BINDING_FIELD_NAMES
    )

    return hashlib.sha256(
        serialized.encode(
            "utf-8"
        )
    ).hexdigest()


def _validate_wuc_contract(
    wuc_package: Mapping[str, Any],
) -> dict[str, Any]:
    missing_fields = sorted(
        REQUIRED_WUC_FIELDS
        - set(
            wuc_package
        )
    )

    if missing_fields:
        raise UUCDContractError(
            "WUC package is missing fields: "
            + ", ".join(
                missing_fields
            )
        )

    workspace_id = _require_non_empty_string(
        wuc_package.get(
            "workspace_id"
        ),
        field_name="workspace_id",
    )

    source_type = _require_non_empty_string(
        wuc_package.get(
            "source_type"
        ),
        field_name="source_type",
    ).casefold()

    if source_type not in SUPPORTED_SOURCE_TYPES:
        raise UUCDContractError(
            "Unsupported source_type: "
            + source_type
        )

    source_format = _require_non_empty_string(
        wuc_package.get(
            "source_format"
        ),
        field_name="source_format",
    )

    content_id = _require_non_empty_string(
        wuc_package.get(
            "content_id"
        ),
        field_name="content_id",
    )

    title = _require_non_empty_string(
        wuc_package.get(
            "title"
        ),
        field_name="title",
    )

    content_body = _require_non_empty_string(
        wuc_package.get(
            "content_body"
        ),
        field_name="content_body",
    )

    source_identity = _require_mapping(
        wuc_package.get(
            "source_identity"
        ),
        field_name="source_identity",
    )

    source_record_id = _require_non_empty_string(
        source_identity.get(
            "source_record_id"
        ),
        field_name=(
            "source_identity.source_record_id"
        ),
    )

    structure = _require_mapping(
        wuc_package.get(
            "structure"
        ),
        field_name="structure",
    )

    metadata = _require_mapping(
        wuc_package.get(
            "metadata"
        ),
        field_name="metadata",
    )

    handoff = _require_mapping(
        wuc_package.get(
            "handoff"
        ),
        field_name="handoff",
    )

    missing_handoff = sorted(
        REQUIRED_WUC_HANDOFF_FIELDS
        - set(
            handoff
        )
    )

    if missing_handoff:
        raise UUCDContractError(
            "WUC handoff is missing fields: "
            + ", ".join(
                missing_handoff
            )
        )

    if handoff.get(
        "eligible_for_uucd"
    ) is not True:
        raise UUCDContractError(
            "WUC package is not eligible for UUCD."
        )

    if handoff.get(
        "full_body_handoff"
    ) is not True:
        raise UUCDContractError(
            "WUC does not certify full-body handoff."
        )

    if handoff.get(
        "body_field"
    ) != "content_body":
        raise UUCDContractError(
            "WUC handoff body_field must be content_body."
        )

    if metadata.get(
        "complete_content_preserved"
    ) is not True:
        raise UUCDContractError(
            "WUC does not certify complete content."
        )

    for field in (
        "content_reduction_performed",
        "summarization_performed",
        "truncation_performed",
        "word_count_limit_applied",
    ):
        if metadata.get(
            field
        ) is not False:
            raise UUCDContractError(
                "WUC metadata violates frozen rule: "
                + field
            )

    supplied_hash = _require_non_empty_string(
        wuc_package.get(
            "content_hash"
        ),
        field_name="content_hash",
    )

    calculated_hash = (
        compute_canonical_content_hash_v1(
            content_body
        )
    )

    if supplied_hash != calculated_hash:
        raise UUCDContractError(
            "WUC content_hash does not match content_body."
        )

    body_length = wuc_package.get(
        "body_length"
    )

    if (
        not isinstance(
            body_length,
            int,
        )
        or body_length
        != len(
            content_body
        )
    ):
        raise UUCDContractError(
            "WUC body_length is invalid."
        )

    body_word_count = wuc_package.get(
        "body_word_count"
    )

    if (
        not isinstance(
            body_word_count,
            int,
        )
        or body_word_count
        <= 0
    ):
        raise UUCDContractError(
            "WUC body_word_count is invalid."
        )

    return {
        "workspace_id":
            workspace_id,

        "source_type":
            source_type,

        "source_format":
            source_format,

        "content_id":
            content_id,

        "title":
            title,

        "content_body":
            content_body,

        "content_hash":
            calculated_hash,

        "body_length":
            body_length,

        "body_word_count":
            body_word_count,

        "source_identity":
            source_identity,

        "source_record_id":
            source_record_id,

        "structure":
            structure,

        "metadata":
            metadata,
    }



def _validate_uduc_contract_v1(
    uduc_package: Mapping[str, Any],
) -> dict[str, Any]:
    """
    Validate the canonical Uploaded Document UDUC input
    before convergence into the Current Canonical
    Option-3 UUCD handoff envelope.

    This validator does not reread the source file,
    rerun extraction, rerun normalization, or mutate
    the supplied UDUC mapping.
    """

    uduc = _require_mapping(
        uduc_package,
        field_name="uduc_package",
    )

    expected_schema = (
        "uploaded_document_unified_content_v2"
    )

    expected_pipeline = (
        "uploaded_document_uduc_pipeline_v2"
    )

    if uduc.get(
        "schema_version"
    ) != expected_schema:
        raise UUCDContractError(
            "UDUC schema_version is invalid."
        )

    if uduc.get(
        "pipeline_version"
    ) != expected_pipeline:
        raise UUCDContractError(
            "UDUC pipeline_version is invalid."
        )

    if uduc.get(
        "source_type"
    ) != "uploaded_document":
        raise UUCDContractError(
            "UDUC source_type must be "
            "'uploaded_document'."
        )

    required_strings = (
        "workspace_id",
        "document_id",
        "source_format",
        "original_filename",
        "stored_filename",
        "stored_path",
        "title",
        "content_body",
        "extraction_status",
        "extraction_created_at",
        "normalization_status",
        "normalization_version",
        "normalized_at",
        "created_at",
    )

    for field in required_strings:
        value = uduc.get(
            field
        )

        if (
            not isinstance(
                value,
                str,
            )
            or not value
        ):
            raise UUCDContractError(
                f"UDUC {field} must be a "
                "non-empty string."
            )

    confidence = uduc.get(
        "extraction_confidence"
    )

    if (
        not isinstance(
            confidence,
            (int, float),
        )
        or isinstance(
            confidence,
            bool,
        )
    ):
        raise UUCDContractError(
            "UDUC extraction_confidence must "
            "be numeric."
        )

    headings = uduc.get(
        "headings"
    )

    if not isinstance(
        headings,
        list,
    ):
        raise UUCDContractError(
            "UDUC headings must be a list."
        )

    if not all(
        isinstance(
            heading,
            str,
        )
        for heading in headings
    ):
        raise UUCDContractError(
            "UDUC headings must contain "
            "strings only."
        )

    h1 = uduc.get(
        "h1"
    )

    if not isinstance(
        h1,
        str,
    ):
        raise UUCDContractError(
            "UDUC h1 must be a string."
        )

    structure = _require_mapping(
        uduc.get(
            "structure"
        ),
        field_name="uduc.structure",
    )

    metadata = _require_mapping(
        uduc.get(
            "metadata"
        ),
        field_name="uduc.metadata",
    )

    expected_structure_version = (
        "uduc_structure_v1_2"
    )

    if structure.get(
        "structure_version"
    ) != expected_structure_version:
        raise UUCDContractError(
            "UDUC structure_version is invalid."
        )

    return dict(
        uduc
    )


def build_transient_uucd_from_uduc_v1(
    uduc_package: Mapping[str, Any],
) -> dict[str, Any]:
    """
    Build the Current Canonical Option-3 UUCD
    Universal Handoff Envelope from canonical
    Uploaded Document UDUC.

    Boundary:
        canonical UDUC
        -> transient UUCD record
        -> body payload
        -> binding
        -> READY_FOR_BODY_STORE envelope

    This function does not:
        - reread the uploaded source file
        - rerun extraction
        - rerun normalization
        - convert UDUC into WUC
        - execute semantic intelligence
        - execute scorer/highlight/runtime logic
        - write the Body Store
        - persist the finalized UUCD
    """

    from copy import deepcopy

    validated = _validate_uduc_contract_v1(
        uduc_package
    )

    workspace_id = validated[
        "workspace_id"
    ]

    source_type = (
        "uploaded_document"
    )

    source_record_id = validated[
        "document_id"
    ]

    title = validated[
        "title"
    ]

    content_body = validated[
        "content_body"
    ]

    source_format = validated[
        "source_format"
    ]

    metadata_in = _require_mapping(
        validated[
            "metadata"
        ],
        field_name="uduc.metadata",
    )

    structure_in = _require_mapping(
        validated[
            "structure"
        ],
        field_name="uduc.structure",
    )

    source_metadata = _require_mapping(
        metadata_in.get(
            "source_metadata",
            {},
        ),
        field_name=(
            "uduc.metadata.source_metadata"
        ),
    )

    normalization_details = (
        metadata_in.get(
            "normalization",
            {},
        )
    )

    if not isinstance(
        normalization_details,
        Mapping,
    ):
        raise UUCDContractError(
            "UDUC metadata.normalization must "
            "be a mapping."
        )

    metadata_boundary = (
        metadata_in.get(
            "boundary",
            {},
        )
    )

    if not isinstance(
        metadata_boundary,
        Mapping,
    ):
        raise UUCDContractError(
            "UDUC metadata.boundary must "
            "be a mapping."
        )

    document_id = _stable_document_id(
        workspace_id=workspace_id,
        source_type=source_type,
        source_record_id=source_record_id,
    )

    content_ref = _stable_content_ref(
        workspace_id=workspace_id,
        document_id=document_id,
    )

    body_ref = _stable_body_ref(
        workspace_id=workspace_id,
        document_id=document_id,
        title=title,
    )

    content_hash = (
        compute_canonical_content_hash_v1(
            content_body
        )
    )

    body_length = len(
        content_body
    )

    body_word_count = len(
        content_body.split()
    )

    original_filename = validated[
        "original_filename"
    ]

    stored_filename = validated[
        "stored_filename"
    ]

    source_name = (
        original_filename
        or stored_filename
        or source_record_id
    )

    source_identity = {
        "source_record_id":
            source_record_id,

        "original_filename":
            original_filename,

        "stored_filename":
            stored_filename,

        "stored_path":
            validated[
                "stored_path"
            ],
    }

    for optional_key in (
        "source_snapshot_reference",
        "version_asset_reference",
    ):
        optional_value = (
            source_metadata.get(
                optional_key
            )
        )

        if (
            isinstance(
                optional_value,
                str,
            )
            and optional_value.strip()
        ):
            source_identity[
                optional_key
            ] = optional_value

    uucd_metadata = {
        "uduc_schema_version":
            validated[
                "schema_version"
            ],

        "uduc_pipeline_version":
            validated[
                "pipeline_version"
            ],

        "uduc_created_at":
            validated[
                "created_at"
            ],

        "uduc_structure_version":
            structure_in.get(
                "structure_version"
            ),

        "complete_content_preserved":
            True,

        "content_body_in_uucd_record":
            False,

        "body_transport":
            "UNIVERSAL_BODY_PAYLOAD",

        "content_reduction_performed":
            False,

        "summarization_performed":
            False,

        "truncation_performed":
            False,

        "word_count_limit_applied":
            False,

        "semantic_processing_performed":
            False,

        "persistence_status":
            "NOT_PERSISTED",

        "source_metadata":
            deepcopy(
                dict(
                    source_metadata
                )
            ),

        "extraction": {
            "status":
                validated[
                    "extraction_status"
                ],

            "confidence":
                validated[
                    "extraction_confidence"
                ],

            "created_at":
                validated[
                    "extraction_created_at"
                ],

            "method":
                metadata_in.get(
                    "extraction_method"
                ),

            "timestamp":
                metadata_in.get(
                    "extraction_timestamp"
                ),

            "source_format":
                source_format,

            "extension":
                metadata_in.get(
                    "extension"
                ),

            "file_size":
                metadata_in.get(
                    "file_size"
                ),

            "source_metadata":
                deepcopy(
                    dict(
                        source_metadata
                    )
                ),
        },

        "normalization": {
            "status":
                validated[
                    "normalization_status"
                ],

            "version":
                validated[
                    "normalization_version"
                ],

            "normalized_at":
                validated[
                    "normalized_at"
                ],

            "details":
                deepcopy(
                    dict(
                        normalization_details
                    )
                ),

            "boundary":
                deepcopy(
                    dict(
                        metadata_boundary
                    )
                ),
        },
    }

    uucd_record = {
        "schema_version":
            UUCD_SCHEMA_VERSION,

        "engine_version":
            UUCD_ENGINE_VERSION,

        "document_id":
            document_id,

        "workspace_id":
            workspace_id,

        "source_id":
            source_record_id,

        "source_type":
            source_type,

        "source_name":
            source_name,

        "source_format":
            source_format,

        "source_identity":
            source_identity,

        "title":
            title,

        "h1":
            validated[
                "h1"
            ],

        "headings":
            deepcopy(
                validated[
                    "headings"
                ]
            ),

        "canonical_url":
            "",

        "structure":
            deepcopy(
                dict(
                    structure_in
                )
            ),

        "content_hash":
            content_hash,

        "content_ref":
            content_ref,

        "body_ref":
            body_ref,

        "body_status":
            "PENDING_BODY_STORE_WRITE",

        "body_length":
            body_length,

        "body_word_count":
            body_word_count,

        "metadata":
            uucd_metadata,

        "lifecycle": {
            "authorization_status":
                "PENDING_SOURCE_AUTHORIZATION",

            "lifecycle_status":
                "ACTIVE_PENDING_REGISTRY_ALIGNMENT",

            "disconnect_behavior":
                "PENDING_LIFECYCLE_POLICY",

            "purge_status":
                "NOT_REQUESTED",
        },

        "versioning": {
            "source_snapshot_reference":
                _optional_string(
                    source_identity.get(
                        "source_snapshot_reference"
                    )
                ),

            "version_asset_reference":
                _optional_string(
                    source_identity.get(
                        "version_asset_reference"
                    )
                ),

            "version_status":
                "PENDING_VERSION_REGISTRY_ALIGNMENT",
        },

        "provenance": {
            "input_stage":
                "uploaded_document_unified_content",

            "input_content_id":
                source_record_id,

            "source_record_id":
                source_record_id,

            "full_body_received_from_uduc":
                True,

            "full_body_moved_to_body_payload":
                True,

            "body_hash_verified":
                True,

            "body_length_verified":
                True,
        },

        "handoff": {
            "next_stage":
                "universal_article_body_store",

            "eligible_for_body_store":
                True,

            "body_transport":
                "body_payload",

            "body_ref":
                body_ref,

            "content_ref":
                content_ref,

            "requires_verified_body_before_persistence":
                True,
        },
    }

    body_payload = {
        "payload_schema_version":
            BODY_PAYLOAD_SCHEMA_VERSION,

        "document_id":
            document_id,

        "workspace_id":
            workspace_id,

        "source_type":
            source_type,

        "content_body":
            content_body,

        "content_hash":
            content_hash,

        "body_length":
            body_length,

        "body_word_count":
            body_word_count,

        "body_ref":
            body_ref,

        "content_encoding":
            "utf-8",
    }

    if (
        compute_canonical_content_hash_v1(
            body_payload[
                "content_body"
            ]
        )
        != content_hash
    ):
        raise UUCDContractError(
            "UDUC body hash verification failed."
        )

    if (
        len(
            body_payload[
                "content_body"
            ]
        )
        != body_length
    ):
        raise UUCDContractError(
            "UDUC body length verification failed."
        )

    binding_values = {
        field:
            uucd_record[
                field
            ]
        for field in BINDING_FIELD_NAMES
    }

    binding = {
        **binding_values,

        "binding_hash":
            _binding_hash(
                binding_values
            ),

        "binding_status":
            "BOUND_AND_VERIFIED",
    }

    envelope = {
        "envelope_schema_version":
            HANDOFF_ENVELOPE_SCHEMA_VERSION,

        "engine_version":
            UUCD_ENGINE_VERSION,

        "uucd_record":
            uucd_record,

        "body_payload":
            body_payload,

        "binding":
            binding,

        "envelope_status":
            "READY_FOR_BODY_STORE",
    }

    validate_universal_handoff_envelope_v1(
        envelope
    )

    return envelope


def build_transient_uucd_from_wuc_v1(
    wuc_package: Mapping[str, Any],
) -> dict[str, Any]:
    """Create the frozen Option 3 Universal Handoff Envelope."""

    wuc = _require_mapping(
        wuc_package,
        field_name="wuc_package",
    )

    validated = _validate_wuc_contract(
        wuc
    )

    workspace_id = validated[
        "workspace_id"
    ]

    source_type = validated[
        "source_type"
    ]

    source_identity = deepcopy(
        dict(
            validated[
                "source_identity"
            ]
        )
    )

    source_record_id = validated[
        "source_record_id"
    ]

    title = validated[
        "title"
    ]

    document_id = _stable_document_id(
        workspace_id=workspace_id,
        source_type=source_type,
        source_record_id=source_record_id,
    )

    content_ref = _stable_content_ref(
        workspace_id=workspace_id,
        document_id=document_id,
    )

    body_ref = _stable_body_ref(
        workspace_id=workspace_id,
        document_id=document_id,
        title=title,
    )

    content_hash = validated[
        "content_hash"
    ]

    body_length = validated[
        "body_length"
    ]

    body_word_count = validated[
        "body_word_count"
    ]

    source_name = (
        _optional_string(
            source_identity.get(
                "canonical_url"
            )
        )
        or _optional_string(
            source_identity.get(
                "original_filename"
            )
        )
        or _optional_string(
            source_identity.get(
                "filename"
            )
        )
        or source_record_id
    )

    uucd_record = {
        "schema_version":
            UUCD_SCHEMA_VERSION,

        "engine_version":
            UUCD_ENGINE_VERSION,

        "document_id":
            document_id,

        "workspace_id":
            workspace_id,

        "source_id":
            source_record_id,

        "source_type":
            source_type,

        "source_name":
            source_name,

        "source_format":
            validated[
                "source_format"
            ],

        "source_identity":
            source_identity,

        "title":
            title,

        "h1":
            _optional_string(
                wuc.get(
                    "h1"
                )
            ),

        "headings":
            deepcopy(
                list(
                    wuc.get(
                        "headings"
                    )
                    or []
                )
            ),

        "canonical_url":
            _optional_string(
                wuc.get(
                    "canonical_url"
                )
            ),

        "structure":
            deepcopy(
                dict(
                    validated[
                        "structure"
                    ]
                )
            ),

        "content_hash":
            content_hash,

        "content_ref":
            content_ref,

        "body_ref":
            body_ref,

        "body_status":
            "PENDING_BODY_STORE_WRITE",

        "body_length":
            body_length,

        "body_word_count":
            body_word_count,

        "metadata": {
            "wuc_schema_version":
                wuc.get(
                    "schema_version"
                ),

            "wuc_engine_version":
                wuc.get(
                    "engine_version"
                ),

            "wuc_content_id":
                validated[
                    "content_id"
                ],

            "complete_content_preserved":
                True,

            "content_body_in_uucd_record":
                False,

            "body_transport":
                "UNIVERSAL_BODY_PAYLOAD",

            "content_reduction_performed":
                False,

            "summarization_performed":
                False,

            "truncation_performed":
                False,

            "word_count_limit_applied":
                False,

            "semantic_processing_performed":
                False,

            "persistence_status":
                "NOT_PERSISTED",
        },

        "lifecycle": {
            "authorization_status":
                "PENDING_SOURCE_AUTHORIZATION",

            "lifecycle_status":
                "ACTIVE_PENDING_REGISTRY_ALIGNMENT",

            "disconnect_behavior":
                "PENDING_LIFECYCLE_POLICY",

            "purge_status":
                "NOT_REQUESTED",
        },

        "versioning": {
            "source_snapshot_reference":
                _optional_string(
                    source_identity.get(
                        "source_snapshot_reference"
                    )
                ),

            "version_asset_reference":
                _optional_string(
                    source_identity.get(
                        "version_asset_reference"
                    )
                ),

            "version_status":
                "PENDING_VERSION_REGISTRY_ALIGNMENT",
        },

        "provenance": {
            "input_stage":
                "website_unified_content",

            "input_content_id":
                validated[
                    "content_id"
                ],

            "source_record_id":
                source_record_id,

            "full_body_received_from_wuc":
                True,

            "full_body_moved_to_body_payload":
                True,

            "body_hash_verified":
                True,

            "body_length_verified":
                True,
        },

        "handoff": {
            "next_stage":
                "universal_article_body_store",

            "eligible_for_body_store":
                True,

            "body_transport":
                "body_payload",

            "body_ref":
                body_ref,

            "content_ref":
                content_ref,

            "requires_verified_body_before_persistence":
                True,
        },
    }

    body_payload = {
        "payload_schema_version":
            BODY_PAYLOAD_SCHEMA_VERSION,

        "document_id":
            document_id,

        "workspace_id":
            workspace_id,

        "source_type":
            source_type,

        "content_body":
            validated[
                "content_body"
            ],

        "content_hash":
            content_hash,

        "body_length":
            body_length,

        "body_word_count":
            body_word_count,

        "body_ref":
            body_ref,

        "content_encoding":
            "utf-8",
    }

    binding_values = {
        field:
            uucd_record[
                field
            ]
        for field in BINDING_FIELD_NAMES
    }

    binding = {
        **binding_values,

        "binding_hash":
            _binding_hash(
                binding_values
            ),

        "binding_status":
            "BOUND_AND_VERIFIED",
    }

    envelope = {
        "envelope_schema_version":
            HANDOFF_ENVELOPE_SCHEMA_VERSION,

        "engine_version":
            UUCD_ENGINE_VERSION,

        "uucd_record":
            uucd_record,

        "body_payload":
            body_payload,

        "binding":
            binding,

        "envelope_status":
            "READY_FOR_BODY_STORE",
    }

    validate_universal_handoff_envelope_v1(
        envelope
    )

    return envelope


def validate_universal_handoff_envelope_v1(
    envelope: Mapping[str, Any],
) -> bool:
    """Validate the UUCD record, body payload, and binding."""

    envelope_mapping = _require_mapping(
        envelope,
        field_name="envelope",
    )

    uucd_record = _require_mapping(
        envelope_mapping.get(
            "uucd_record"
        ),
        field_name="uucd_record",
    )

    body_payload = _require_mapping(
        envelope_mapping.get(
            "body_payload"
        ),
        field_name="body_payload",
    )

    binding = _require_mapping(
        envelope_mapping.get(
            "binding"
        ),
        field_name="binding",
    )

    missing_record_fields = sorted(
        REQUIRED_UUCD_RECORD_FIELDS
        - set(
            uucd_record
        )
    )

    if missing_record_fields:
        raise UUCDContractError(
            "UUCD record is missing fields: "
            + ", ".join(
                missing_record_fields
            )
        )

    if "content_body" in uucd_record:
        raise UUCDContractError(
            "UUCD record must not contain content_body."
        )

    missing_payload_fields = sorted(
        REQUIRED_BODY_PAYLOAD_FIELDS
        - set(
            body_payload
        )
    )

    if missing_payload_fields:
        raise UUCDContractError(
            "Body payload is missing fields: "
            + ", ".join(
                missing_payload_fields
            )
        )

    missing_binding_fields = sorted(
        REQUIRED_BINDING_FIELDS
        - set(
            binding
        )
    )

    if missing_binding_fields:
        raise UUCDContractError(
            "Binding is missing fields: "
            + ", ".join(
                missing_binding_fields
            )
        )

    for field in BINDING_FIELD_NAMES:
        record_value = uucd_record.get(
            field
        )

        payload_value = body_payload.get(
            field
        )

        binding_value = binding.get(
            field
        )

        if not (
            record_value
            == payload_value
            == binding_value
        ):
            raise UUCDContractError(
                "Envelope binding mismatch for field: "
                + field
            )

    calculated_body_hash = (
        compute_canonical_content_hash_v1(
            body_payload[
                "content_body"
            ]
        )
    )

    if calculated_body_hash != body_payload[
        "content_hash"
    ]:
        raise UUCDContractError(
            "Body payload content_hash is invalid."
        )

    if len(
        body_payload[
            "content_body"
        ]
    ) != body_payload[
        "body_length"
    ]:
        raise UUCDContractError(
            "Body payload body_length is invalid."
        )

    expected_binding_hash = _binding_hash(
        {
            field:
                binding[
                    field
                ]
            for field in BINDING_FIELD_NAMES
        }
    )

    if binding.get(
        "binding_hash"
    ) != expected_binding_hash:
        raise UUCDContractError(
            "Binding hash is invalid."
        )

    if binding.get(
        "binding_status"
    ) != "BOUND_AND_VERIFIED":
        raise UUCDContractError(
            "Binding status is invalid."
        )

    if uucd_record.get(
        "body_status"
    ) != "PENDING_BODY_STORE_WRITE":
        raise UUCDContractError(
            "UUCD body_status must be PENDING_BODY_STORE_WRITE."
        )

    if envelope_mapping.get(
        "envelope_status"
    ) != "READY_FOR_BODY_STORE":
        raise UUCDContractError(
            "Envelope status must be READY_FOR_BODY_STORE."
        )

    return True


def _stable_version_document_id_v1(
    *,
    workspace_id,
    source_type,
    source_record_id,
    content_hash,
):
    """Generate a deterministic identity for a new content version."""
    import re

    values = (
        workspace_id,
        source_type,
        source_record_id,
    )

    if any(
        not isinstance(value, str)
        or not value.strip()
        or value != value.strip()
        or "\x00" in value
        for value in values
    ):
        raise ValueError("INVALID_CANONICAL_SOURCE_IDENTITY")

    if source_type not in ("website", "uploaded_document"):
        raise ValueError("INVALID_CANONICAL_SOURCE_TYPE")

    if (
        not isinstance(content_hash, str)
        or not re.fullmatch(r"[0-9a-f]{64}", content_hash)
    ):
        raise ValueError("INVALID_CANONICAL_CONTENT_HASH")

    identity = "\x00".join(
        (
            "uucd_content_version_v1",
            workspace_id,
            source_type,
            source_record_id,
            content_hash,
        )
    )

    return "uucd_" + hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()[:32]


def resolve_canonical_version_identity_v1(
    *,
    workspace_id,
    source_type,
    source_record_id,
    content_hash,
    registered_source,
):
    """Resolve registered identity or propose a new version identity.

    The caller must supply authoritative workspace-scoped registry
    evidence. This function does not verify physical artifacts,
    reserve identities, authorize processing, or write storage.
    """
    import re

    from backend.server.stores.source_lifecycle_control import (
        _inspect_source_version_registry_v1,
    )

    proposed_id = _stable_version_document_id_v1(
        workspace_id=workspace_id,
        source_type=source_type,
        source_record_id=source_record_id,
        content_hash=content_hash,
    )

    if registered_source is None:
        return {
            "document_id": proposed_id,
            "disposition": "NEW_VERSION_CANDIDATE",
            "content_hash": content_hash,
        }

    if not isinstance(registered_source, dict):
        raise ValueError("INVALID_REGISTERED_SOURCE")

    if (
        registered_source.get("source_type") != source_type
        or registered_source.get("source_id") != source_record_id
        or registered_source.get(
            "workspace_id", workspace_id
        ) != workspace_id
    ):
        raise ValueError("CANONICAL_SOURCE_IDENTITY_CONFLICT")

    inspected = _inspect_source_version_registry_v1(
        registered_source
    )

    matches = [
        version
        for version in inspected["versions"]
        if version["content_hash"] == content_hash
    ]

    if len(matches) > 1:
        raise ValueError("AMBIGUOUS_CANONICAL_VERSION")

    if matches:
        version = matches[0]
        document_ids = version["document_ids"]

        if len(document_ids) != 1:
            raise ValueError("AMBIGUOUS_CANONICAL_DOCUMENT_ID")

        document_id = document_ids[0]

        if not re.fullmatch(
            r"uucd_[0-9a-f]{32}", document_id
        ):
            raise ValueError("INVALID_REGISTERED_CANONICAL_ID")

        return {
            "document_id": document_id,
            "disposition": "REGISTERED_VERSION_REUSED",
            "content_hash": content_hash,
            "version_role": (
                "CURRENT"
                if version is inspected["latest"]
                else "HISTORICAL"
            ),
        }

    if proposed_id in registered_source.get(
        "document_ids", []
    ):
        raise ValueError("CANONICAL_DOCUMENT_ID_CONFLICT")

    return {
        "document_id": proposed_id,
        "disposition": "NEW_VERSION_CANDIDATE",
        "content_hash": content_hash,
    }


def resolve_physical_canonical_identity_v1(
    *,
    project_root,
    workspace_id,
    source_type,
    source_record_id,
    content_hash,
):
    """Resolve canonical identity using registry and physical evidence.

    Read-only authority. The operational caller must hold the
    applicable transaction lock through resolution and convergence.
    This function does not grant authorization or commit versions.
    """
    from pathlib import Path

    from backend.server.stores import (
        source_lifecycle_control as lifecycle,
    )

    from backend.server.universal_unified_content_document import (
        uucd_persistence_v1 as persistence,
    )

    from backend.server.pipelines.upload_document.upload_recovery_journal_store import (
        _require_safe_recovery_journal_path_v1,
    )

    root = _require_safe_recovery_journal_path_v1(
        Path(project_root),
        directory=True,
    )

    if not (root / "backend/server/main.py").is_file():
        raise ValueError("INVALID_CANONICAL_PROJECT_ROOT")

    workspace_id = persistence._require_workspace_id(
        workspace_id
    )

    expected_registry_path = (
        root
        / "backend/server/data/source_lifecycle_controls"
        / workspace_id
        / ("source_lifecycle_control_" + workspace_id + ".json")
    )

    registry_path = lifecycle.lifecycle_control_path(
        workspace_id
    ).absolute()

    if registry_path != expected_registry_path:
        raise ValueError("CANONICAL_REGISTRY_ROOT_CONFLICT")

    _require_safe_recovery_journal_path_v1(
        registry_path,
        allow_missing=True,
    )

    registry = lifecycle.load_lifecycle_control(
        workspace_id
    )

    if registry.get("workspace_id") != workspace_id:
        raise ValueError("CANONICAL_REGISTRY_WORKSPACE_CONFLICT")

    sources = registry.get("sources")

    if not isinstance(sources, dict):
        raise ValueError("INVALID_CANONICAL_SOURCE_REGISTRY")

    key = lifecycle._source_key(
        source_type,
        source_record_id,
    )

    source = sources.get(key)

    if key in sources and not isinstance(source, dict):
        raise ValueError("INVALID_REGISTERED_SOURCE")

    if source is not None:
        if source.get("source_key") != key:
            raise ValueError("CANONICAL_SOURCE_KEY_CONFLICT")

    identity = {
        "workspace_id": workspace_id,
        "source_type": source_type,
        "source_record_id": source_record_id,
    }

    resolved = resolve_canonical_version_identity_v1(
        **identity,
        content_hash=content_hash,
        registered_source=source,
    )

    proposed_id = resolved["document_id"]
    legacy_id = _stable_document_id(**identity)

    def inspect_physical(document_id):

        ref = _stable_content_ref(
            workspace_id=workspace_id,
            document_id=document_id,
        )

        target = persistence._resolve_canonical_uucd_path(
            project_root=root,
            workspace_id=workspace_id,
            document_id=document_id,
            supplied_content_ref=ref,
        )

        if not target.exists():
            return None

        record = persistence._load_existing_record(target)

        if not isinstance(record, dict):
            raise ValueError("INVALID_PHYSICAL_CANONICAL_RECORD")

        expected = {
            "workspace_id": workspace_id,
            "source_type": source_type,
            "source_id": source_record_id,
            "document_id": document_id,
            "content_ref": ref,
        }

        if any(
            record.get(field) != value
            for field, value in expected.items()
        ):
            raise ValueError("PHYSICAL_CANONICAL_IDENTITY_CONFLICT")

        stored_hash = lifecycle._validate_version_content_hash_v1(
            record.get("content_hash")
        )

        if record.get("schema_version") != "universal_unified_content_document_v2":
            raise ValueError("INVALID_PHYSICAL_CANONICAL_SCHEMA")

        if record.get("body_status") != "STORED_AND_VERIFIED":
            raise ValueError("PHYSICAL_CANONICAL_BODY_UNVERIFIED")

        information = record.get("persistence")

        if (
            not isinstance(information, dict)
            or information.get("persistence_status")
            != "PERSISTED_AND_VERIFIED"
            or information.get("content_body_stored_here")
            is not False
            or "content_body" in record
        ):
            raise ValueError("PHYSICAL_CANONICAL_PERSISTENCE_UNVERIFIED")

        handoff = record.get("handoff")

        if (
            not isinstance(handoff, dict)
            or handoff.get("uucd_persisted") is not True
            or handoff.get("body_store_verified") is not True
        ):
            raise ValueError("PHYSICAL_CANONICAL_HANDOFF_UNVERIFIED")

        body_ref = record.get("body_ref")

        if not isinstance(body_ref, str) or not body_ref.strip():
            raise ValueError("PHYSICAL_CANONICAL_BODY_REFERENCE_MISSING")

        relative = Path(body_ref)

        if (
            relative.is_absolute()
            or ".." in relative.parts
            or ":" in body_ref
            or "\\" in body_ref
        ):
            raise ValueError("UNSAFE_PHYSICAL_CANONICAL_BODY_REFERENCE")

        expected_parent = (
            root
            / "backend/server/data/universal_article_body_store"
            / workspace_id
            / "bodies"
        )

        body_path = root / relative

        if (
            body_path.parent != expected_parent
            or not body_path.name.endswith(
                "_" + document_id[-12:] + ".txt"
            )
        ):
            raise ValueError("PHYSICAL_CANONICAL_BODY_IDENTITY_CONFLICT")

        body_path = _require_safe_recovery_journal_path_v1(
            body_path
        )

        body_bytes = body_path.read_bytes()
        body = body_bytes.decode("utf-8")

        if compute_canonical_content_hash_v1(body) != stored_hash:
            raise ValueError("PHYSICAL_CANONICAL_BODY_HASH_CONFLICT")

        if (
            len(body) != record.get("body_length")
            or len(body.split()) != record.get("body_word_count")
        ):
            raise ValueError("PHYSICAL_CANONICAL_BODY_LENGTH_CONFLICT")

        return record

    def verify_candidate_ownership(document_id):

        for owner_key, owner in sources.items():

            if not isinstance(owner, dict):
                raise ValueError("INVALID_CANONICAL_SOURCE_OWNER")

            if owner_key == key:
                continue

            if document_id in owner.get("document_ids", []):
                raise ValueError("CANONICAL_DOCUMENT_ALREADY_OWNED")

            for version in owner.get("versions", []):

                if document_id in version.get("document_ids", []):
                    raise ValueError("CANONICAL_DOCUMENT_ALREADY_OWNED")

    if resolved["disposition"] == "REGISTERED_VERSION_REUSED":

        verify_candidate_ownership(proposed_id)

        record = inspect_physical(proposed_id)

        if record is None:
            raise ValueError("REGISTERED_CANONICAL_RECORD_MISSING")

        if record["content_hash"] != content_hash:
            raise ValueError("REGISTERED_CANONICAL_HASH_CONFLICT")

        alternate_id = _stable_version_document_id_v1(
            **identity,
            content_hash=content_hash,
        )

        for candidate_id in {legacy_id, alternate_id} - {proposed_id}:

            alternate = inspect_physical(candidate_id)

            if (
                alternate is not None
                and alternate["content_hash"] == content_hash
            ):
                raise ValueError("AMBIGUOUS_PHYSICAL_CANONICAL_VERSION")

        return {
            **resolved,
            "content_ref": record["content_ref"],
            "body_ref": record["body_ref"],
            "physical_record": record,
            "physical_verified": True,
        }

    matches = []

    for document_id in dict.fromkeys(
        (legacy_id, proposed_id)
    ):

        record = inspect_physical(document_id)

        if record is None:
            continue

        if record["content_hash"] == content_hash:

            verify_candidate_ownership(document_id)
            matches.append(record)

        elif document_id == proposed_id:
            raise ValueError("PHYSICAL_VERSION_IDENTITY_CONFLICT")

    if len(matches) > 1:
        raise ValueError("AMBIGUOUS_PHYSICAL_CANONICAL_VERSION")

    if matches:

        record = matches[0]

        lifecycle._plan_source_version_registration_v1(
            registry=registry,
            source_type=source_type,
            source_id=source_record_id,
            document_ids=[record["document_id"]],
            content_hash=content_hash,
        )

        return {
            "document_id": record["document_id"],
            "content_hash": content_hash,
            "disposition": "PHYSICAL_VERSION_RECONCILIATION_REQUIRED",
            "content_ref": record["content_ref"],
            "body_ref": record["body_ref"],
            "physical_record": record,
            "physical_verified": True,
        }

    verify_candidate_ownership(proposed_id)

    lifecycle._plan_source_version_registration_v1(
        registry=registry,
        source_type=source_type,
        source_id=source_record_id,
        document_ids=[proposed_id],
        content_hash=content_hash,
    )

    return {
        **resolved,
        "content_ref": _stable_content_ref(
            workspace_id=workspace_id,
            document_id=proposed_id,
        ),
        "body_ref": None,
        "physical_record": None,
        "physical_verified": False,
    }


def prepare_version_aware_uucd_envelope_v1(
    envelope,
    *,
    project_root,
):
    """Prepare a version-aware envelope without writing storage.

    Caller must hold the applicable transaction lock through
    identity resolution, persistence and governance.

    Existing verified permanent records are returned separately
    for authorized reuse or reconciliation.
    """
    from copy import deepcopy

    validate_universal_handoff_envelope_v1(envelope)

    prepared = deepcopy(dict(envelope))
    record = prepared["uucd_record"]
    payload = prepared["body_payload"]

    workspace_id = record["workspace_id"]
    content_hash = record["content_hash"]

    resolved = resolve_physical_canonical_identity_v1(
        project_root=project_root,
        workspace_id=workspace_id,
        source_type=record["source_type"],
        source_record_id=record["source_id"],
        content_hash=content_hash,
    )

    document_id = resolved["document_id"]
    content_ref = resolved["content_ref"]
    body_ref = resolved["body_ref"]

    if body_ref is None:
        body_ref = _stable_body_ref(
            workspace_id=workspace_id,
            document_id=document_id,
            title=document_id,
        )

    record.update({
        "document_id": document_id,
        "content_ref": content_ref,
        "body_ref": body_ref,
    })

    payload.update({
        "document_id": document_id,
        "body_ref": body_ref,
    })

    record["handoff"].update({
        "content_ref": content_ref,
        "body_ref": body_ref,
    })

    binding_values = {
        field: record[field]
        for field in BINDING_FIELD_NAMES
    }

    prepared["binding"] = {
        **binding_values,
        "binding_hash": _binding_hash(binding_values),
        "binding_status": "BOUND_AND_VERIFIED",
    }

    validate_universal_handoff_envelope_v1(prepared)

    if compute_canonical_content_hash_v1(
        payload["content_body"]
    ) != content_hash:
        raise ValueError("VERSION_ENVELOPE_CONTENT_HASH_CONFLICT")

    return {
        "envelope": prepared,
        "identity_resolution": resolved,
        "existing_persisted_record": resolved["physical_record"],
        "physical_verified": resolved["physical_verified"],
        "persistence_required": (
            resolved["physical_record"] is None
        ),
    }

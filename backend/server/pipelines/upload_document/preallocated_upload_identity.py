from __future__ import annotations

import re
from dataclasses import dataclass


class PreallocatedUploadIdentityError(ValueError):
    """The reserved upload identity is invalid or inconsistent."""


@dataclass(frozen=True)
class PreallocatedUploadIdentity:
    document_id: str
    stored_name: str


def validate_preallocated_upload_identity(
    *,
    document_id: str,
    stored_name: str,
    safe_filename: str,
) -> PreallocatedUploadIdentity:
    """
    Validate a transaction's immutable reserved source identity.

    The filename must already have passed the canonical upload
    filename sanitizer.

    This function performs no filesystem or registry mutation.
    """

    if (
        not isinstance(document_id, str)
        or re.fullmatch(r"[0-9a-f]{32}", document_id) is None
    ):
        raise PreallocatedUploadIdentityError(
            "Invalid reserved document ID."
        )

    if (
        not isinstance(safe_filename, str)
        or not safe_filename
        or safe_filename in {".", ".."}
        or len(safe_filename) > 180
        or any(
            character in safe_filename
            for character in ("/", chr(92), ":", "\\x00")
        )
        or any(ord(character) < 32 for character in safe_filename)
    ):
        raise PreallocatedUploadIdentityError(
            "Invalid canonical upload filename."
        )

    expected = document_id + "__" + safe_filename

    if not isinstance(stored_name, str) or stored_name != expected:
        raise PreallocatedUploadIdentityError(
            "Reserved stored filename does not match document identity."
        )

    return PreallocatedUploadIdentity(
        document_id=document_id,
        stored_name=stored_name,
    )

"""Internal fail-closed Website Knowledge acquisition boundary.

The authorization callbacks MUST originate from trusted server-side
identity/workspace/domain services. Never accept them from request
payloads or untrusted callers.

This module does not establish customer identity by itself and
does not activate a public acquisition route.
"""

from backend.server.pipelines.connect_domain.website_knowledge_pipeline.bounded_acquisition_retry import (
    fetch_knowledge_html_with_bounded_retry,
)

from backend.server.stores.raw_html_transaction_guard import (
    _validate_workspace,
)
from backend.server.pipelines.connect_domain.website_knowledge_pipeline.knowledge_acquisition_merge_preview import (
    preview_knowledge_acquisition_merge,
)


def preview_authorized_knowledge_acquisition(
    inventory,
    existing_store,
    *,
    workspace_id,
    expected_domain,
    fetch_html,
    authorize_workspace=None,
    authorize_domain=None,
):
    """Require both trusted decisions before any acquisition callback."""

    _validate_workspace(workspace_id)

    if (
        not isinstance(expected_domain, str)
        or not expected_domain
        or expected_domain != expected_domain.strip()
        or expected_domain != expected_domain.lower()
    ):
        raise ValueError("Canonical expected_domain required")

    if not callable(authorize_workspace):
        raise PermissionError(
            "Trusted workspace authorization is required"
        )

    if not callable(authorize_domain):
        raise PermissionError(
            "Trusted connected-domain authorization is required"
        )

    # Only the boolean singleton True grants access.
    # Exceptions deliberately propagate and fail closed.
    if authorize_workspace(workspace_id) is not True:
        raise PermissionError("Workspace acquisition denied")

    if authorize_domain(
        workspace_id, expected_domain
    ) is not True:
        raise PermissionError("Connected-domain acquisition denied")

    # Preview performs its existing inventory, workspace,
    # store, URL, secure-fetch and merge validations.
    return preview_knowledge_acquisition_merge(
        inventory,
        existing_store,
        workspace_id=workspace_id,
        expected_domain=expected_domain,
        fetch_html=lambda url, domain: fetch_knowledge_html_with_bounded_retry(
            url,
            domain,
            fetch_html=fetch_html,
        ),
    )

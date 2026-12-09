"""F20.4 ? Read-only canonical workspace ownership boundary."""

from pathlib import Path

from backend.server.pipelines.connect_domain.workspace_identity_allocator import (
    WorkspaceIdentityConflict,
    _canonical_domain,
    _records,
    select_workspace_id,
)
from backend.server.pipelines.connect_domain.workspace_identity_lock import (
    workspace_identity_lock,
)


def require_workspace_identity_owner(
    workspace_id: str,
    domain: str,
    data_root: Path,
) -> str:
    root = Path(data_root)

    try:
        canonical = _canonical_domain(domain)
    except Exception as exc:
        raise WorkspaceIdentityConflict(
            "Invalid workspace ownership domain"
        ) from exc

    if not isinstance(workspace_id, str) or not workspace_id:
        raise WorkspaceIdentityConflict(
            "Missing workspace identity"
        )

    with workspace_identity_lock(root):
        selected = select_workspace_id(canonical, root)

        if selected != workspace_id:
            raise WorkspaceIdentityConflict(
                "Workspace ID/domain ownership mismatch"
            )

        if not any(
            ws == workspace_id and owner == canonical
            for ws, owner in _records(root)
        ):
            raise WorkspaceIdentityConflict(
                "Workspace has no established ownership record"
            )

    return canonical


def require_tenant_workspace_identity_owner_v1(
    *,
    tenant_id: str,
    workspace_id: str,
    domain: str,
    data_root: Path,
    require_profile: bool = True,
) -> dict:
    """Verify persisted tenant workspace identity without mutation.

    The tenant must originate from the authenticated
    LinkCraftor principal and authorization boundary.

    This function verifies persisted ownership consistency.
    It does not authenticate customers, grant permissions,
    or independently authorize a customer request.
    """

    import json

    from pathlib import Path

    from backend.server.pipelines.connect_domain.workspace_identity_allocator import (
        build_tenant_workspace_identity_v1,
        _canonical_domain,
        WorkspaceIdentityConflict,
    )

    from backend.server.pipelines.connect_domain.workspace_identity_lock import (
        workspace_identity_lock,
    )

    if type(require_profile) is not bool:

        raise WorkspaceIdentityConflict(
            "Invalid workspace profile requirement"
        )

    canonical = _canonical_domain(domain)

    expected_workspace_id = (
        build_tenant_workspace_identity_v1(
            tenant_id=tenant_id,
            domain=canonical,
        )
    )

    if workspace_id != expected_workspace_id:

        raise WorkspaceIdentityConflict(
            "Tenant workspace identity mismatch"
        )

    root = Path(data_root).resolve()

    workspace_root = root / "workspaces"

    if (
        not root.is_dir()
        or not workspace_root.is_dir()
        or workspace_root.is_symlink()
        or workspace_root.resolve().parent != root
    ):

        raise WorkspaceIdentityConflict(
            "Workspace ownership repository unavailable"
        )

    directory = workspace_root / workspace_id

    claim_path = (
        directory / "workspace_identity_claim.json"
    )

    profile_path = (
        directory / "workspace_profile.json"
    )

    def read_document(path):

        if (
            not path.is_file()
            or path.is_symlink()
            or path.resolve().parent
                != directory.resolve()
        ):

            raise WorkspaceIdentityConflict(
                "Required workspace ownership evidence unavailable"
            )

        try:

            document = json.loads(
                path.read_text(encoding="utf-8-sig")
            )

        except (OSError, ValueError) as exc:

            raise WorkspaceIdentityConflict(
                "Invalid workspace ownership evidence"
            ) from exc

        if not isinstance(document, dict):

            raise WorkspaceIdentityConflict(
                "Workspace ownership document must be a mapping"
            )

        return document

    def verify_owner(document):

        if (
            document.get("workspace_id") != workspace_id
            or document.get("tenant_id") != tenant_id
            or document.get("domain") != canonical
            or document.get("ownership_scope") != "tenant"
        ):

            raise WorkspaceIdentityConflict(
                "Persisted workspace ownership mismatch"
            )

    with workspace_identity_lock(root):

        if (
            not directory.is_dir()
            or directory.is_symlink()
            or directory.resolve().parent
                != workspace_root.resolve()
        ):

            raise WorkspaceIdentityConflict(
                "Tenant workspace directory unavailable"
            )

        claim = read_document(claim_path)

        verify_owner(claim)

        if (
            claim.get("schema_version")
                != "workspace_identity_claim_v1"
            or claim.get("identity_version")
                != "tenant_workspace_identity_v1"
        ):

            raise WorkspaceIdentityConflict(
                "Unsupported tenant workspace identity claim"
            )

        profile_verified = False

        if profile_path.exists() or profile_path.is_symlink():

            profile = read_document(profile_path)

            verify_owner(profile)

            if profile.get("workspace_mode") not in (
                "domain",
                "connect_domain",
            ):

                raise WorkspaceIdentityConflict(
                    "Invalid tenant domain workspace mode"
                )

            profile_verified = True

        elif require_profile:

            raise WorkspaceIdentityConflict(
                "Tenant workspace profile is not established"
            )

        return {
            "ok": True,
            "tenant_id": tenant_id,
            "workspace_id": workspace_id,
            "domain": canonical,
            "ownership_scope": "tenant",
            "ownership_claim_verified": True,
            "workspace_profile_verified":
                profile_verified,
            "authentication_verified": False,
            "customer_access_authorized": False,
            "execution_authorized": False,
        }


def reserve_authorized_domain_workspace_v1(
    *,
    request_context,
    domain: str,
    data_root: Path,
    authenticate_request,
    authorize_connection,
    expected_workspace_id: str | None = None,
) -> dict:
    """Internal integration interface for trusted customer authorities.

    Authentication and authorization providers MUST be supplied
    by trusted application composition, never by customer input.

    This interface does not implement token verification,
    independently authenticate a principal, issue execution grants,
    or authorize runtime execution.

    Until trusted production providers are connected and certified,
    this interface must not be exposed as a public route.
    """

    from collections.abc import Mapping

    from backend.server.pipelines.connect_domain.workspace_identity_allocator import (
        build_tenant_workspace_identity_v1,
        _canonical_domain,
    )

    from backend.server.pipelines.connect_domain.workspace_identity_reservation import (
        reserve_tenant_workspace_identity_v1,
    )

    if not callable(authenticate_request):
        raise PermissionError(
            "CUSTOMER_AUTHENTICATION_AUTHORITY_UNAVAILABLE"
        )

    if not callable(authorize_connection):
        raise PermissionError(
            "CUSTOMER_AUTHORIZATION_AUTHORITY_UNAVAILABLE"
        )

    if request_context is None:
        raise PermissionError(
            "CUSTOMER_REQUEST_CONTEXT_REQUIRED"
        )

    principal = authenticate_request(
        request_context=request_context,
    )

    if (
        not isinstance(principal, Mapping)
        or principal.get("authenticated") is not True
        or principal.get("active") is not True
    ):
        raise PermissionError(
            "CUSTOMER_AUTHENTICATION_DENIED"
        )

    principal_id = principal.get("principal_id")
    tenant_id = principal.get("tenant_id")

    for value in (principal_id, tenant_id):
        if (
            not isinstance(value, str)
            or not value
            or value != value.strip()
            or len(value) > 512
            or any(
                ord(character) < 32
                or ord(character) == 127
                for character in value
            )
        ):
            raise PermissionError(
                "CUSTOMER_CANONICAL_IDENTITY_INVALID"
            )

    canonical = _canonical_domain(domain)

    workspace_id = build_tenant_workspace_identity_v1(
        tenant_id=tenant_id,
        domain=canonical,
    )

    if (
        expected_workspace_id is not None
        and expected_workspace_id != workspace_id
    ):
        raise PermissionError(
            "CUSTOMER_WORKSPACE_SUBSTITUTION_DENIED"
        )

    decision = authorize_connection(
        principal_id=principal_id,
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        domain=canonical,
        action="connect_domain",
    )

    if not isinstance(decision, Mapping):
        raise PermissionError(
            "CUSTOMER_CONNECTION_DECISION_UNAVAILABLE"
        )

    if (
        decision.get("allowed") is not True
        or decision.get("principal_id") != principal_id
        or decision.get("tenant_id") != tenant_id
        or decision.get("workspace_id") != workspace_id
        or decision.get("domain") != canonical
        or decision.get("action") != "connect_domain"
    ):
        raise PermissionError(
            "CUSTOMER_CONNECTION_AUTHORIZATION_DENIED"
        )

    decision_id = decision.get("decision_id")

    if (
        not isinstance(decision_id, str)
        or not decision_id
        or decision_id != decision_id.strip()
    ):
        raise PermissionError(
            "CUSTOMER_AUTHORIZATION_DECISION_ID_REQUIRED"
        )

    reserved = reserve_tenant_workspace_identity_v1(
        tenant_id=tenant_id,
        domain=canonical,
        data_root=data_root,
        expected_workspace_id=workspace_id,
    )

    if reserved != workspace_id:
        raise RuntimeError(
            "AUTHORIZED_WORKSPACE_RESERVATION_MISMATCH"
        )

    ownership = require_tenant_workspace_identity_owner_v1(
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        domain=canonical,
        data_root=data_root,
        require_profile=False,
    )

    if (
        ownership.get("ownership_claim_verified") is not True
        or ownership.get("workspace_id") != workspace_id
        or ownership.get("tenant_id") != tenant_id
        or ownership.get("domain") != canonical
    ):
        raise PermissionError(
            "AUTHORIZED_WORKSPACE_OWNERSHIP_MISMATCH"
        )

    return {
        "ok": True,
        "principal_id": principal_id,
        "tenant_id": tenant_id,
        "workspace_id": workspace_id,
        "domain": canonical,
        "authorization_decision_id": decision_id,
        "authentication_provider_accepted": True,
        "connection_permission_accepted": True,
        "ownership_claim_verified": True,
        "workspace_profile_verified":
            ownership["workspace_profile_verified"],
        "production_authorization_certified": False,
        "execution_authorized": False,
        "runtime_submitted": False,
        "processing_started": False,
    }

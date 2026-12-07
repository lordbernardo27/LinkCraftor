from __future__ import annotations

from fastapi import Request, HTTPException

from typing import Any, Dict

from fastapi import APIRouter
from pydantic import BaseModel

from backend.server.pipelines.connect_domain.coordinator import (
    run_connect_domain,
)


router = APIRouter(
    prefix="/api/site/workspace",
    tags=["site-workspace"],
)


class ConnectDomainRequest(BaseModel):
    workspace_id: str | None = None
    workspace_name: str | None = None
    workspace_mode: str = "domain"
    domain: str | None = None
    site_url: str | None = None
    url: str | None = None


@router.post("/connect_domain")
def connect_domain(
    payload: ConnectDomainRequest,
    request: Request,
) -> Dict[str, Any]:
    """Submit one Connected Domain workflow through the canonical runtime."""
    # F11: Reject invalid requests before runtime activation.
    from backend.server.pipelines.connect_domain.coordinator import (
        ConnectedDomainPipelineCoordinatorError,
        coordinate_connect_domain_pipeline,
    )

    if payload.workspace_mode != "domain":
        raise HTTPException(
            status_code=400,
            detail="Connect Domain requires workspace_mode='domain'.",
        )

    try:
        coordinate_connect_domain_pipeline(
            workspace_id=payload.workspace_id,
            workspace_name=payload.workspace_name,
            domain=payload.domain,
            site_url=payload.site_url,
            url=payload.url,
        )
    except ConnectedDomainPipelineCoordinatorError as exc:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid Connect Domain request. "
                "Check the domain, workspace ID, and website URL."
            ),
        ) from exc

    # A3.2_9_7_14_12_LOCAL_EXISTING_WORKSPACE_REOPEN
    # Temporary development-only path. Not customer authorization.
    # Must remain disabled outside local development.
    import os
    import json
    from pathlib import Path

    if (
        os.environ.get("LC_DEV_EXISTING_WORKSPACE_REOPEN") == "1"
        and request.client is not None
        and request.client.host in ("127.0.0.1", "::1")
    ):
        from backend.server.pipelines.connect_domain.workspace_identity_allocator import (
            select_workspace_id,
            WorkspaceIdentityConflict,
            _canonical_domain,
        )

        root = Path("backend/server/data").resolve()

        try:
            canonical_domain = _canonical_domain(payload.domain)
            selected_id = select_workspace_id(canonical_domain, root)
        except (WorkspaceIdentityConflict, ValueError, TypeError):
            selected_id = None

        if selected_id:
            profile_path = (
                root / "workspaces" / selected_id /
                "workspace_profile.json"
            )
            live_path = (
                root / "live_domains" /
                f"live_domain_{selected_id}.json"
            )

            if profile_path.is_file() and live_path.is_file():
                try:
                    profile = json.loads(
                        profile_path.read_text(encoding="utf-8-sig")
                    )
                    live = json.loads(
                        live_path.read_text(encoding="utf-8-sig")
                    )
                except (OSError, ValueError, UnicodeError):
                    profile = None
                    live = None

                if (
                    isinstance(profile, dict)
                    and isinstance(live, dict)
                    and profile.get("workspace_id") == selected_id
                    and live.get("workspace_id") == selected_id
                    and profile.get("domain") == canonical_domain
                    and live.get("domain") == canonical_domain
                    and profile.get("workspace_mode") in (
                        "domain", "connect_domain"
                    )
                    and (
                        payload.workspace_id is None
                        or payload.workspace_id == selected_id
                    )
                ):
                    return {
                        "ok": True,
                        "workspace_id": selected_id,
                        "domain": canonical_domain,
                        "workspace_name": profile.get("workspace_name"),
                        "connection_status": profile.get(
                            "connection_status", "pending"
                        ),
                        "existing_workspace": True,
                        "reopened": True,
                        "runtime_submission": None,
                    }

    runtime_gateway = getattr(
        request.app.state,
        "runtime_coordination_gateway",
        None,
    )
    if runtime_gateway is None:
        raise HTTPException(
            status_code=503,
            detail="Runtime Coordination Gateway is unavailable.",
        )
    from backend.server.pipelines.connect_domain.activation import (
        activate_connected_domain_pipeline,
        ConnectedDomainActivationConflictError,
    )
    try:
        return activate_connected_domain_pipeline(
            runtime_gateway=runtime_gateway,
            workspace_id=payload.workspace_id,
            workspace_name=payload.workspace_name,
            domain=payload.domain,
            site_url=payload.site_url,
            url=payload.url,
        )

    except ConnectedDomainActivationConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail=(
                "Workspace identity conflict. "
                "Verify the existing workspace before retrying."
            ),
        ) from exc
    except Exception as exc:
        # The submission or persistence state may be uncertain.
        # Never automatically retry or claim no work occurred.
        raise HTTPException(
            status_code=500,
            detail=(
                "Could not complete or confirm the workspace "
                "connection. Verify workspace status before retrying."
            ),
        ) from exc


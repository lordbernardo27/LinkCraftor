"""Read-only connection status HTTP adapter. Not mounted by default.

Composition must supply a trusted, request-aware workspace access authority.
This module neither authenticates customers nor grants workspace access.
"""
import re
from pathlib import Path
from collections.abc import Mapping
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from backend.server.pipelines.connect_domain.connection_status_reader_v1 import (
    read_connection_status_v1,
)


def build_connection_status_router_v1(*, authorize_workspace, data_root, repository, jobs_reader):
    """Build an explicitly authorized router; caller owns production composition.

    authorize_workspace(request, workspace_id) is a synchronous, server-owned
    access check and must return the literal boolean True to permit this read.
    It must authenticate the request and authorize that exact workspace.
    A workspace ID, cookie presence, loopback address or browser flag alone
    is not authorization. No implicit authority or local-development bypass.
    """
    if not callable(authorize_workspace):
        raise TypeError('A trusted workspace access authority is required')
    if not callable(getattr(repository, 'load_workflow_record', None)) or not callable(jobs_reader):
        raise TypeError('Canonical status dependencies are required')
    root = Path(data_root).resolve()
    router = APIRouter(prefix='/api/workspace')

    def reply(status_code, content):
        return JSONResponse(status_code=status_code, content=content,
                            headers={'Cache-Control': 'no-store'})

    @router.get('/connection-status')
    def get_connection_status(request: Request, workspace_id: str = ''):
        if len(request.query_params.getlist('workspace_id')) != 1 or not re.fullmatch(r'ws_[a-z0-9_]+', workspace_id):
            return reply(400, {'ok': False, 'detail': 'Invalid workspace identity'})
        try:
            allowed = authorize_workspace(request, workspace_id)
        except Exception:
            return reply(503, {'ok': False, 'detail': 'Status access verification unavailable'})
        if allowed is not True:
            return reply(403, {'ok': False, 'detail': 'Workspace access denied'})
        try:
            result = read_connection_status_v1(workspace_id=workspace_id, data_root=root,
                                               repository=repository, jobs_reader=jobs_reader)
            # Never disclose internal reasons, paths, jobs or workflow identifiers.
            # Phase 7 must establish actual output readiness before Connected is exposed.
            if (not isinstance(result, Mapping) or result.get('workspace_id') != workspace_id
                    or result.get('connection_status') not in ('processing', 'pending', 'failed', 'disconnected')):
                raise ValueError('Unverified status projection')
            return reply(200, {'ok': True, 'workspace_id': workspace_id,
                               'connection_status': result['connection_status']})
        except Exception:
            return reply(503, {'ok': False, 'detail': 'Connection status unavailable'})

    return router

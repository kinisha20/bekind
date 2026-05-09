"""M9 Audit Log & Compliance Reporting — FastAPI route handlers."""
from __future__ import annotations

import datetime
import uuid

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User, UserRole
from app.db.session import get_session_factory
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m9_audit_log import service as svc

router = APIRouter(prefix="/admin/audit", tags=["audit", "compliance"])


def _get_db():
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


def _require_admin(actor: User) -> None:
    if actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(
            status_code=403,
            error=ApiError(code="forbidden", message="super_admin only"),
        )


# ── emit (internal helper also callable from other modules) ───────────────────

@router.post("/emit", status_code=201)
def emit_event(
    action: str = Query(...),
    resource_id: str | None = Query(None),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    """Emit an audit event manually (admin only, mostly for testing)."""
    _require_admin(actor)
    entry = svc.emit(db, action=action, actor_id=actor.id, resource_id=resource_id)
    return JSONResponse(success_resp(data=entry), status_code=201)


# ── query ─────────────────────────────────────────────────────────────────────

@router.get("/events")
def list_events(
    action: str | None = Query(None),
    actor_id: uuid.UUID | None = Query(None),
    since: datetime.datetime | None = Query(None),
    until: datetime.datetime | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    _require_admin(actor)
    result = svc.query(
        db,
        action=action,
        actor_id=actor_id,
        since=since,
        until=until,
        limit=limit,
        offset=offset,
    )
    return JSONResponse(success_resp(data=result))


# ── compliance summary ────────────────────────────────────────────────────────

@router.get("/summary")
def audit_summary(
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    _require_admin(actor)
    return JSONResponse(success_resp(data=svc.summary(db)))


# ── purge ─────────────────────────────────────────────────────────────────────

@router.delete("/purge")
def purge_old_events(
    days: int = Query(365, ge=30, le=3650),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    _require_admin(actor)
    result = svc.purge_old(db, days=days)
    return JSONResponse(success_resp(data=result))

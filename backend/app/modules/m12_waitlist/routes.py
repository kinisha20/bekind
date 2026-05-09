"""M12 Waitlist & Queue Management — FastAPI route handlers."""
from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User, UserRole
from app.db.session import get_session_factory
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m12_waitlist import service as svc

router = APIRouter(prefix="/waitlist", tags=["waitlist", "queue"])

def _get_db():
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()

def _require_admin(actor: User) -> None:
    if actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(status_code=403, error=ApiError(code="forbidden", message="super_admin only"))

@router.post("/join", status_code=201)
def join_waitlist(slot_id: uuid.UUID = Query(...), notes: str | None = Query(None), actor: User = Depends(get_current_user), db=Depends(_get_db)) -> JSONResponse:
    return JSONResponse(success_resp(data=svc.join_waitlist(db, user_id=actor.id, slot_id=slot_id, notes=notes)), status_code=201)

@router.delete("/leave/{entry_id}")
def leave_waitlist(entry_id: uuid.UUID, actor: User = Depends(get_current_user), db=Depends(_get_db)) -> JSONResponse:
    return JSONResponse(success_resp(data=svc.leave_waitlist(db, user_id=actor.id, entry_id=entry_id)))

@router.get("/position")
def get_position(slot_id: uuid.UUID = Query(...), actor: User = Depends(get_current_user), db=Depends(_get_db)) -> JSONResponse:
    return JSONResponse(success_resp(data=svc.get_position(db, user_id=actor.id, slot_id=slot_id)))

@router.get("/slots/{slot_id}")
def list_waitlist(slot_id: uuid.UUID, actor: User = Depends(get_current_user), db=Depends(_get_db)) -> JSONResponse:
    _require_admin(actor)
    return JSONResponse(success_resp(data=svc.list_waitlist(db, slot_id=slot_id)))

@router.post("/slots/{slot_id}/promote")
def promote_next(slot_id: uuid.UUID, actor: User = Depends(get_current_user), db=Depends(_get_db)) -> JSONResponse:
    _require_admin(actor)
    return JSONResponse(success_resp(data=svc.promote_next(db, slot_id=slot_id)))

@router.post("/expire")
def expire_old(actor: User = Depends(get_current_user), db=Depends(_get_db)) -> JSONResponse:
    _require_admin(actor)
    return JSONResponse(success_resp(data=svc.expire_old(db)))

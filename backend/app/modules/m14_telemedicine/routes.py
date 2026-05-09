"""M14 Telemedicine & Virtual Consultations — FastAPI route handlers."""
from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User, UserRole
from app.db.session import get_session_factory
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m14_telemedicine import service as svc

router = APIRouter(prefix="/telemedicine", tags=["telemedicine"])

def _get_db():
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()

def _require_admin(actor: User):
    if actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(status_code=403, error=ApiError(code="forbidden", message="admin only"))

# ── session management ────────────────────────────────────────────────────────

@router.post("/sessions", status_code=201)
def create_session(
    booking_id: uuid.UUID = Query(...),
    doctor_id: uuid.UUID = Query(...),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.create_session(db, booking_id=booking_id, doctor_id=doctor_id, patient_id=actor.id)), status_code=201)

@router.get("/sessions/{session_id}")
def get_session(session_id: uuid.UUID, actor: User = Depends(get_current_user), db=Depends(_get_db)):
    return JSONResponse(success_resp(data=svc.get_session(db, session_id=session_id)))

@router.get("/sessions")
def list_sessions(
    role: str = Query("patient", pattern="^(patient|doctor)$"),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.list_sessions(db, user_id=actor.id, role=role)))

@router.post("/sessions/{session_id}/start")
def start_session(session_id: uuid.UUID, actor: User = Depends(get_current_user), db=Depends(_get_db)):
    return JSONResponse(success_resp(data=svc.start_session(db, session_id=session_id)))

@router.post("/sessions/{session_id}/end")
def end_session(
    session_id: uuid.UUID,
    notes: str | None = Query(None),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.end_session(db, session_id=session_id, notes=notes)))

@router.post("/sessions/{session_id}/cancel")
def cancel_session(session_id: uuid.UUID, actor: User = Depends(get_current_user), db=Depends(_get_db)):
    return JSONResponse(success_resp(data=svc.cancel_session(db, session_id=session_id)))

# ── messages ──────────────────────────────────────────────────────────────────

@router.post("/sessions/{session_id}/messages", status_code=201)
def send_message(
    session_id: uuid.UUID,
    content: str = Query(..., max_length=2000),
    msg_type: str = Query("text", pattern="^(text|file|prescription)$"),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.send_message(db, session_id=session_id, sender_id=actor.id, content=content, msg_type=msg_type)), status_code=201)

@router.get("/sessions/{session_id}/messages")
def get_messages(
    session_id: uuid.UUID,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.get_messages(db, session_id=session_id, limit=limit, offset=offset)))

"""
M14 Telemedicine & Virtual Consultations — service layer.

Features
--------
- create_session()   — provision a virtual room for a booking (idempotent)
- get_session()      — fetch session by id or booking_id
- start_session()    — mark session active, record started_at
- end_session()      — mark completed, compute duration
- cancel_session()   — cancel a scheduled session
- send_message()     — post a chat message to a session
- get_messages()     — paginated message history
- list_sessions()    — patient/doctor session history
"""
from __future__ import annotations

import datetime
import secrets
import uuid
from datetime import timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Booking, Doctor, VirtualSession, SessionMessage
from app.db.session import get_session_factory

BASE_JOIN_URL = "https://meet.bekind.health/room/"


def _now() -> datetime.datetime:
    return datetime.datetime.now(timezone.utc)


def _session_doc(s: VirtualSession) -> dict:
    return {
        "id":               str(s.id),
        "booking_id":       str(s.booking_id),
        "doctor_id":        str(s.doctor_id),
        "patient_id":       str(s.patient_id),
        "status":           s.status,
        "room_token":       s.room_token,
        "join_url":         s.join_url,
        "started_at":       s.started_at.isoformat() if s.started_at else None,
        "ended_at":         s.ended_at.isoformat() if s.ended_at else None,
        "duration_seconds": s.duration_seconds,
        "notes":            s.notes,
        "created_at":       s.created_at.isoformat() if s.created_at else None,
    }


def _msg_doc(m: SessionMessage) -> dict:
    return {
        "id":         str(m.id),
        "session_id": str(m.session_id),
        "sender_id":  str(m.sender_id),
        "content":    m.content,
        "msg_type":   m.msg_type,
        "created_at": m.created_at.isoformat() if m.created_at else None,
    }


def _get_session_obj(db: Session, session_id: uuid.UUID) -> VirtualSession:
    rows = db.execute(select(VirtualSession)).scalars().all()
    s = next((r for r in rows if r.id == session_id), None)
    if not s:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(code="session_not_found", message="Virtual session not found"))
    return s


# ── create ────────────────────────────────────────────────────────────────────

def create_session(db: Session, booking_id: uuid.UUID, doctor_id: uuid.UUID, patient_id: uuid.UUID) -> dict:
    # Idempotent: if session already exists for this booking, return it
    existing = db.execute(select(VirtualSession)).scalars().all()
    for s in existing:
        if s.booking_id == booking_id:
            return _session_doc(s)

    token = secrets.token_urlsafe(16)
    s = VirtualSession(
        id=uuid.uuid4(),
        booking_id=booking_id,
        doctor_id=doctor_id,
        patient_id=patient_id,
        status="scheduled",
        room_token=token,
        join_url=f"{BASE_JOIN_URL}{token}",
        duration_seconds=0,
        created_at=_now(),
        updated_at=_now(),
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return _session_doc(s)


# ── get ───────────────────────────────────────────────────────────────────────

def get_session(db: Session, session_id: uuid.UUID) -> dict:
    return _session_doc(_get_session_obj(db, session_id))


def get_session_by_booking(db: Session, booking_id: uuid.UUID) -> dict:
    rows = db.execute(select(VirtualSession)).scalars().all()
    s = next((r for r in rows if r.booking_id == booking_id), None)
    if not s:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(code="session_not_found", message="No session for this booking"))
    return _session_doc(s)


# ── lifecycle ─────────────────────────────────────────────────────────────────

def start_session(db: Session, session_id: uuid.UUID) -> dict:
    s = _get_session_obj(db, session_id)
    if s.status not in ("scheduled",):
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=409, error=ApiError(code="invalid_state", message=f"Cannot start a '{s.status}' session"))
    s.status = "active"
    s.started_at = _now()
    s.updated_at = _now()
    db.commit()
    return _session_doc(s)


def end_session(db: Session, session_id: uuid.UUID, notes: str | None = None) -> dict:
    s = _get_session_obj(db, session_id)
    if s.status != "active":
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=409, error=ApiError(code="invalid_state", message=f"Cannot end a '{s.status}' session"))
    now = _now()
    s.status = "completed"
    s.ended_at = now
    s.updated_at = now
    if s.started_at:
        s.duration_seconds = int((now - s.started_at).total_seconds())
    if notes:
        s.notes = notes
    db.commit()
    return _session_doc(s)


def cancel_session(db: Session, session_id: uuid.UUID) -> dict:
    s = _get_session_obj(db, session_id)
    if s.status in ("completed", "cancelled"):
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=409, error=ApiError(code="invalid_state", message=f"Session already '{s.status}'"))
    s.status = "cancelled"
    s.updated_at = _now()
    db.commit()
    return _session_doc(s)


# ── messages ──────────────────────────────────────────────────────────────────

def send_message(db: Session, session_id: uuid.UUID, sender_id: uuid.UUID,
                 content: str, msg_type: str = "text") -> dict:
    _get_session_obj(db, session_id)  # validates session exists
    msg = SessionMessage(
        id=uuid.uuid4(),
        session_id=session_id,
        sender_id=sender_id,
        content=content,
        msg_type=msg_type,
        created_at=_now(),
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return _msg_doc(msg)


def get_messages(db: Session, session_id: uuid.UUID, limit: int = 50, offset: int = 0) -> dict:
    _get_session_obj(db, session_id)
    all_msgs = db.execute(select(SessionMessage)).scalars().all()
    msgs = sorted([m for m in all_msgs if m.session_id == session_id],
                  key=lambda m: m.created_at or _now())
    return {
        "session_id": str(session_id),
        "total":      len(msgs),
        "messages":   [_msg_doc(m) for m in msgs[offset: offset + limit]],
    }


# ── list ──────────────────────────────────────────────────────────────────────

def list_sessions(db: Session, user_id: uuid.UUID, role: str = "patient") -> dict:
    all_s = db.execute(select(VirtualSession)).scalars().all()
    if role == "doctor":
        rows = [s for s in all_s if s.doctor_id == user_id]
    else:
        rows = [s for s in all_s if s.patient_id == user_id]
    rows.sort(key=lambda s: s.created_at or _now(), reverse=True)
    return {"total": len(rows), "sessions": [_session_doc(s) for s in rows]}

"""
M12 Waitlist & Queue Management — service layer.

Features
--------
- join_waitlist()      — add a user to a slot's queue (idempotent)
- leave_waitlist()     — cancel / remove from queue
- get_position()       — query own position + estimated wait
- list_waitlist()      — admin: view full queue for a slot
- promote_next()       — admin: move next user from waitlist to booking
- expire_old()         — background: mark stale entries as expired
"""
from __future__ import annotations

import datetime
import uuid
from datetime import timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import WaitlistEntry, Slot, Hospital
from app.db.session import get_session_factory


def _now() -> datetime.datetime:
    return datetime.datetime.now(timezone.utc)


def _entry_doc(e: WaitlistEntry) -> dict:
    return {
        "id":          str(e.id),
        "user_id":     str(e.user_id),
        "slot_id":     str(e.slot_id),
        "hospital_id": str(e.hospital_id),
        "position":    e.position,
        "status":      e.status,
        "notes":       e.notes,
        "expires_at":  e.expires_at.isoformat() if e.expires_at else None,
        "created_at":  e.created_at.isoformat() if e.created_at else None,
    }


# ── join ──────────────────────────────────────────────────────────────────────

def join_waitlist(db: Session, user_id: uuid.UUID, slot_id: uuid.UUID, notes: str | None = None) -> dict:
    # Validate slot exists
    slot = db.execute(select(Slot).where(Slot.id == slot_id)).scalars().first()
    if not slot:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(code="slot_not_found", message="Slot not found"))

    # Idempotency: already on list?
    existing = [e for e in db.execute(select(WaitlistEntry)).scalars().all()
                if e.user_id == user_id and e.slot_id == slot_id and e.status == "waiting"]
    if existing:
        return _entry_doc(existing[0])

    # Calculate position = current queue length + 1
    queue = [e for e in db.execute(select(WaitlistEntry)).scalars().all()
             if e.slot_id == slot_id and e.status == "waiting"]
    position = len(queue) + 1

    entry = WaitlistEntry(
        id=uuid.uuid4(),
        user_id=user_id,
        slot_id=slot_id,
        hospital_id=slot.hospital_id,
        position=position,
        status="waiting",
        notes=notes,
        expires_at=_now() + datetime.timedelta(hours=24),
        created_at=_now(),
        updated_at=_now(),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _entry_doc(entry)


# ── leave ─────────────────────────────────────────────────────────────────────

def leave_waitlist(db: Session, user_id: uuid.UUID, entry_id: uuid.UUID) -> dict:
    entry = db.execute(select(WaitlistEntry).where(WaitlistEntry.id == entry_id)).scalars().first()
    if not entry:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(code="entry_not_found", message="Waitlist entry not found"))
    if entry.user_id != user_id:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=403, error=ApiError(code="forbidden", message="Not your waitlist entry"))
    entry.status = "cancelled"
    entry.updated_at = _now()
    db.commit()
    return _entry_doc(entry)


# ── position ──────────────────────────────────────────────────────────────────

def get_position(db: Session, user_id: uuid.UUID, slot_id: uuid.UUID) -> dict:
    all_entries = db.execute(select(WaitlistEntry)).scalars().all()
    entry = next((e for e in all_entries if e.user_id == user_id and e.slot_id == slot_id and e.status == "waiting"), None)
    if not entry:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(code="not_on_waitlist", message="User is not on this waitlist"))
    queue_len = sum(1 for e in all_entries if e.slot_id == slot_id and e.status == "waiting")
    return {
        "entry_id":        str(entry.id),
        "position":        entry.position,
        "queue_length":    queue_len,
        "estimated_wait_mins": entry.position * 15,  # naive: 15 min per person
        "status":          entry.status,
        "expires_at":      entry.expires_at.isoformat() if entry.expires_at else None,
    }


# ── list (admin) ──────────────────────────────────────────────────────────────

def list_waitlist(db: Session, slot_id: uuid.UUID) -> dict:
    queue = db.execute(select(WaitlistEntry)).scalars().all()
    slot_q = [e for e in queue if e.slot_id == slot_id]
    slot_q.sort(key=lambda e: e.position)
    return {
        "slot_id":      str(slot_id),
        "total":        len(slot_q),
        "entries":      [_entry_doc(e) for e in slot_q],
    }


# ── promote (admin) ───────────────────────────────────────────────────────────

def promote_next(db: Session, slot_id: uuid.UUID) -> dict:
    all_entries = db.execute(select(WaitlistEntry)).scalars().all()
    waiting = sorted(
        [e for e in all_entries if e.slot_id == slot_id and e.status == "waiting"],
        key=lambda e: e.position,
    )
    if not waiting:
        return {"promoted": False, "message": "Queue is empty"}
    next_entry = waiting[0]
    next_entry.status = "promoted"
    next_entry.updated_at = _now()
    # Compact positions of remaining entries
    for i, e in enumerate(waiting[1:], start=1):
        e.position = i
    db.commit()
    return {"promoted": True, "entry": _entry_doc(next_entry)}


# ── expire stale entries ──────────────────────────────────────────────────────

def expire_old(db: Session) -> dict:
    now = _now()
    all_entries = db.execute(select(WaitlistEntry)).scalars().all()
    expired = [e for e in all_entries if e.status == "waiting" and e.expires_at and e.expires_at < now]
    for e in expired:
        e.status = "expired"
        e.updated_at = now
    db.commit()
    return {"expired": len(expired)}

"""
M15 Prescription & Clinical Notes — service layer.

Features
--------
- create_prescription()    — doctor creates a prescription for a booking
- update_prescription()    — edit before finalizing
- finalize_prescription()  — lock; no further edits
- get_prescription()       — fetch by id (patient sees own, doctor sees own)
- list_prescriptions()     — list for a patient/doctor
- create_note()            — doctor writes private clinical note
- update_note()            — update note content
- get_notes()              — doctor-only: fetch notes for a booking
"""
from __future__ import annotations

import datetime
import uuid
from datetime import timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ClinicalNote, Prescription
from app.db.session import get_session_factory


def _now() -> datetime.datetime:
    return datetime.datetime.now(timezone.utc)


def _rx_doc(p: Prescription) -> dict:
    return {
        "id":             str(p.id),
        "booking_id":     str(p.booking_id),
        "doctor_id":      str(p.doctor_id),
        "patient_id":     str(p.patient_id),
        "diagnosis":      p.diagnosis,
        "medications":    p.medications,
        "instructions":   p.instructions,
        "follow_up_date": p.follow_up_date.isoformat() if p.follow_up_date else None,
        "is_finalized":   p.is_finalized,
        "created_at":     p.created_at.isoformat() if p.created_at else None,
        "updated_at":     p.updated_at.isoformat() if p.updated_at else None,
    }


def _note_doc(n: ClinicalNote) -> dict:
    return {
        "id":         str(n.id),
        "booking_id": str(n.booking_id),
        "doctor_id":  str(n.doctor_id),
        "content":    n.content,
        "is_private": n.is_private,
        "created_at": n.created_at.isoformat() if n.created_at else None,
    }


def _get_rx(db: Session, prescription_id: uuid.UUID) -> Prescription:
    rows = db.execute(select(Prescription)).scalars().all()
    p = next((r for r in rows if r.id == prescription_id), None)
    if not p:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(code="not_found", message="Prescription not found"))
    return p


# ── Prescriptions ─────────────────────────────────────────────────────────────

def create_prescription(
    db: Session,
    booking_id: uuid.UUID,
    doctor_id: uuid.UUID,
    patient_id: uuid.UUID,
    diagnosis: str | None = None,
    medications: str | None = None,
    instructions: str | None = None,
    follow_up_date: datetime.datetime | None = None,
) -> dict:
    now = _now()
    p = Prescription(
        id=uuid.uuid4(),
        booking_id=booking_id,
        doctor_id=doctor_id,
        patient_id=patient_id,
        diagnosis=diagnosis,
        medications=medications,
        instructions=instructions,
        follow_up_date=follow_up_date,
        is_finalized=False,
        created_at=now,
        updated_at=now,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return _rx_doc(p)


def update_prescription(
    db: Session,
    prescription_id: uuid.UUID,
    actor_id: uuid.UUID,
    **fields,
) -> dict:
    p = _get_rx(db, prescription_id)
    if p.doctor_id != actor_id:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=403, error=ApiError(code="forbidden", message="Only the issuing doctor may edit"))
    if p.is_finalized:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=409, error=ApiError(code="finalized", message="Cannot edit a finalized prescription"))
    for k, v in fields.items():
        if v is not None:
            setattr(p, k, v)
    p.updated_at = _now()
    db.commit()
    return _rx_doc(p)


def finalize_prescription(db: Session, prescription_id: uuid.UUID, actor_id: uuid.UUID) -> dict:
    p = _get_rx(db, prescription_id)
    if p.doctor_id != actor_id:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=403, error=ApiError(code="forbidden", message="Only the issuing doctor may finalize"))
    if p.is_finalized:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=409, error=ApiError(code="already_finalized", message="Already finalized"))
    p.is_finalized = True
    p.updated_at = _now()
    db.commit()
    return _rx_doc(p)


def get_prescription(db: Session, prescription_id: uuid.UUID, actor_id: uuid.UUID) -> dict:
    p = _get_rx(db, prescription_id)
    if p.patient_id != actor_id and p.doctor_id != actor_id:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=403, error=ApiError(code="forbidden", message="Access denied"))
    return _rx_doc(p)


def list_prescriptions(db: Session, actor_id: uuid.UUID, role: str = "patient") -> dict:
    rows = db.execute(select(Prescription)).scalars().all()
    if role == "doctor":
        items = [r for r in rows if r.doctor_id == actor_id]
    else:
        items = [r for r in rows if r.patient_id == actor_id]
    items.sort(key=lambda r: r.created_at or _now(), reverse=True)
    return {"total": len(items), "prescriptions": [_rx_doc(r) for r in items]}


# ── Clinical Notes ────────────────────────────────────────────────────────────

def create_note(
    db: Session,
    booking_id: uuid.UUID,
    doctor_id: uuid.UUID,
    content: str,
    is_private: bool = True,
) -> dict:
    now = _now()
    n = ClinicalNote(
        id=uuid.uuid4(),
        booking_id=booking_id,
        doctor_id=doctor_id,
        content=content,
        is_private=is_private,
        created_at=now,
        updated_at=now,
    )
    db.add(n)
    db.commit()
    db.refresh(n)
    return _note_doc(n)


def update_note(db: Session, note_id: uuid.UUID, actor_id: uuid.UUID, content: str) -> dict:
    rows = db.execute(select(ClinicalNote)).scalars().all()
    n = next((r for r in rows if r.id == note_id), None)
    if not n:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(code="not_found", message="Note not found"))
    if n.doctor_id != actor_id:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=403, error=ApiError(code="forbidden", message="Only issuing doctor may edit"))
    n.content = content
    n.updated_at = _now()
    db.commit()
    return _note_doc(n)


def get_notes(db: Session, booking_id: uuid.UUID, actor_id: uuid.UUID) -> dict:
    rows = db.execute(select(ClinicalNote)).scalars().all()
    notes = [r for r in rows if r.booking_id == booking_id and r.doctor_id == actor_id]
    notes.sort(key=lambda r: r.created_at or _now(), reverse=True)
    return {"booking_id": str(booking_id), "total": len(notes), "notes": [_note_doc(n) for n in notes]}

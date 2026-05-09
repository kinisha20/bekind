"""
M11 Doctor Profiles & Availability — service layer.

Features
--------
- Create / update / delete doctor profiles (admin only)
- List doctors for a hospital
- Get doctor by ID
- Get doctor availability (upcoming slots for a doctor)
- Filter doctors by specialization
"""
from __future__ import annotations

import uuid
import datetime
from datetime import timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Doctor, Slot, Hospital
from app.db.session import get_session_factory


def _now() -> datetime.datetime:
    return datetime.datetime.now(timezone.utc)


def _doctor_doc(d: Doctor) -> dict:
    return {
        "id":                str(d.id),
        "hospital_id":       str(d.hospital_id),
        "name":              d.name,
        "specialization":    d.specialization,
        "qualification":     getattr(d, "qualification", None),
        "experience_years":  d.experience_years,
        "consultation_fee":  d.consultation_fee,
        "rating":            d.rating,
        "available_today":   d.available_today,
        "created_at":        d.created_at.isoformat() if d.created_at else None,
    }


# ── CRUD ──────────────────────────────────────────────────────────────────────

def create_doctor(db: Session, hospital_id: uuid.UUID, data: dict) -> dict:
    hospital = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalars().first()
    if not hospital:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(
            code="hospital_not_found", message="Hospital not found",
        ))
    doc = Doctor(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        name=data["name"],
        specialization=data["specialization"],
        qualification=data.get("qualification"),
        experience_years=data.get("experience_years", 0),
        consultation_fee=data.get("consultation_fee", 0.0),
        rating=data.get("rating", 0.0),
        available_today=data.get("available_today", False),
        created_at=_now(),
        updated_at=_now(),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return _doctor_doc(doc)


def get_doctor(db: Session, doctor_id: uuid.UUID) -> dict:
    doc = db.execute(select(Doctor).where(Doctor.id == doctor_id)).scalars().first()
    if not doc:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(
            code="doctor_not_found", message="Doctor not found",
        ))
    return _doctor_doc(doc)


def list_doctors(
    db: Session,
    hospital_id: uuid.UUID | None = None,
    specialization: str | None = None,
    available_only: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    doctors = db.execute(select(Doctor)).scalars().all()
    if hospital_id:
        doctors = [d for d in doctors if d.hospital_id == hospital_id]
    if specialization:
        doctors = [d for d in doctors if specialization.lower() in d.specialization.lower()]
    if available_only:
        doctors = [d for d in doctors if d.available_today]
    total = len(doctors)
    page = doctors[offset: offset + limit]
    return {
        "total":   total,
        "limit":   limit,
        "offset":  offset,
        "doctors": [_doctor_doc(d) for d in page],
    }


def update_doctor(db: Session, doctor_id: uuid.UUID, data: dict) -> dict:
    doc = db.execute(select(Doctor).where(Doctor.id == doctor_id)).scalars().first()
    if not doc:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(
            code="doctor_not_found", message="Doctor not found",
        ))
    for field in ("name", "specialization", "qualification", "experience_years",
                  "consultation_fee", "rating", "available_today"):
        if field in data and data[field] is not None:
            setattr(doc, field, data[field])
    doc.updated_at = _now()
    db.commit()
    return _doctor_doc(doc)


def delete_doctor(db: Session, doctor_id: uuid.UUID) -> dict:
    doc = db.execute(select(Doctor).where(Doctor.id == doctor_id)).scalars().first()
    if not doc:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(
            code="doctor_not_found", message="Doctor not found",
        ))
    db.delete(doc)
    db.commit()
    return {"deleted": True, "doctor_id": str(doctor_id)}


# ── availability ──────────────────────────────────────────────────────────────

def get_availability(db: Session, doctor_id: uuid.UUID, days: int = 7) -> dict:
    """Return upcoming slots for a doctor within the next `days` days."""
    # Verify doctor exists
    doc = db.execute(select(Doctor).where(Doctor.id == doctor_id)).scalars().first()
    if not doc:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(
            code="doctor_not_found", message="Doctor not found",
        ))
    all_slots = db.execute(select(Slot)).scalars().all()
    today = datetime.date.today()
    cutoff = today + datetime.timedelta(days=days)
    slots = [
        s for s in all_slots
        if str(getattr(s, "doctor_id", None)) == str(doctor_id)
        and today <= s.date < cutoff
        and getattr(s, "booked_count", 0) < getattr(s, "max_capacity", 1)
    ]
    return {
        "doctor_id": str(doctor_id),
        "days":      days,
        "slots": [
            {
                "id":         str(s.id),
                "date":       str(s.date),
                "start_time": str(s.start_time),
                "end_time":   str(s.end_time),
            }
            for s in slots
        ],
    }

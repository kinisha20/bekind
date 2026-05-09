"""
M8 Consent & GDPR — service layer.

Features
--------
- Record explicit user consent to a versioned Terms & Privacy Policy
- Retrieve the full consent history for a user
- Check whether a user has the current active consent version
- Process a Right-to-Erasure (data deletion) request:
    • Anonymise PII on the User record
    • Soft-delete open bookings (future)
    • Trigger the anonymize_deleted_user Celery task
- Export a GDPR data-portability package for a user
"""
from __future__ import annotations

import datetime
import uuid
from datetime import timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ConsentLog, User, Booking, BookingStatus
from app.db.session import get_session_factory

# ── config ────────────────────────────────────────────────────────────────────

CURRENT_CONSENT_VERSION = "v2.1"


# ── helpers ───────────────────────────────────────────────────────────────────

def _now() -> datetime.datetime:
    return datetime.datetime.now(timezone.utc)


# ── consent management ────────────────────────────────────────────────────────

def record_consent(db: Session, user_id: uuid.UUID, version: str) -> dict:
    """Record that a user has accepted a specific T&C / Privacy Policy version."""
    entry = ConsentLog(
        id=uuid.uuid4(),
        user_id=user_id,
        consent_version=version,
        consented_at=_now(),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return {
        "id":               str(entry.id),
        "user_id":          str(entry.user_id),
        "consent_version":  entry.consent_version,
        "consented_at":     entry.consented_at.isoformat(),
    }


def get_consent_history(db: Session, user_id: uuid.UUID) -> list[dict]:
    """Return all consent log entries for a user, newest first."""
    rows = (
        db.execute(select(ConsentLog).where(ConsentLog.user_id == user_id))
        .scalars()
        .all()
    )
    return [
        {
            "id":              str(r.id),
            "consent_version": r.consent_version,
            "consented_at":    r.consented_at.isoformat(),
        }
        for r in sorted(rows, key=lambda x: x.consented_at, reverse=True)
    ]


def has_current_consent(db: Session, user_id: uuid.UUID) -> bool:
    """Return True if user has accepted the current active consent version."""
    history = get_consent_history(db, user_id)
    return any(e["consent_version"] == CURRENT_CONSENT_VERSION for e in history)


def get_consent_status(db: Session, user_id: uuid.UUID) -> dict:
    return {
        "current_version":   CURRENT_CONSENT_VERSION,
        "has_consent":       has_current_consent(db, user_id),
        "history_count":     len(get_consent_history(db, user_id)),
    }


# ── right to erasure ──────────────────────────────────────────────────────────

def request_erasure(db: Session, user_id: uuid.UUID) -> dict:
    """
    GDPR Right-to-Erasure:
    1. Anonymise PII on the User row
    2. Cancel future bookings
    3. Enqueue background anonymization via Celery
    """
    from app.core.celery_app import celery_app

    user = db.execute(select(User).where(User.id == user_id)).scalars().first()
    if not user:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(
            code="user_not_found", message="User not found",
        ))

    # Anonymise PII
    anon_suffix = str(user_id)[:8]
    user.phone       = f"DELETED_{anon_suffix}"
    user.full_name   = "Deleted User"
    user.is_active   = False

    # Cancel pending bookings
    bookings = (
        db.execute(select(Booking).where(Booking.user_id == user_id))
        .scalars().all()
    )
    cancelled = 0
    for b in bookings:
        if b.status in (BookingStatus.PENDING, BookingStatus.CONFIRMED, "pending", "confirmed"):
            b.status = "cancelled"
            cancelled += 1

    db.commit()

    # Enqueue async anonymization (clears refresh tokens etc.)
    try:
        celery_app.send_task("anonymize_deleted_user", args=[str(user_id)])
    except Exception:
        pass  # fire-and-forget

    return {
        "user_id":          str(user_id),
        "status":           "erasure_initiated",
        "bookings_cancelled": cancelled,
    }


# ── data portability ──────────────────────────────────────────────────────────

def export_user_data(db: Session, user_id: uuid.UUID) -> dict[str, Any]:
    """
    GDPR Data Portability — build a JSON package of everything we hold
    about the user (profile, bookings, consent history).
    """
    user = db.execute(select(User).where(User.id == user_id)).scalars().first()
    if not user:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(
            code="user_not_found", message="User not found",
        ))

    bookings = (
        db.execute(select(Booking).where(Booking.user_id == user_id))
        .scalars().all()
    )
    consent_history = get_consent_history(db, user_id)

    return {
        "exported_at": _now().isoformat(),
        "profile": {
            "id":         str(user.id),
            "phone":      user.phone,
            "full_name":  getattr(user, "full_name", None),
            "role":       str(user.role),
            "created_at": user.created_at.isoformat() if user.created_at else None,
        },
        "bookings": [
            {
                "id":          str(b.id),
                "booking_ref": b.booking_ref,
                "status":      str(b.status),
                "booked_at":   b.booked_at.isoformat() if b.booked_at else None,
            }
            for b in bookings
        ],
        "consent_history": consent_history,
    }

"""M5 Reviews — service layer (string-based moderation status)."""
from __future__ import annotations

import uuid
import datetime
from datetime import timezone

from sqlalchemy import select

from app.db.models import Booking, BookingStatus, Hospital, Doctor, Review
from app.db.session import get_session_factory

_PENDING = "pending_moderation"
_APPROVED = "approved"
_REJECTED = "rejected"


def _now():
    return datetime.datetime.now(timezone.utc)


class ReviewNotFoundError(Exception):
    pass


class ReviewForbiddenError(Exception):
    pass


class ReviewConflictError(Exception):
    pass


class ReviewBusinessError(Exception):
    pass


def _status_val(r):
    s = r.moderation_status
    return s.value if hasattr(s, "value") else str(s)


def _to_dict(r: Review) -> dict:
    return {
        "id": str(r.id),
        "user_id": str(r.user_id),
        "hospital_id": str(r.hospital_id),
        "doctor_id": str(r.doctor_id) if r.doctor_id else None,
        "booking_id": str(r.booking_id),
        "rating": r.rating,
        "title": r.title,
        "body": r.body,
        "moderation_status": _status_val(r),
        "is_active": r.is_active,
        "helpful_votes": r.helpful_votes,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }


def _recompute_rating(items, hospital_id, hospital):
    approved = [r for r in items if r.hospital_id == hospital_id
                and r.is_active and _status_val(r) == _APPROVED]
    hospital.overall_rating = round(sum(r.rating for r in approved) / len(approved), 2) if approved else 0.0
    hospital.total_reviews = len(approved)


def submit_review(*, user_id: uuid.UUID, data: dict) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        booking = db.execute(
            select(Booking).where(Booking.id == uuid.UUID(data["booking_id"]))
        ).scalar_one_or_none()
        if booking is None:
            raise ReviewNotFoundError("Booking not found.")
        if booking.user_id != user_id:
            raise ReviewForbiddenError("Cannot review a booking that is not yours.")
        if booking.status != BookingStatus.COMPLETED:
            raise ReviewBusinessError("Reviews only allowed for completed bookings.")
        all_reviews = db.execute(select(Review)).scalars().all()
        if next((r for r in all_reviews if r.booking_id == booking.id and r.is_active), None):
            raise ReviewConflictError("Already reviewed this booking.")
        rating = data.get("rating", 0)
        if not (1 <= rating <= 5):
            raise ReviewBusinessError("Rating must be 1-5.")
        now = _now()
        review = Review(
            id=uuid.uuid4(), user_id=user_id, hospital_id=booking.hospital_id,
            doctor_id=uuid.UUID(data["doctor_id"]) if data.get("doctor_id") else None,
            booking_id=booking.id, rating=rating,
            title=data.get("title"), body=data.get("body"),
            moderation_status=_PENDING, is_active=True, helpful_votes=0,
            created_at=now, updated_at=now,
        )
        db.add(review); db.commit(); db.refresh(review)
        return _to_dict(review)


def list_hospital_reviews(*, hospital_id: uuid.UUID, approved_only: bool = True) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        if db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none() is None:
            raise ReviewNotFoundError(f"Hospital '{hospital_id}' not found.")
        items = db.execute(select(Review)).scalars().all()
    items = [r for r in items if r.hospital_id == hospital_id and r.is_active]
    if approved_only:
        items = [r for r in items if _status_val(r) == _APPROVED]
    return [_to_dict(r) for r in items]


def list_doctor_reviews(*, doctor_id: uuid.UUID) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        if db.execute(select(Doctor).where(Doctor.id == doctor_id)).scalar_one_or_none() is None:
            raise ReviewNotFoundError(f"Doctor '{doctor_id}' not found.")
        items = db.execute(select(Review)).scalars().all()
    return [_to_dict(r) for r in items
            if r.doctor_id == doctor_id and r.is_active and _status_val(r) == _APPROVED]


def moderate_review(*, review_id: uuid.UUID, new_status: str) -> dict:
    if new_status not in {_PENDING, _APPROVED, _REJECTED}:
        raise ReviewBusinessError(f"Invalid status '{new_status}'.")
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        review = db.execute(select(Review).where(Review.id == review_id)).scalar_one_or_none()
        if review is None:
            raise ReviewNotFoundError(f"Review '{review_id}' not found.")
        review.moderation_status = new_status
        review.updated_at = _now()
        db.add(review)
        hospital = db.execute(select(Hospital).where(Hospital.id == review.hospital_id)).scalar_one_or_none()
        if hospital:
            all_rev = db.execute(select(Review)).scalars().all()
            _recompute_rating(all_rev, review.hospital_id, hospital)
            db.add(hospital)
        db.commit(); db.refresh(review)
        return _to_dict(review)


def delete_review(*, review_id: uuid.UUID, user_id: uuid.UUID) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        review = db.execute(select(Review).where(Review.id == review_id)).scalar_one_or_none()
        if review is None or not review.is_active:
            raise ReviewNotFoundError(f"Review '{review_id}' not found.")
        if review.user_id != user_id:
            raise ReviewForbiddenError("Cannot delete another user's review.")
        review.is_active = False
        review.updated_at = _now()
        db.add(review); db.commit()
        return {"id": str(review.id), "deleted": True}

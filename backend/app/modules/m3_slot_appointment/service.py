"""M3 — Slot & Appointment Engine: business-logic service layer."""
from __future__ import annotations

import random
import re
import string
import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from sqlalchemy import select

from app.db.models import (
    Booking, BookingStatus, Doctor, Hospital, HospitalService,
    PatientGender, Slot, SlotStatus, SlotType, Service,
)
from app.db.session import get_session_factory

# ── Constants ─────────────────────────────────────────────────────────────────
CONVENIENCE_FEE = 150.0
GST_RATE = 0.18
BOOKING_WINDOW_DAYS = 30
MIN_CANCEL_HOURS = 2


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _today() -> date:
    return _now_utc().date()


def _make_booking_ref() -> str:
    year = _now_utc().year
    digits = "".join(random.choices(string.digits, k=6))
    return f"BK-{year}-{digits}"


def _calc_price(base: float) -> dict:
    subtotal = base + CONVENIENCE_FEE
    gst = round(subtotal * GST_RATE, 2)
    return {
        "base_price": base,
        "convenience_fee": CONVENIENCE_FEE,
        "gst": gst,
        "total": round(subtotal + gst, 2),
    }


def _slot_to_dict(s: Slot) -> dict:
    return {
        "id": str(s.id),
        "hospital_id": str(s.hospital_id),
        "doctor_id": str(s.doctor_id) if s.doctor_id else None,
        "date": s.date.isoformat() if hasattr(s.date, "isoformat") else str(s.date),
        "start_time": s.start_time.isoformat() if hasattr(s.start_time, "isoformat") else str(s.start_time),
        "end_time": s.end_time.isoformat() if hasattr(s.end_time, "isoformat") else str(s.end_time),
        "status": s.status.value if hasattr(s.status, "value") else s.status,
        "slot_type": s.slot_type.value if hasattr(s.slot_type, "value") else s.slot_type,
    }


def _booking_to_dict(b: Booking) -> dict:
    breakdown = _calc_price(b.base_price)
    return {
        "id": str(b.id),
        "booking_ref": b.booking_ref,
        "user_id": str(b.user_id),
        "slot_id": str(b.slot_id),
        "hospital_id": str(b.hospital_id),
        "doctor_id": str(b.doctor_id) if b.doctor_id else None,
        "service_category": b.service_category_slug,
        "patient_name": b.patient_name,
        "patient_age": b.patient_age,
        "patient_gender": b.patient_gender.value if b.patient_gender and hasattr(b.patient_gender, "value") else b.patient_gender,
        "status": b.status.value if hasattr(b.status, "value") else b.status,
        "payment_status": b.payment_status.value if hasattr(b.payment_status, "value") else b.payment_status,
        "price_breakdown": breakdown,
        "booked_at": b.booked_at.isoformat() if b.booked_at else None,
        "updated_at": b.updated_at.isoformat() if b.updated_at else None,
    }


# ── Slot operations ───────────────────────────────────────────────────────────

def list_slots(
    *,
    hospital_id: uuid.UUID,
    slot_date: date,
    doctor_id: uuid.UUID | None = None,
) -> list[dict]:
    today = _today()
    if slot_date < today:
        raise ValueError("Cannot query past slots.")
    if (slot_date - today).days > BOOKING_WINDOW_DAYS:
        raise ValueError(f"Date outside {BOOKING_WINDOW_DAYS}-day booking window.")

    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")

        all_slots = db.execute(select(Slot)).scalars().all()

    slots = [
        s for s in all_slots
        if s.hospital_id == hospital_id
        and s.date == slot_date
        and (s.status.value if hasattr(s.status, "value") else s.status) == "available"
    ]
    if doctor_id is not None:
        slots = [s for s in slots if s.doctor_id == doctor_id]

    return [_slot_to_dict(s) for s in slots]


def bulk_create_slots(
    *,
    hospital_id: uuid.UUID,
    data: dict,
) -> dict:
    from_date: date = data["from_date"]
    to_date: date = data["to_date"]
    start_str: str = data["start_time"]
    end_str: str = data["end_time"]
    interval: int = data["interval_minutes"]
    doctor_id: uuid.UUID | None = data.get("doctor_id")
    slot_type_str: str = data.get("slot_type", "consultation")

    start_h, start_m = map(int, start_str.split(":"))
    end_h, end_m = map(int, end_str.split(":"))

    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")

        # Fetch existing slots for dedup
        all_existing = db.execute(select(Slot)).scalars().all()
        existing_keys = {
            (s.hospital_id, s.date, str(s.start_time))
            for s in all_existing
        }

        created = 0
        skipped = 0
        current_date = from_date
        slot_type = SlotType.CONSULTATION if slot_type_str == "consultation" else SlotType.PROCEDURE

        while current_date <= to_date:
            slot_start = time(start_h, start_m)
            while True:
                slot_end_minutes = slot_start.hour * 60 + slot_start.minute + interval
                if slot_end_minutes > end_h * 60 + end_m:
                    break
                slot_end = time(slot_end_minutes // 60, slot_end_minutes % 60)
                key = (hospital_id, current_date, slot_start.isoformat())
                if key in existing_keys:
                    skipped += 1
                else:
                    s = Slot(
                        id=uuid.uuid4(),
                        hospital_id=hospital_id,
                        doctor_id=doctor_id,
                        date=current_date,
                        start_time=slot_start,
                        end_time=slot_end,
                        status=SlotStatus.AVAILABLE,
                        slot_type=slot_type,
                    )
                    db.add(s)
                    existing_keys.add(key)
                    created += 1
                # Advance
                next_minutes = slot_start.hour * 60 + slot_start.minute + interval
                if next_minutes >= end_h * 60 + end_m:
                    break
                slot_start = time(next_minutes // 60, next_minutes % 60)
            current_date += timedelta(days=1)

        db.commit()

    return {"created": created, "skipped": skipped}


# ── Appointment operations ────────────────────────────────────────────────────

MAX_PENDING_BOOKINGS = 3
LOCK_TTL_SECONDS = 30
LOCK_TIMEOUT_SECONDS = 2


class SlotLockTimeout(Exception):
    pass


def create_appointment(*, user_id: uuid.UUID, data: dict, redis_client=None) -> dict:
    slot_id: uuid.UUID = data["slot_id"]
    hospital_id: uuid.UUID = data["hospital_id"]

    # ── Step 1: Acquire Redis distributed lock BEFORE any DB read ─────────────
    lock_key = f"slot_lock:{slot_id}"
    lock_acquired = False
    if redis_client is not None:
        import time as _time
        deadline = _time.monotonic() + LOCK_TIMEOUT_SECONDS
        while _time.monotonic() < deadline:
            if redis_client.setnx(lock_key, "1", ttl_seconds=LOCK_TTL_SECONDS):
                lock_acquired = True
                break
            _time.sleep(0.05)
        if not lock_acquired:
            raise SlotLockTimeout("Slot temporarily unavailable.")

    try:
        SessionLocal = get_session_factory()
        with SessionLocal() as db:
            # ── Step 2: Read slot status AFTER acquiring lock ─────────────────
            all_slots = db.execute(select(Slot)).scalars().all()
            slot = next((s for s in all_slots if s.id == slot_id), None)
            if slot is None:
                raise LookupError(f"Slot '{slot_id}' not found.")

            slot_status = slot.status.value if hasattr(slot.status, "value") else slot.status
            if slot_status != "available":
                raise ConflictError("Slot is no longer available.")

            # ── Step 3: Validate date ────────────────────────────────────────
            slot_date = slot.date
            if isinstance(slot_date, str):
                slot_date = date.fromisoformat(slot_date)
            if slot_date < _today():
                raise ValueError("Cannot book a past slot.")

            # ── Step 4: Max 3 pending bookings check ─────────────────────────
            all_bookings = db.execute(select(Booking)).scalars().all()
            pending_count = sum(
                1 for b in all_bookings
                if b.user_id == user_id
                and (b.status.value if hasattr(b.status, "value") else b.status) == "pending"
            )
            if pending_count >= MAX_PENDING_BOOKINGS:
                raise ValueError("MAX_PENDING_BOOKINGS_REACHED")

            # ── Step 5: Determine price ──────────────────────────────────────
            all_hs = db.execute(select(HospitalService)).scalars().all()
            base_price = 0.0
            doctor_id = data.get("doctor_id")

            if data.get("service_category"):
                all_svcs = db.execute(select(Service)).scalars().all()
                svc = next((s for s in all_svcs if s.slug == data["service_category"]), None)
                if svc:
                    hs = next(
                        (r for r in all_hs if r.hospital_id == hospital_id and r.service_id == svc.id),
                        None,
                    )
                    if hs:
                        base_price = hs.price_min

            if doctor_id and base_price == 0.0:
                all_docs = db.execute(select(Doctor)).scalars().all()
                doc = next((d for d in all_docs if d.id == doctor_id), None)
                if doc:
                    base_price = doc.consultation_fee

            price = _calc_price(base_price)
            booking_ref = _make_booking_ref()

            # ── Step 6: Postgres transaction — slot+booking atomically ────────
            slot.status = SlotStatus.BOOKED

            gender_val = data.get("patient_gender")
            gender_enum = PatientGender(gender_val) if gender_val else None

            booking = Booking(
                id=uuid.uuid4(),
                booking_ref=booking_ref,
                user_id=user_id,
                slot_id=slot_id,
                hospital_id=hospital_id,
                service_category_slug=data.get("service_category"),
                doctor_id=doctor_id,
                patient_name=data["patient_name"],
                patient_age=data.get("patient_age"),
                patient_phone=data.get("patient_phone"),
                patient_email=data.get("patient_email"),
                patient_gender=gender_enum,
                base_price=base_price,
                convenience_fee=CONVENIENCE_FEE,
                gst_amount=price["gst"],
                total_amount=price["total"],
                status=BookingStatus.PENDING,
            )
            db.add(slot)
            db.add(booking)
            db.commit()
            db.refresh(booking)
            result = _booking_to_dict(booking)

    finally:
        # ── Step 7: Release lock AFTER successful commit ──────────────────────
        if redis_client is not None and lock_acquired:
            redis_client.delete(lock_key)

    # ── Step 8: Celery confirmation task AFTER lock release ───────────────────
    try:
        from app.core.celery_app import celery_app
        celery_app.send_task("dispatch_booking_confirmation", args=[result["id"]])
    except Exception:
        pass

    return result


class ConflictError(Exception):
    pass


def get_appointment(*, appointment_id: uuid.UUID, user_id: uuid.UUID) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_bookings = db.execute(select(Booking)).scalars().all()

    booking = next((b for b in all_bookings if b.id == appointment_id), None)
    if booking is None:
        raise LookupError(f"Appointment '{appointment_id}' not found.")
    if booking.user_id != user_id:
        raise PermissionError("Forbidden.")
    return _booking_to_dict(booking)


def list_appointments(*, user_id: uuid.UUID, status: str | None = None) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_bookings = db.execute(select(Booking)).scalars().all()

    bookings = [b for b in all_bookings if b.user_id == user_id]
    if status:
        bookings = [
            b for b in bookings
            if (b.status.value if hasattr(b.status, "value") else b.status) == status
        ]
    bookings.sort(key=lambda b: b.booked_at or _now_utc(), reverse=True)
    return [_booking_to_dict(b) for b in bookings]


def cancel_appointment(*, appointment_id: uuid.UUID, user_id: uuid.UUID) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_bookings = db.execute(select(Booking)).scalars().all()
        booking = next((b for b in all_bookings if b.id == appointment_id), None)

        if booking is None:
            raise LookupError(f"Appointment '{appointment_id}' not found.")
        if booking.user_id != user_id:
            raise PermissionError("Forbidden.")

        b_status = booking.status.value if hasattr(booking.status, "value") else booking.status
        if b_status == "cancelled":
            raise ValueError("Appointment already cancelled.")
        if b_status == "completed":
            raise ValueError("Cannot cancel a completed appointment.")

        # Check cancellation window using slot date + start_time
        all_slots = db.execute(select(Slot)).scalars().all()
        slot = next((s for s in all_slots if s.id == booking.slot_id), None)

        if slot:
            slot_date = slot.date
            slot_start = slot.start_time
            if isinstance(slot_date, str):
                slot_date = date.fromisoformat(slot_date)
            if isinstance(slot_start, str):
                slot_start = time.fromisoformat(slot_start)
            slot_dt = datetime.combine(slot_date, slot_start).replace(tzinfo=timezone.utc)
            hours_remaining = (slot_dt - _now_utc()).total_seconds() / 3600
            if hours_remaining < MIN_CANCEL_HOURS:
                raise ValueError(f"Cancellation window expired (< {MIN_CANCEL_HOURS}h before slot).")

        booking.status = BookingStatus.CANCELLED
        booking.updated_at = _now_utc()
        db.add(booking)

        # Free up the slot
        if slot:
            slot.status = SlotStatus.AVAILABLE
            db.add(slot)

        db.commit()

    return {
        "id": str(booking.id),
        "status": "cancelled",
        "refund_amount": booking.total_amount,
        "refund_status": "queued",
    }

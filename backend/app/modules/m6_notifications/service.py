"""
M6 Notifications — service layer.

Uses celery_app.send_task() so that _FakeCelery.send_task() intercepts
all dispatches during tests without needing @task-decorated callables.
"""
from __future__ import annotations

import uuid
import datetime
from datetime import timezone

from app.core.celery_app import celery_app

_log: list[dict] = []


def _now() -> str:
    return datetime.datetime.now(timezone.utc).isoformat()


def _record(event: str, recipient: str, payload: dict) -> dict:
    entry = {
        "id": str(uuid.uuid4()),
        "event": event,
        "recipient": recipient,
        "payload": payload,
        "queued_at": _now(),
    }
    _log.append(entry)
    return entry


def clear_log() -> None:
    _log.clear()


def get_log(limit: int = 50) -> list[dict]:
    return list(reversed(_log))[:limit]


def _dispatch(task_name: str, **kwargs) -> None:
    """Send a Celery task by name — works with real Celery and _FakeCelery."""
    try:
        celery_app.send_task(task_name, kwargs=kwargs)
    except Exception:
        pass  # fire-and-forget; log entry is still recorded below


def dispatch_booking_confirmed(
    booking_ref: str, phone: str, email: str | None,
    patient_name: str, hospital_name: str,
    slot_date: str, slot_time: str, amount: float,
) -> dict:
    _dispatch(
        "notifications.booking_confirmed",
        booking_ref=booking_ref, phone=phone, email=email,
        patient_name=patient_name, hospital_name=hospital_name,
        slot_date=slot_date, slot_time=slot_time, amount=amount,
    )
    return _record("booking_confirmed", phone, {
        "booking_ref": booking_ref, "hospital_name": hospital_name,
        "slot_date": slot_date, "amount": amount,
    })


def dispatch_booking_cancelled(
    booking_ref: str, phone: str, email: str | None,
    patient_name: str, refund_amount: float | None,
) -> dict:
    _dispatch(
        "notifications.booking_cancelled",
        booking_ref=booking_ref, phone=phone, email=email,
        patient_name=patient_name, refund_amount=refund_amount,
    )
    return _record("booking_cancelled", phone, {
        "booking_ref": booking_ref, "refund_amount": refund_amount,
    })


def dispatch_payment_success(
    booking_ref: str, phone: str, email: str | None,
    patient_name: str, amount: float, invoice_number: str,
) -> dict:
    _dispatch(
        "notifications.payment_success",
        booking_ref=booking_ref, phone=phone, email=email,
        patient_name=patient_name, amount=amount, invoice_number=invoice_number,
    )
    return _record("payment_success", phone, {
        "booking_ref": booking_ref, "amount": amount,
        "invoice_number": invoice_number,
    })


def dispatch_otp(phone: str, otp: str) -> dict:
    _dispatch("notifications.otp", phone=phone, otp=otp)
    return _record("otp", phone, {"otp_length": len(otp)})


def dispatch_review_moderated(
    phone: str, email: str | None, patient_name: str, status: str,
) -> dict:
    _dispatch(
        "notifications.review_moderated",
        phone=phone, email=email, patient_name=patient_name, status=status,
    )
    return _record("review_moderated", phone, {"status": status})

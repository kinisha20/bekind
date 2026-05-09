"""
M6 Notifications — Celery task definitions.

In production: broker = Redis, backend = Redis.
In tests:      replaced by FakeCelery (conftest monkeypatch).
"""
from __future__ import annotations

import logging

from app.core.celery_app import celery_app

logger = logging.getLogger("bekind.notifications")


# ── helpers (real implementation; swap for Twilio / SES / SMTP in prod) ──────

def _send_sms(phone: str, body: str) -> None:
    """Simulate SMS dispatch — replace with Twilio SDK in prod."""
    logger.info("[SMS] → %s: %s", phone, body)


def _send_email(email: str, subject: str, body: str) -> None:
    """Simulate email dispatch — replace with SES/SMTP in prod."""
    logger.info("[EMAIL] → %s | %s | %s", email, subject, body)


# ── Celery tasks ─────────────────────────────────────────────────────────────

@celery_app.task(name="notifications.booking_confirmed", bind=True, max_retries=3)
def task_booking_confirmed(self, *, booking_ref: str, phone: str, email: str | None,
                           patient_name: str, hospital_name: str, slot_date: str,
                           slot_time: str, amount: float) -> dict:
    try:
        sms_body = (
            f"BeKind: Booking {booking_ref} confirmed at {hospital_name} "
            f"on {slot_date} {slot_time}. Total ₹{amount:.0f}."
        )
        _send_sms(phone, sms_body)

        if email:
            _send_email(
                email,
                subject=f"[BeKind] Booking Confirmed — {booking_ref}",
                body=(
                    f"Dear {patient_name},\n\n"
                    f"Your booking {booking_ref} at {hospital_name} is confirmed.\n"
                    f"Date: {slot_date} | Time: {slot_time}\n"
                    f"Total charged: ₹{amount:.2f}\n\n"
                    f"Thank you for choosing BeKind!"
                ),
            )
        return {"status": "sent", "booking_ref": booking_ref}
    except Exception as exc:
        logger.error("booking_confirmed task failed: %s", exc)
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="notifications.booking_cancelled", bind=True, max_retries=3)
def task_booking_cancelled(self, *, booking_ref: str, phone: str, email: str | None,
                           patient_name: str, refund_amount: float | None) -> dict:
    try:
        sms_body = (
            f"BeKind: Booking {booking_ref} has been cancelled."
            + (f" Refund of ₹{refund_amount:.0f} initiated." if refund_amount else "")
        )
        _send_sms(phone, sms_body)

        if email:
            _send_email(
                email,
                subject=f"[BeKind] Booking Cancelled — {booking_ref}",
                body=(
                    f"Dear {patient_name},\n\n"
                    f"Your booking {booking_ref} has been cancelled.\n"
                    + (f"Refund of ₹{refund_amount:.2f} will be credited within 5-7 business days.\n"
                       if refund_amount else "")
                    + "\nBeKind Team"
                ),
            )
        return {"status": "sent", "booking_ref": booking_ref}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="notifications.payment_success", bind=True, max_retries=3)
def task_payment_success(self, *, booking_ref: str, phone: str, email: str | None,
                         patient_name: str, amount: float, invoice_number: str) -> dict:
    try:
        _send_sms(phone, f"BeKind: Payment of ₹{amount:.0f} received. Invoice: {invoice_number}.")
        if email:
            _send_email(
                email,
                subject=f"[BeKind] Payment Received — {invoice_number}",
                body=(
                    f"Dear {patient_name},\n\n"
                    f"Payment of ₹{amount:.2f} for booking {booking_ref} received.\n"
                    f"Invoice No: {invoice_number}\n\nBeKind Team"
                ),
            )
        return {"status": "sent", "invoice_number": invoice_number}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="notifications.otp", bind=True, max_retries=3)
def task_send_otp(self, *, phone: str, otp: str) -> dict:
    try:
        _send_sms(phone, f"Your BeKind OTP is {otp}. Valid for 5 minutes. Do not share.")
        return {"status": "sent", "phone": phone}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=10)


@celery_app.task(name="notifications.review_moderated", bind=True, max_retries=3)
def task_review_moderated(self, *, phone: str, email: str | None,
                          patient_name: str, status: str) -> dict:
    try:
        verb = "approved" if status == "approved" else "not published"
        _send_sms(phone, f"BeKind: Your review has been {verb}.")
        if email:
            _send_email(
                email,
                subject="[BeKind] Review Status Update",
                body=f"Dear {patient_name},\n\nYour review has been {verb}.\n\nBeKind Team",
            )
        return {"status": "sent"}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)

"""M4 Payments — service layer (Razorpay + invoice logic)."""
from __future__ import annotations

import hashlib
import hmac
import uuid
import datetime
from datetime import timezone

from sqlalchemy import select

from app.db.models import (
    Booking, BookingStatus, Payment, PaymentStatus,
    PaymentTransactionStatus, Hospital, Doctor,
)
from app.db.session import get_session_factory


# ── helpers ───────────────────────────────────────────────────────────────────

def _now() -> datetime.datetime:
    return datetime.datetime.now(timezone.utc)


def _payment_to_dict(p: Payment) -> dict:
    return {
        "id": str(p.id),
        "booking_id": str(p.booking_id),
        "user_id": str(p.user_id),
        "razorpay_order_id": p.razorpay_order_id,
        "razorpay_payment_id": p.razorpay_payment_id,
        "amount": p.amount,
        "currency": p.currency,
        "status": p.status.value if hasattr(p.status, "value") else p.status,
        "base_price": p.base_price,
        "convenience_fee": p.convenience_fee,
        "cgst": p.cgst,
        "sgst": p.sgst,
        "refund_id": p.refund_id,
        "refund_amount": p.refund_amount,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


def _fake_razorpay_order(amount_inr: float) -> dict:
    """Simulate Razorpay order creation (replace with real SDK call in prod)."""
    order_id = "order_" + uuid.uuid4().hex[:16]
    return {"id": order_id, "amount": int(amount_inr * 100), "currency": "INR"}


def _verify_razorpay_signature(
    order_id: str, payment_id: str, signature: str, secret: str = "test_secret"
) -> bool:
    """HMAC-SHA256 verification per Razorpay spec."""
    payload = f"{order_id}|{payment_id}"
    mac = hmac.new(secret.encode(), payload.encode(), hashlib.sha256)
    expected = mac.hexdigest()
    return hmac.compare_digest(expected, signature)


# ── public service functions ──────────────────────────────────────────────────

class PaymentConflictError(Exception):
    pass


class PaymentNotFoundError(Exception):
    pass


class PaymentForbiddenError(Exception):
    pass


class PaymentBusinessError(Exception):
    pass


def initiate_payment(*, booking_id: uuid.UUID, user_id: uuid.UUID) -> dict:
    """Create a Razorpay order and a Payment record in INITIATED state."""
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        # Validate booking exists and belongs to caller
        booking = db.execute(
            select(Booking).where(Booking.id == booking_id)
        ).scalar_one_or_none()
        if booking is None:
            raise PaymentNotFoundError(f"Booking '{booking_id}' not found.")
        if booking.user_id != user_id:
            raise PaymentForbiddenError("You cannot pay for another user's booking.")

        # Check booking is in a payable state
        if booking.status not in (BookingStatus.PENDING, BookingStatus.CONFIRMED):
            raise PaymentBusinessError(
                f"Booking status '{booking.status.value}' is not payable."
            )

        # Idempotency: check if payment already initiated
        all_payments = db.execute(select(Payment)).scalars().all()
        existing = next((p for p in all_payments if p.booking_id == booking_id), None)
        if existing and existing.status == PaymentTransactionStatus.PAID:
            raise PaymentConflictError("This booking is already paid.")
        if existing:
            # Return the existing initiated payment
            return {**_payment_to_dict(existing), "razorpay_order": {
                "id": existing.razorpay_order_id,
                "amount": int(existing.amount * 100),
                "currency": "INR",
            }}

        # Build price breakdown
        base = float(booking.base_price or 0)
        conv = float(booking.convenience_fee or 150)
        cgst = round((base + conv) * 0.09, 2)
        sgst = round((base + conv) * 0.09, 2)
        total = round(base + conv + cgst + sgst, 2)

        # Create Razorpay order (simulated)
        order = _fake_razorpay_order(total)

        payment = Payment(
            id=uuid.uuid4(),
            booking_id=booking_id,
            user_id=user_id,
            razorpay_order_id=order["id"],
            amount=total,
            currency="INR",
            base_price=base,
            convenience_fee=conv,
            cgst=cgst,
            sgst=sgst,
            status=PaymentTransactionStatus.INITIATED,
            created_at=_now(),
            updated_at=_now(),
        )
        db.add(payment)
        db.commit()
        db.refresh(payment)

        return {**_payment_to_dict(payment), "razorpay_order": order}


def verify_payment(
    *,
    payment_id: uuid.UUID,
    user_id: uuid.UUID,
    razorpay_order_id: str,
    razorpay_payment_id: str,
    razorpay_signature: str,
) -> dict:
    """Verify Razorpay signature and mark booking as paid."""
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        payment = db.execute(
            select(Payment).where(Payment.id == payment_id)
        ).scalar_one_or_none()
        if payment is None:
            raise PaymentNotFoundError(f"Payment '{payment_id}' not found.")
        if payment.user_id != user_id:
            raise PaymentForbiddenError("IDOR: cannot verify another user's payment.")
        if payment.status == PaymentTransactionStatus.PAID:
            raise PaymentConflictError("Payment already verified.")

        # Verify signature
        if not _verify_razorpay_signature(razorpay_order_id, razorpay_payment_id, razorpay_signature):
            payment.status = PaymentTransactionStatus.FAILED
            payment.updated_at = _now()
            db.add(payment)
            db.commit()
            raise PaymentBusinessError("Razorpay signature verification failed.")

        # Mark payment paid
        payment.razorpay_payment_id = razorpay_payment_id
        payment.razorpay_signature = razorpay_signature
        payment.status = PaymentTransactionStatus.PAID
        payment.updated_at = _now()
        db.add(payment)

        # Mark booking paid
        booking = db.execute(
            select(Booking).where(Booking.id == payment.booking_id)
        ).scalar_one_or_none()
        if booking:
            booking.payment_status = PaymentStatus.PAID
            db.add(booking)

        db.commit()
        db.refresh(payment)
        return _payment_to_dict(payment)


def get_payment(*, payment_id: uuid.UUID, user_id: uuid.UUID) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        payment = db.execute(
            select(Payment).where(Payment.id == payment_id)
        ).scalar_one_or_none()
        if payment is None:
            raise PaymentNotFoundError(f"Payment '{payment_id}' not found.")
        if payment.user_id != user_id:
            raise PaymentForbiddenError("IDOR: cannot view another user's payment.")
        return _payment_to_dict(payment)


def get_payment_by_booking(*, booking_id: uuid.UUID, user_id: uuid.UUID) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_payments = db.execute(select(Payment)).scalars().all()
        payment = next((p for p in all_payments if p.booking_id == booking_id), None)
        if payment is None:
            raise PaymentNotFoundError(f"No payment for booking '{booking_id}'.")
        if payment.user_id != user_id:
            raise PaymentForbiddenError("IDOR: cannot view another user's payment.")
        return _payment_to_dict(payment)


def refund_payment(*, payment_id: uuid.UUID, user_id: uuid.UUID) -> dict:
    """Initiate refund — booking must be cancelled."""
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        payment = db.execute(
            select(Payment).where(Payment.id == payment_id)
        ).scalar_one_or_none()
        if payment is None:
            raise PaymentNotFoundError(f"Payment '{payment_id}' not found.")
        if payment.user_id != user_id:
            raise PaymentForbiddenError("IDOR: cannot refund another user's payment.")
        if payment.status != PaymentTransactionStatus.PAID:
            raise PaymentBusinessError("Only paid payments can be refunded.")

        # Check booking is cancelled
        booking = db.execute(
            select(Booking).where(Booking.id == payment.booking_id)
        ).scalar_one_or_none()
        if booking is None or booking.status != BookingStatus.CANCELLED:
            raise PaymentBusinessError("Refund only allowed when booking is cancelled.")

        # Simulate refund
        refund_id = "rfnd_" + uuid.uuid4().hex[:16]
        now = _now()
        payment.refund_id = refund_id
        payment.refund_amount = payment.amount
        payment.status = PaymentTransactionStatus.REFUNDED
        payment.refunded_at = now
        payment.updated_at = now
        db.add(payment)

        # Update booking payment status
        booking.payment_status = PaymentStatus.REFUNDED
        db.add(booking)

        db.commit()
        db.refresh(payment)
        return _payment_to_dict(payment)


def get_invoice(*, booking_id: uuid.UUID, user_id: uuid.UUID) -> dict:
    """Generate invoice JSON for a booking."""
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        booking = db.execute(
            select(Booking).where(Booking.id == booking_id)
        ).scalar_one_or_none()
        if booking is None:
            raise PaymentNotFoundError(f"Booking '{booking_id}' not found.")
        if booking.user_id != user_id:
            raise PaymentForbiddenError("IDOR: cannot view another user's invoice.")

        # Find payment record
        all_payments = db.execute(select(Payment)).scalars().all()
        payment = next((p for p in all_payments if p.booking_id == booking_id), None)

        # Hospital name
        hospital = db.execute(
            select(Hospital).where(Hospital.id == booking.hospital_id)
        ).scalar_one_or_none()
        hospital_name = hospital.name if hospital else "Unknown"

        # Doctor / service name
        doctor_name = "General Consultation"
        if booking.doctor_id:
            doc = db.execute(
                select(Doctor).where(Doctor.id == booking.doctor_id)
            ).scalar_one_or_none()
            if doc:
                doctor_name = doc.name

        base = float(payment.base_price if payment else booking.base_price or 0)
        conv = float(payment.convenience_fee if payment else booking.convenience_fee or 150)
        cgst = round((base + conv) * 0.09, 2) if not payment else payment.cgst
        sgst = round((base + conv) * 0.09, 2) if not payment else payment.sgst
        total = round(base + conv + cgst + sgst, 2)

        inv_number = f"INV-{booking.booking_ref}"

        return {
            "invoice_number": inv_number,
            "booking_ref": booking.booking_ref,
            "hospital_name": hospital_name,
            "patient_name": booking.patient_name,
            "service_name": doctor_name,
            "price_breakdown": {
                "base_price": base,
                "convenience_fee": conv,
                "cgst": cgst,
                "sgst": sgst,
                "total": total,
            },
            "payment_id": str(payment.id) if payment else None,
            "payment_status": (
                payment.status.value if payment and hasattr(payment.status, "value")
                else (payment.status if payment else "unpaid")
            ),
            "issued_at": _now().isoformat(),
        }

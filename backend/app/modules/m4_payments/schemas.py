"""M4 Payments — Pydantic schemas."""
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, Field


class PaymentInitiateRequest(BaseModel):
    booking_id: str = Field(..., description="UUID of the booking to pay for")


class PaymentVerifyRequest(BaseModel):
    payment_id: str = Field(..., description="UUID of the payment record to verify")
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class RefundRequest(BaseModel):
    reason: str | None = Field(None, max_length=256)


class PriceBreakdown(BaseModel):
    base_price: float
    convenience_fee: float
    cgst: float
    sgst: float
    total: float


class PaymentOut(BaseModel):
    id: str
    booking_id: str
    user_id: str
    razorpay_order_id: str | None
    razorpay_payment_id: str | None
    amount: float
    currency: str
    status: str
    base_price: float
    convenience_fee: float
    cgst: float
    sgst: float
    refund_id: str | None
    refund_amount: float | None
    created_at: str


class InvoiceOut(BaseModel):
    invoice_number: str
    booking_ref: str
    hospital_name: str
    patient_name: str
    service_name: str
    price_breakdown: PriceBreakdown
    payment_id: str | None
    payment_status: str
    issued_at: str

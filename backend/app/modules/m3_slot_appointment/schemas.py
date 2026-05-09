"""M3 — Slot & Appointment Engine: Pydantic schemas."""
from __future__ import annotations

import re
import uuid
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

PatientGenderStr = Literal["male", "female", "other"]
BookingStatusStr = Literal["pending", "confirmed", "cancelled", "completed", "no_show"]
SlotStatusStr = Literal["available", "booked", "blocked", "expired"]


# ── Slot schemas ──────────────────────────────────────────────────────────────

class SlotResponse(BaseModel):
    id: uuid.UUID
    hospital_id: uuid.UUID
    doctor_id: uuid.UUID | None
    date: date
    start_time: time
    end_time: time
    status: SlotStatusStr
    slot_type: str


class BulkSlotCreateRequest(BaseModel):
    from_date: date
    to_date: date
    start_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    end_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    interval_minutes: int = Field(..., ge=10, le=480)
    doctor_id: uuid.UUID | None = None
    slot_type: Literal["consultation", "procedure"] = "consultation"

    @model_validator(mode="after")
    def check_dates(self) -> "BulkSlotCreateRequest":
        if self.to_date < self.from_date:
            raise ValueError("to_date must be after from_date")
        return self


class BulkSlotCreateResponse(BaseModel):
    created: int
    skipped: int


# ── Appointment schemas ───────────────────────────────────────────────────────

class AppointmentCreateRequest(BaseModel):
    slot_id: uuid.UUID
    hospital_id: uuid.UUID
    service_category: str | None = Field(None, max_length=80)
    doctor_id: uuid.UUID | None = None
    patient_name: str = Field(..., min_length=1, max_length=200)
    patient_age: int = Field(..., ge=0, le=150)
    patient_phone: str = Field(..., pattern=r"^\d{10}$")
    patient_email: str | None = Field(None, max_length=320)
    patient_gender: PatientGenderStr


class PriceBreakdown(BaseModel):
    base_price: float
    convenience_fee: float
    gst: float
    total: float


class AppointmentResponse(BaseModel):
    id: uuid.UUID
    booking_ref: str
    user_id: uuid.UUID
    slot_id: uuid.UUID
    hospital_id: uuid.UUID
    doctor_id: uuid.UUID | None
    service_category: str | None
    patient_name: str
    patient_age: int | None
    patient_gender: str | None
    status: BookingStatusStr
    payment_status: str
    price_breakdown: PriceBreakdown
    booked_at: datetime
    updated_at: datetime


class AppointmentCancelResponse(BaseModel):
    id: uuid.UUID
    status: str
    refund_amount: float
    refund_status: str

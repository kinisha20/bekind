"""M2 — Hospital Registry: Pydantic schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

# ── Enums as literals ─────────────────────────────────────────────────────────

VerificationStatus = Literal["unverified", "pending_review", "verified", "suspended"]
HospitalTypeStr = Literal["government", "private", "clinic"]
AdminRoleStr = Literal["owner", "staff"]

# ── Request schemas ───────────────────────────────────────────────────────────

class HospitalCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=240)
    address: str = Field(..., min_length=5, max_length=500)
    lat: float = Field(..., ge=-90.0, le=90.0)
    lng: float = Field(..., ge=-180.0, le=180.0)
    area: str | None = Field(None, max_length=200)
    city: str | None = Field(None, max_length=120)
    phone: str | None = Field(None, max_length=20)
    emergency_available: bool = False
    hospital_type: HospitalTypeStr = "private"


class HospitalUpdateRequest(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=240)
    address: str | None = Field(None, min_length=5, max_length=500)
    lat: float | None = Field(None, ge=-90.0, le=90.0)
    lng: float | None = Field(None, ge=-180.0, le=180.0)
    area: str | None = Field(None, max_length=200)
    city: str | None = Field(None, max_length=120)
    phone: str | None = Field(None, max_length=20)
    emergency_available: bool | None = None
    hospital_type: HospitalTypeStr | None = None


class HospitalVerifyRequest(BaseModel):
    status: VerificationStatus


class EmergencyStatusRequest(BaseModel):
    emergency_available: bool
    er_wait_time_mins: int | None = Field(None, ge=0, le=1440)


class DoctorCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=240)
    specialization: str = Field(..., min_length=2, max_length=240)
    qualification: str | None = Field(None, max_length=240)
    experience_years: int = Field(0, ge=0, le=70)
    consultation_fee: float = Field(..., ge=0)
    available_today: bool = False


class HospitalServiceAddRequest(BaseModel):
    """Upsert a service to a hospital by service category slug."""
    category_slug: str = Field(..., min_length=2, max_length=80)
    price: float = Field(..., gt=0)
    availability: bool = True
    wait_time_mins: int | None = Field(None, ge=0, le=1440)


class HospitalServiceUpdateRequest(BaseModel):
    price: float | None = Field(None, gt=0)
    availability: bool | None = None
    wait_time_mins: int | None = Field(None, ge=0, le=1440)


# ── Response schemas ──────────────────────────────────────────────────────────

class HospitalSummaryResponse(BaseModel):
    id: uuid.UUID
    slug: str
    name: str
    area: str | None
    city: str | None
    lat: float
    lng: float
    hospital_type: str = "private"
    is_verified: bool
    emergency_available: bool
    overall_rating: float
    total_reviews: int
    verification_status: VerificationStatus
    distance_km: float | None = None

    model_config = {"from_attributes": True}


class HospitalDetailResponse(HospitalSummaryResponse):
    address: str | None = None
    phone: str | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class HospitalVerifyResponse(BaseModel):
    id: uuid.UUID
    is_verified: bool
    verification_status: VerificationStatus


class AdminEntry(BaseModel):
    user_id: uuid.UUID
    email: str | None
    role: AdminRoleStr
    accepted_at: datetime | None


class HospitalStatsResponse(BaseModel):
    total_bookings: int
    avg_rating: float
    profile_views: int


class DoctorResponse(BaseModel):
    id: uuid.UUID
    hospital_id: uuid.UUID
    name: str
    specialization: str
    qualification: str | None
    experience_years: int
    consultation_fee: float
    rating: float
    available_today: bool
    reviews: list = []


class HospitalServiceEntry(BaseModel):
    id: uuid.UUID
    service_id: uuid.UUID
    category_slug: str
    service_name: str
    price: float
    availability: bool
    wait_time_mins: int | None
    last_verified_at: datetime | None


class ServiceCategoryResponse(BaseModel):
    name: str
    slug: str
    duration_min: int
    duration_max: int
    is_active: bool


class HospitalCompareEntry(BaseModel):
    hospital_id: uuid.UUID
    hospital_name: str
    hospital_slug: str
    service_slug: str
    price: float | None
    availability: bool
    distance_km: float | None

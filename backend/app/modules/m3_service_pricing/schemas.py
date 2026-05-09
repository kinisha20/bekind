"""M3 — Service & Pricing Catalog: Pydantic schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

ServiceCategory = Literal["imaging", "lab", "procedure", "consultation", "emergency"]
NotifyVia = Literal["sms", "push"]
FlagReason = Literal["price_wrong", "service_unavailable", "other"]


# ── Request schemas ────────────────────────────────────────────────────────────

class ServiceCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=240)
    slug: str = Field(..., min_length=2, max_length=260, pattern=r"^[a-z0-9\-]+$")
    category: ServiceCategory
    description: str | None = None
    icon_url: str | None = Field(None, max_length=512)


class PricingUpsertRequest(BaseModel):
    price_min: float = Field(..., gt=0)
    price_max: float | None = Field(None, gt=0)
    availability: bool = True
    wait_time_mins: int | None = Field(None, ge=0, le=1440)

    @model_validator(mode="after")
    def max_gte_min(self) -> "PricingUpsertRequest":
        if self.price_max is not None and self.price_max < self.price_min:
            raise ValueError("price_max must be >= price_min")
        return self


class PriceAlertCreateRequest(BaseModel):
    hospital_id: uuid.UUID | None = None
    service_id: uuid.UUID
    threshold_price: float = Field(..., gt=0)
    notify_via: list[NotifyVia] = Field(default_factory=lambda: ["sms"])


class PriceFlagRequest(BaseModel):
    reason: FlagReason
    notes: str | None = Field(None, max_length=500)


# ── Response schemas ───────────────────────────────────────────────────────────

class ServiceResponse(BaseModel):
    id: uuid.UUID
    slug: str
    name: str
    category: ServiceCategory
    description: str | None
    icon_url: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class PricingEntryResponse(BaseModel):
    service_id: uuid.UUID
    service_name: str
    service_slug: str
    category: str
    price_min: float
    price_max: float | None
    currency: str
    wait_time_mins: int | None
    availability: bool
    last_verified_at: datetime | None
    is_stale: bool  # True if last_verified_at > 30 days ago


class PriceCompareEntry(BaseModel):
    hospital_id: uuid.UUID
    hospital_name: str
    hospital_slug: str
    price_min: float
    price_max: float | None
    currency: str
    distance_km: float | None
    last_verified_at: datetime | None
    is_stale: bool


class PriceHistoryEntry(BaseModel):
    price_min: float
    price_max: float | None
    recorded_at: datetime


class PriceAlertResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    hospital_id: uuid.UUID | None
    service_id: uuid.UUID
    threshold_price: float
    notify_via: list[str]
    is_active: bool
    triggered_at: datetime | None
    created_at: datetime

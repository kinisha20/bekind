"""M2 — Hospital Registry: business-logic service layer."""
from __future__ import annotations

import math
import re
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session

from app.db.models import (
    Doctor, Hospital, HospitalAdmin, HospitalService, HospitalType,
    Booking, Service, Review,
)
from app.db.session import get_session_factory



# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _slugify(name: str) -> str:
    slug = name.lower().strip()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"[\s]+", "-", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug[:250]


def _unique_slug(db: Any, base: str) -> str:
    """Generate a unique slug, appending -N if collisions exist."""
    candidate = base
    n = 1
    while True:
        existing = db.execute(
            select(Hospital).where(Hospital.slug == candidate)
        ).scalar_one_or_none()
        if existing is None:
            return candidate
        candidate = f"{base}-{n}"
        n += 1


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _verification_status(h: Hospital) -> str:
    if not h.is_active:
        return "suspended"
    if h.is_verified:
        return "verified"
    return "unverified"


def _hospital_to_summary(h: Hospital, *, lat: float | None = None, lng: float | None = None) -> dict:
    d = {
        "id": str(h.id),
        "slug": h.slug,
        "name": h.name,
        "area": h.area,
        "city": h.city,
        "lat": h.lat,
        "lng": h.lng,
        "hospital_type": h.hospital_type.value if hasattr(h.hospital_type, "value") else h.hospital_type,
        "is_verified": h.is_verified,
        "emergency_available": h.emergency_available,
        "overall_rating": h.overall_rating,
        "total_reviews": h.total_reviews,
        "verification_status": _verification_status(h),
        "distance_km": None,
    }
    if lat is not None and lng is not None:
        d["distance_km"] = round(_haversine_km(lat, lng, h.lat, h.lng), 3)
    return d


def _hospital_to_detail(h: Hospital, *, lat: float | None = None, lng: float | None = None) -> dict:
    d = _hospital_to_summary(h, lat=lat, lng=lng)
    d.update(
        {
            "address": h.address,
            "phone": h.phone,
            "hospital_type": h.hospital_type.value if hasattr(h.hospital_type, "value") else h.hospital_type,
            "is_active": h.is_active,
            "created_at": h.created_at.isoformat() if h.created_at else None,
            "updated_at": h.updated_at.isoformat() if h.updated_at else None,
        }
    )
    return d


# ─────────────────────────────────────────────────────────────────────────────
# CRUD Operations
# ─────────────────────────────────────────────────────────────────────────────

def list_hospitals(
    *,
    area: str | None = None,
    city: str | None = None,
    hospital_type: str | None = None,
    service_slug: str | None = None,
    max_price: float | None = None,
    verified_only: bool = True,
    lat: float | None = None,
    lng: float | None = None,
    radius_km: float | None = None,
    page: int = 1,
    limit: int = 20,
    cursor: str | None = None,
) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_hospitals = db.execute(select(Hospital)).scalars().all()
        all_hs = db.execute(select(HospitalService)).scalars().all()
        all_svcs = db.execute(select(Service)).scalars().all()

    svc_by_slug = {s.slug: s for s in all_svcs}

    hospitals = [h for h in all_hospitals if h.is_active]
    if verified_only:
        hospitals = [h for h in hospitals if h.is_verified]
    if area:
        hospitals = [h for h in hospitals if h.area and area.lower() in h.area.lower()]
    if city:
        hospitals = [h for h in hospitals if h.city and city.lower() in h.city.lower()]
    if hospital_type:
        hospitals = [
            h for h in hospitals
            if (h.hospital_type.value if hasattr(h.hospital_type, "value") else h.hospital_type) == hospital_type
        ]
    if service_slug:
        target_svc = svc_by_slug.get(service_slug)
        if target_svc is None:
            hospitals = []
        else:
            # Only hospitals that offer this service
            offering_ids = {r.hospital_id for r in all_hs if r.service_id == target_svc.id}
            if max_price is not None:
                offering_ids = {
                    r.hospital_id for r in all_hs
                    if r.service_id == target_svc.id and r.price_min <= max_price
                }
            hospitals = [h for h in hospitals if h.id in offering_ids]
    elif max_price is not None:
        # max_price without service_slug — ignore silently
        pass

    results = [_hospital_to_summary(h, lat=lat, lng=lng) for h in hospitals]
    results.sort(key=lambda x: x["name"])

    if lat is not None and lng is not None:
        # sort by distance when coords given
        results.sort(key=lambda x: x["distance_km"] if x["distance_km"] is not None else 9999)
        if radius_km is not None:
            results = [r for r in results if r["distance_km"] is not None and r["distance_km"] <= radius_km]

    total = len(results)

    # Support both cursor-based and page-based pagination
    if cursor:
        try:
            cursor_idx = next(i for i, r in enumerate(results) if r["id"] == cursor)
            results = results[cursor_idx + 1:]
        except StopIteration:
            results = []
    elif page > 1:
        offset = (page - 1) * limit
        results = results[offset:]

    page_data = results[:limit]
    next_cursor = page_data[-1]["id"] if len(page_data) == limit and len(results) > limit else None

    return {
        "data": page_data,
        "next_cursor": next_cursor,
        "has_more": next_cursor is not None,
        "total": total,
        "page": page,
        "limit": limit,
    }


def get_hospital_by_slug(slug: str) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(select(Hospital).where(Hospital.slug == slug)).scalar_one_or_none()
        if h is None or not h.is_active:
            raise LookupError(f"Hospital '{slug}' not found.")
        return _hospital_to_detail(h)


def get_hospital_by_id(hospital_id: uuid.UUID) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")
        return _hospital_to_detail(h)


def create_hospital(*, data: dict, actor_id: uuid.UUID) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        base_slug = _slugify(data["name"])
        slug = _unique_slug(db, base_slug)
        h = Hospital(
            id=uuid.uuid4(),
            name=data["name"],
            slug=slug,
            lat=data["lat"],
            lng=data["lng"],
            area=data.get("area"),
            city=data.get("city"),
            address=data.get("address"),
            phone=data.get("phone"),
            emergency_available=data.get("emergency_available", False),
            hospital_type=data.get("hospital_type", "private"),
            is_verified=False,
            is_active=True,
            verification_status="unverified",
            overall_rating=0.0,
            total_reviews=0,
        )
        db.add(h)
        db.commit()
        db.refresh(h)
        return _hospital_to_detail(h)


def update_hospital(*, hospital_id: uuid.UUID, data: dict) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")
        for field in ("name", "area", "city", "lat", "lng", "emergency_available",
                       "hospital_type", "address", "phone"):
            if field in data and data[field] is not None:
                setattr(h, field, data[field])
        db.add(h)
        db.commit()
        db.refresh(h)
        return _hospital_to_detail(h)


def verify_hospital(*, hospital_id: uuid.UUID, new_status: str) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")
        if new_status == "verified":
            h.is_verified = True
            h.is_active = True
            h.verification_status = "verified"
        elif new_status == "suspended":
            h.is_verified = False
            h.is_active = False
            h.verification_status = "suspended"
        elif new_status == "pending_review":
            h.is_verified = False
            h.is_active = True
            h.verification_status = "pending_review"
        elif new_status == "unverified":
            h.is_verified = False
            h.is_active = True
            h.verification_status = "unverified"
        db.add(h)
        db.commit()
        db.refresh(h)
        return {
            "id": str(h.id),
            "is_verified": h.is_verified,
            "verification_status": _verification_status(h),
        }


def get_hospital_admins(*, hospital_id: uuid.UUID) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        links = db.execute(
            select(HospitalAdmin).where(HospitalAdmin.hospital_id == hospital_id)
        ).scalars().all()
        return [
            {
                "user_id": str(l.user_id),
                "email": None,  # Would join with users table in real impl
                "role": l.role,
                "accepted_at": l.accepted_at.isoformat() if l.accepted_at else None,
            }
            for l in links
        ]


def get_hospital_stats(*, hospital_id: uuid.UUID, from_date: str | None, to_date: str | None) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")

        all_bookings = db.execute(select(Booking)).scalars().all()
        booking_count = sum(1 for b in all_bookings if b.hospital_id == hospital_id)

        return {
            "total_bookings": booking_count,
            "avg_rating": h.overall_rating,
            "profile_views": 0,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Doctor management
# ─────────────────────────────────────────────────────────────────────────────

def _doctor_to_dict(d: Doctor) -> dict:
    return {
        "id": str(d.id),
        "hospital_id": str(d.hospital_id),
        "name": d.name,
        "specialization": d.specialization,
        "qualification": d.qualification,
        "experience_years": d.experience_years,
        "consultation_fee": d.consultation_fee,
        "rating": d.rating,
        "available_today": d.available_today,
        "reviews": [],
    }


def create_doctor(*, hospital_id: uuid.UUID, data: dict) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")
        doc = Doctor(
            id=uuid.uuid4(),
            hospital_id=hospital_id,
            name=data["name"],
            specialization=data["specialization"],
            qualification=data.get("qualification"),
            experience_years=data.get("experience_years", 0),
            consultation_fee=data["consultation_fee"],
            available_today=data.get("available_today", False),
            rating=0.0,
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        return _doctor_to_dict(doc)


def list_doctors(*, hospital_id: uuid.UUID, specialization: str | None = None) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")
        all_docs = db.execute(select(Doctor)).scalars().all()

    docs = [d for d in all_docs if d.hospital_id == hospital_id]
    if specialization:
        docs = [d for d in docs if d.specialization.lower() == specialization.lower()]
    return [_doctor_to_dict(d) for d in docs]


def list_all_doctors(*, specialization: str | None = None) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_docs = db.execute(select(Doctor)).scalars().all()

    docs = list(all_docs)
    if specialization:
        docs = [d for d in docs if d.specialization.lower() == specialization.lower()]
    return [_doctor_to_dict(d) for d in docs]


def get_doctor(*, doctor_id: uuid.UUID) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        doc = db.execute(select(Doctor).where(Doctor.id == doctor_id)).scalar_one_or_none()
        if doc is None:
            raise LookupError(f"Doctor '{doctor_id}' not found.")
        return _doctor_to_dict(doc)


# ─────────────────────────────────────────────────────────────────────────────
# Hospital services (by category slug — M2 API style)
# ─────────────────────────────────────────────────────────────────────────────

def _hs_entry(hs: HospitalService, svc: Service) -> dict:
    return {
        "id": str(hs.id),
        "service_id": str(hs.service_id),
        "category_slug": svc.slug,
        "service_name": svc.name,
        "price": hs.price_min,
        "availability": hs.availability,
        "wait_time_mins": hs.wait_time_mins,
        "last_verified_at": hs.last_verified_at.isoformat() if hs.last_verified_at else None,
    }


def add_hospital_service(*, hospital_id: uuid.UUID, data: dict) -> dict:
    """Add / upsert a service to a hospital by service category slug."""
    from datetime import timezone as _tz
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")

        all_svcs = db.execute(select(Service)).scalars().all()
        svc = next((s for s in all_svcs if s.slug == data["category_slug"]), None)
        if svc is None:
            raise LookupError(f"Service category '{data['category_slug']}' not found.")

        # Check duplicate
        all_hs = db.execute(select(HospitalService)).scalars().all()
        existing = next(
            (r for r in all_hs if r.hospital_id == hospital_id and r.service_id == svc.id),
            None,
        )
        if existing is not None:
            raise ConflictError(f"Service '{data['category_slug']}' already exists. Use PATCH to update.")

        now = datetime.now(_tz.utc)
        hs = HospitalService(
            id=uuid.uuid4(),
            hospital_id=hospital_id,
            service_id=svc.id,
            price_min=data["price"],
            price_max=data.get("price"),
            availability=data.get("availability", True),
            wait_time_mins=data.get("wait_time_mins"),
            currency="INR",
            last_verified_at=now,
        )
        db.add(hs)
        db.commit()
        db.refresh(hs)
        return _hs_entry(hs, svc)


class ConflictError(Exception):
    pass


def get_hospital_services_by_slug(*, hospital_id: uuid.UUID) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")
        all_hs = db.execute(select(HospitalService)).scalars().all()
        all_svcs = db.execute(select(Service)).scalars().all()

    svc_map = {s.id: s for s in all_svcs}
    rows = [r for r in all_hs if r.hospital_id == hospital_id]
    return [_hs_entry(r, svc_map[r.service_id]) for r in rows if r.service_id in svc_map]


def update_hospital_service(*, hospital_id: uuid.UUID, service_id: uuid.UUID, data: dict) -> dict:
    """Update price / availability; appends price_history if price changes."""
    from app.db.models import PriceHistory
    from datetime import timezone as _tz
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_hs = db.execute(select(HospitalService)).scalars().all()
        hs = next(
            (r for r in all_hs if r.hospital_id == hospital_id and r.service_id == service_id),
            None,
        )
        if hs is None:
            raise LookupError("Hospital service not found.")

        all_svcs = db.execute(select(Service)).scalars().all()
        svc = next((s for s in all_svcs if s.id == service_id), None)

        now = datetime.now(_tz.utc)
        if data.get("price") is not None:
            # Append price history (append-only rule)
            ph = PriceHistory(
                id=uuid.uuid4(),
                hospital_id=hospital_id,
                service_id=service_id,
                price_min=data["price"],
                recorded_at=now,
            )
            db.add(ph)
            hs.price_min = data["price"]
            hs.price_max = data["price"]
        if data.get("availability") is not None:
            hs.availability = data["availability"]
        if data.get("wait_time_mins") is not None:
            hs.wait_time_mins = data["wait_time_mins"]
        hs.last_verified_at = now
        db.add(hs)
        db.commit()
        db.refresh(hs)
        return _hs_entry(hs, svc) if svc else {"id": str(hs.id), "price": hs.price_min}


# ─────────────────────────────────────────────────────────────────────────────
# Hospital compare
# ─────────────────────────────────────────────────────────────────────────────

def compare_hospitals(
    *,
    hospital_ids: list[uuid.UUID],
    service_slug: str | None = None,
    lat: float | None = None,
    lng: float | None = None,
) -> list[dict]:
    if len(hospital_ids) < 2:
        raise ValueError("Minimum 2 hospitals required.")
    if len(hospital_ids) > 3:
        raise ValueError("Maximum 3 hospitals allowed.")

    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_hospitals = db.execute(select(Hospital)).scalars().all()
        all_hs = db.execute(select(HospitalService)).scalars().all()
        all_svcs = db.execute(select(Service)).scalars().all()

    h_map = {h.id: h for h in all_hospitals}
    svc_by_slug = {s.slug: s for s in all_svcs}

    for hid in hospital_ids:
        if hid not in h_map:
            raise LookupError(f"Hospital '{hid}' not found.")

    target_svc = svc_by_slug.get(service_slug) if service_slug else None

    results = []
    for hid in hospital_ids:
        h = h_map[hid]
        price = None
        availability = False

        if target_svc:
            hs = next(
                (r for r in all_hs if r.hospital_id == hid and r.service_id == target_svc.id),
                None,
            )
            if hs:
                price = hs.price_min
                availability = hs.availability

        distance_km = None
        if lat is not None and lng is not None:
            distance_km = round(_haversine_km(lat, lng, h.lat, h.lng), 3)

        results.append({
            "hospital_id": str(h.id),
            "hospital_name": h.name,
            "hospital_slug": h.slug,
            "service_slug": service_slug or "",
            "price": price,
            "availability": availability,
            "distance_km": distance_km,
        })

    return results


# ─────────────────────────────────────────────────────────────────────────────
# Service categories (static master list)
# ─────────────────────────────────────────────────────────────────────────────

_SERVICE_CATEGORIES = [
    {"name": "MRI Scan",       "slug": "mri-scan",      "duration_min": 30, "duration_max": 90,  "is_active": True},
    {"name": "CT Scan",        "slug": "ct-scan",       "duration_min": 15, "duration_max": 60,  "is_active": True},
    {"name": "X-Ray",          "slug": "x-ray",         "duration_min": 5,  "duration_max": 20,  "is_active": True},
    {"name": "Blood Test",     "slug": "blood-test",    "duration_min": 5,  "duration_max": 15,  "is_active": True},
    {"name": "Ultrasound",     "slug": "ultrasound",    "duration_min": 20, "duration_max": 45,  "is_active": True},
    {"name": "Endoscopy",      "slug": "endoscopy",     "duration_min": 30, "duration_max": 60,  "is_active": True},
    {"name": "ECG",            "slug": "ecg",           "duration_min": 10, "duration_max": 20,  "is_active": True},
    {"name": "Consultation",   "slug": "consultation",  "duration_min": 15, "duration_max": 30,  "is_active": True},
]



def list_service_categories() -> list[dict]:
    return [c for c in _SERVICE_CATEGORIES if c["is_active"]]


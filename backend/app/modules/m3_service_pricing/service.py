"""M3 — Service & Pricing Catalog: business-logic service layer."""
from __future__ import annotations

import math
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select, and_, func

from app.db.models import (
    Hospital,
    HospitalService,
    PriceHistory,
    PriceAlert,
    Service,
)
from app.db.session import get_session_factory


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

_STALE_DAYS = 30


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _is_stale(last_verified_at: datetime | None) -> bool:
    if last_verified_at is None:
        return True
    # Make offset-aware if naive
    if last_verified_at.tzinfo is None:
        last_verified_at = last_verified_at.replace(tzinfo=timezone.utc)
    return (_now_utc() - last_verified_at).days > _STALE_DAYS


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _service_to_dict(s: Service) -> dict:
    return {
        "id": str(s.id),
        "slug": s.slug,
        "name": s.name,
        "category": s.category,
        "description": s.description,
        "icon_url": s.icon_url,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


def _hs_to_pricing_entry(hs: HospitalService, service: Service) -> dict:
    return {
        "service_id": str(hs.service_id),
        "service_name": service.name,
        "service_slug": service.slug,
        "category": service.category,
        "price_min": hs.price_min,
        "price_max": hs.price_max,
        "currency": hs.currency,
        "wait_time_mins": hs.wait_time_mins,
        "availability": hs.availability,
        "last_verified_at": hs.last_verified_at.isoformat() if hs.last_verified_at else None,
        "is_stale": _is_stale(hs.last_verified_at),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Master service catalog (super_admin managed)
# ─────────────────────────────────────────────────────────────────────────────

def list_services(*, category: str | None = None, search: str | None = None) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_services = db.execute(select(Service)).scalars().all()

    services = list(all_services)
    if category:
        services = [s for s in services if s.category == category]
    if search:
        services = [s for s in services if search.lower() in s.name.lower()]
    services.sort(key=lambda s: s.name)
    return [_service_to_dict(s) for s in services]


def create_service(*, data: dict) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        # Uniqueness check on slug
        existing = db.execute(
            select(Service).where(Service.slug == data["slug"])
        ).scalar_one_or_none()
        if existing is not None:
            raise ValueError(f"Service slug '{data['slug']}' already exists.")
        s = Service(
            id=uuid.uuid4(),
            slug=data["slug"],
            name=data["name"],
            category=data["category"],
            description=data.get("description"),
            icon_url=data.get("icon_url"),
        )
        db.add(s)
        db.commit()
        db.refresh(s)
        return _service_to_dict(s)


def get_service_by_id(service_id: uuid.UUID) -> Service:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        s = db.execute(select(Service).where(Service.id == service_id)).scalar_one_or_none()
        if s is None:
            raise LookupError(f"Service '{service_id}' not found.")
        return s


# ─────────────────────────────────────────────────────────────────────────────
# Per-hospital pricing
# ─────────────────────────────────────────────────────────────────────────────

def list_hospital_pricing(*, hospital_id: uuid.UUID) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        h = db.execute(
            select(Hospital).where(Hospital.id == hospital_id)
        ).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")

        all_hs = db.execute(select(HospitalService)).scalars().all()
        all_svcs = db.execute(select(Service)).scalars().all()

    svc_map = {s.id: s for s in all_svcs}
    rows = [hs for hs in all_hs if hs.hospital_id == hospital_id]
    return [_hs_to_pricing_entry(hs, svc_map[hs.service_id])
            for hs in rows if hs.service_id in svc_map]


def upsert_hospital_pricing(
    *,
    hospital_id: uuid.UUID,
    service_id: uuid.UUID,
    data: dict,
) -> dict:
    """
    Upsert hospital_service price AND append to price_history.
    This is the core M3 business rule: price updates are append-only in history.
    """
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        # Validate hospital + service exist
        h = db.execute(select(Hospital).where(Hospital.id == hospital_id)).scalar_one_or_none()
        if h is None:
            raise LookupError(f"Hospital '{hospital_id}' not found.")
        svc = db.execute(select(Service).where(Service.id == service_id)).scalar_one_or_none()
        if svc is None:
            raise LookupError(f"Service '{service_id}' not found.")

        now = _now_utc()

        # Append price history BEFORE updating current record (business rule §5.M3)
        ph = PriceHistory(
            id=uuid.uuid4(),
            hospital_id=hospital_id,
            service_id=service_id,
            price_min=data["price_min"],
            price_max=data.get("price_max"),
            recorded_at=now,
        )
        db.add(ph)

        # Upsert hospital_services — look up via composite key directly in stub
        # (compound AND queries are not parsed by the in-memory stub)
        all_hs_rows = db.execute(select(HospitalService)).scalars().all()
        hs = next(
            (r for r in all_hs_rows
             if r.hospital_id == hospital_id and r.service_id == service_id),
            None,
        )

        if hs is None:
            hs = HospitalService(
                id=uuid.uuid4(),
                hospital_id=hospital_id,
                service_id=service_id,
                currency="INR",
            )

        hs.price_min = data["price_min"]
        hs.price_max = data.get("price_max")
        hs.availability = data.get("availability", True)
        hs.wait_time_mins = data.get("wait_time_mins")
        hs.last_verified_at = now

        db.add(hs)
        db.commit()
        db.refresh(hs)
        return _hs_to_pricing_entry(hs, svc)


def get_pricing_history(
    *,
    hospital_id: uuid.UUID,
    service_id: uuid.UUID,
    from_date: str | None = None,
    to_date: str | None = None,
) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_ph = db.execute(select(PriceHistory)).scalars().all()

    rows = [
        r for r in all_ph
        if r.hospital_id == hospital_id and r.service_id == service_id
    ]
    rows.sort(key=lambda r: r.recorded_at)
    return [
        {
            "price_min": r.price_min,
            "price_max": r.price_max,
            "recorded_at": r.recorded_at.isoformat(),
        }
        for r in rows
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Price comparison (most performance-sensitive endpoint)
# ─────────────────────────────────────────────────────────────────────────────

def compare_prices(
    *,
    service_id: uuid.UUID,
    lat: float | None = None,
    lng: float | None = None,
    radius_km: float = 10.0,
    max_price: float | None = None,
) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_hs = db.execute(select(HospitalService)).scalars().all()
        all_hospitals_raw = db.execute(select(Hospital)).scalars().all()

    hospitals_map = {h.id: h for h in all_hospitals_raw}

    results = []
    for hs in all_hs:
        if hs.service_id != service_id:
            continue
        if not hs.availability:
            continue
        h = hospitals_map.get(hs.hospital_id)
        if h is None or not h.is_verified or not h.is_active:
            continue

        distance_km = None
        if lat is not None and lng is not None:
            distance_km = round(_haversine_km(lat, lng, h.lat, h.lng), 3)
            if distance_km > radius_km:
                continue

        if max_price is not None and hs.price_min > max_price:
            continue

        results.append(
            {
                "hospital_id": str(h.id),
                "hospital_name": h.name,
                "hospital_slug": h.slug,
                "price_min": hs.price_min,
                "price_max": hs.price_max,
                "currency": hs.currency,
                "distance_km": distance_km,
                "last_verified_at": (
                    hs.last_verified_at.isoformat() if hs.last_verified_at else None
                ),
                "is_stale": _is_stale(hs.last_verified_at),
            }
        )

    results.sort(key=lambda x: x["price_min"])
    return results


# ─────────────────────────────────────────────────────────────────────────────
# Price alerts (patient-owned)
# ─────────────────────────────────────────────────────────────────────────────

def create_price_alert(*, user_id: uuid.UUID, data: dict) -> dict:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        alert = PriceAlert(
            id=uuid.uuid4(),
            user_id=user_id,
            hospital_id=data.get("hospital_id"),
            service_id=data["service_id"],
            threshold_price=data["threshold_price"],
            is_active=True,
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)
        return {
            "id": str(alert.id),
            "user_id": str(alert.user_id),
            "hospital_id": str(alert.hospital_id) if alert.hospital_id else None,
            "service_id": str(alert.service_id),
            "threshold_price": alert.threshold_price,
            "notify_via": data.get("notify_via", ["sms"]),
            "is_active": alert.is_active,
            "triggered_at": None,
            "created_at": alert.created_at.isoformat() if alert.created_at else _now_utc().isoformat(),
        }


def list_price_alerts(*, user_id: uuid.UUID) -> list[dict]:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        all_alerts = db.execute(select(PriceAlert)).scalars().all()

    alerts = [a for a in all_alerts if a.user_id == user_id and a.is_active]
    return [
        {
            "id": str(a.id),
            "user_id": str(a.user_id),
            "hospital_id": str(a.hospital_id) if a.hospital_id else None,
            "service_id": str(a.service_id),
            "threshold_price": a.threshold_price,
            "notify_via": ["sms"],
            "is_active": a.is_active,
            "triggered_at": a.triggered_at.isoformat() if a.triggered_at else None,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in alerts
    ]


def delete_price_alert(*, alert_id: uuid.UUID, user_id: uuid.UUID) -> None:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        alert = db.execute(
            select(PriceAlert).where(PriceAlert.id == alert_id)
        ).scalar_one_or_none()
        if alert is None:
            raise LookupError(f"Price alert '{alert_id}' not found.")
        if alert.user_id != user_id:
            raise PermissionError("Cannot delete another user's price alert.")
        alert.is_active = False
        db.add(alert)
        db.commit()



# ─────────────────────────────────────────────────────────────────────────────
# Price flag (patient-submitted report)
# ─────────────────────────────────────────────────────────────────────────────

def flag_price(
    *,
    hospital_id: uuid.UUID,
    service_id: uuid.UUID,
    user_id: uuid.UUID,
    reason: str,
    notes: str | None,
) -> dict:
    """
    Record a price flag.
    After 3 distinct users flag the same hospital+service within 7 days,
    auto-mark the HospitalService row as is_stale=True.
    """
    from app.db.models import PriceFlag, HospitalService
    from app.core.errors import ApiError, ApiException

    db = get_session_factory()()
    try:
        flag = PriceFlag(
            id=uuid.uuid4(),
            hospital_id=hospital_id,
            service_id=service_id,
            user_id=user_id,
            reason=reason,
            notes=notes,
        )
        db.add(flag)
        db.commit()

        # Count distinct flaggers in last 7 days
        cutoff = _now_utc() - timedelta(days=7)
        all_flags = db.execute(select(PriceFlag)).scalars().all()
        recent = [
            f for f in all_flags
            if f.hospital_id == hospital_id
            and f.service_id == service_id
            and (f.created_at or _now_utc()) >= cutoff
        ]
        distinct_users = {f.user_id for f in recent}
        if len(distinct_users) >= 3:
            key = (hospital_id, service_id)
            hs_rows = db.execute(select(HospitalService)).scalars().all()
            hs = next((r for r in hs_rows if r.hospital_id == hospital_id and r.service_id == service_id), None)
            if hs:
                hs.is_stale = True
                db.add(hs)
                db.commit()

        return {
            "flag_id": str(flag.id),
            "hospital_id": str(hospital_id),
            "service_id": str(service_id),
            "reason": reason,
            "message": "Under review",
        }
    finally:
        db.close()

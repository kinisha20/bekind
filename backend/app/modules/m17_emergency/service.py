"""M17 Emergency Finder — service layer."""
from __future__ import annotations
import datetime
import json
import math
import uuid
from datetime import timezone

from sqlalchemy import select

from app.db.models import Hospital
from app.db.session import get_session_factory

STALE_HOURS = 4
MAX_RADIUS_KM = 20.0
CACHE_TTL = 30  # seconds


def _now() -> datetime.datetime:
    return datetime.datetime.now(timezone.utc)


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dl / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _maps_url(lat: float, lng: float) -> str:
    return f"https://maps.google.com/?daddr={lat},{lng}&dirflg=d"


def _is_stale(ts: datetime.datetime | None) -> bool:
    if ts is None:
        return True
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return (_now() - ts).total_seconds() > STALE_HOURS * 3600


def _score(dist_km: float, rating: float, emergency: bool) -> float:
    """60% distance / 25% rating / 15% emergency flag."""
    max_d = 10.0
    d = max(0.0, 1.0 - dist_km / max_d) if dist_km <= max_d else 0.0
    r = max(0.0, (rating - 1.0) / 4.0) if rating else 0.0
    e = 1.0 if emergency else 0.0
    return round(0.60 * d + 0.25 * r + 0.15 * e, 4)


def _hospital_doc(h: Hospital, dist_km: float) -> dict:
    return {
        "id":                   str(h.id),
        "name":                 h.name,
        "address":              h.address,
        "lat":                  h.lat,
        "lng":                  h.lng,
        "distance_km":          round(dist_km, 2),
        "overall_rating":       getattr(h, "overall_rating", None),
        "emergency_phone":      getattr(h, "phone", None),
        "emergency_available":  getattr(h, "emergency_available", False),
        "er_wait_time_mins":    getattr(h, "er_wait_time_mins", None),
        "er_wait_stale":        _is_stale(getattr(h, "er_status_updated_at", None)),
        "route_url":            _maps_url(h.lat, h.lng),
        "score":                _score(
            dist_km,
            getattr(h, "overall_rating", 0.0) or 0.0,
            getattr(h, "emergency_available", False),
        ),
    }


def get_nearby_emergency(lat: float, lng: float, radius_km: float) -> dict:
    """No-auth GPS proximity search."""
    radius_km = min(radius_km, MAX_RADIUS_KM)
    db = get_session_factory()()
    try:
        hospitals = db.execute(select(Hospital)).scalars().all()
        results = []
        for h in hospitals:
            if not getattr(h, "is_verified", False):
                continue
            if not getattr(h, "is_active", True):
                continue
            dist = _haversine_km(lat, lng, h.lat, h.lng)
            if dist > radius_km:
                continue
            results.append(_hospital_doc(h, dist))

        results.sort(key=lambda x: x["score"], reverse=True)
        return {
            "hospitals":    results,
            "total_found":  len(results),
            "radius_km":    radius_km,
            "generated_at": _now().isoformat(),
        }
    finally:
        db.close()


def get_emergency_card(hospital_id: uuid.UUID) -> dict:
    """Single hospital emergency card. No auth required."""
    from app.core.errors import ApiError, ApiException
    db = get_session_factory()()
    try:
        rows = db.execute(select(Hospital)).scalars().all()
        h = next((r for r in rows if r.id == hospital_id), None)
        if not h or not getattr(h, "is_verified", False):
            raise ApiException(
                status_code=404,
                error=ApiError(code="not_found", message="Hospital not found or unverified"),
            )
        return {
            "id":                   str(h.id),
            "name":                 h.name,
            "address":              h.address,
            "phone":                getattr(h, "phone", None),
            "emergency_available":  getattr(h, "emergency_available", False),
            "er_wait_time_mins":    getattr(h, "er_wait_time_mins", None),
            "er_wait_stale":        _is_stale(getattr(h, "er_status_updated_at", None)),
            "directions_url":       _maps_url(h.lat, h.lng),
            "overall_rating":       getattr(h, "overall_rating", None),
            "lat":                  h.lat,
            "lng":                  h.lng,
        }
    finally:
        db.close()


def update_emergency_status(
    hospital_id: uuid.UUID,
    actor_hospital_id: uuid.UUID | None,
    emergency_available: bool,
    er_wait_time_mins: int | None,
) -> dict:
    """Hospital admin updates their ER status."""
    from app.core.errors import ApiError, ApiException
    if actor_hospital_id and str(actor_hospital_id) != str(hospital_id):
        raise ApiException(
            status_code=403,
            error=ApiError(code="forbidden", message="Can only update your own hospital"),
        )
    db = get_session_factory()()
    try:
        rows = db.execute(select(Hospital)).scalars().all()
        h = next((r for r in rows if r.id == hospital_id), None)
        if not h:
            raise ApiException(
                status_code=404,
                error=ApiError(code="not_found", message="Hospital not found"),
            )
        h.emergency_available = emergency_available
        h.er_wait_time_mins = er_wait_time_mins
        h.er_status_updated_at = _now()
        db.add(h)
        db.commit()
        return {
            "hospital_id":          str(hospital_id),
            "emergency_available":  emergency_available,
            "er_wait_time_mins":    er_wait_time_mins,
            "updated_at":           h.er_status_updated_at.isoformat(),
        }
    finally:
        db.close()

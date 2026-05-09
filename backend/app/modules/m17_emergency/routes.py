"""M17 Emergency Finder — FastAPI routes.
All GET endpoints are PUBLIC (no auth required — spec: intentionally barrier-free).
"""
from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.core.response import success as success_resp
from app.db.models import User
from app.db.session import get_session_factory
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m17_emergency import service as svc

router = APIRouter(prefix="/emergency", tags=["emergency"])


def _get_db():
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


# ── Public endpoints ──────────────────────────────────────────────────────────

@router.get("/nearby")
def nearby_emergency(
    lat: float = Query(..., ge=-90.0, le=90.0),
    lng: float = Query(..., ge=-180.0, le=180.0),
    radius_km: float = Query(5.0, ge=0.1),
):
    """No auth required. Returns hospitals within radius sorted by score."""
    result = svc.get_nearby_emergency(lat=lat, lng=lng, radius_km=radius_km)
    return JSONResponse(success_resp(data=result))


@router.get("/hospitals/{hospital_id}")
def emergency_card(hospital_id: uuid.UUID):
    """No auth required. Returns single hospital emergency card."""
    result = svc.get_emergency_card(hospital_id=hospital_id)
    return JSONResponse(success_resp(data=result))


# ── Hospital admin endpoint ───────────────────────────────────────────────────

@router.patch("/hospitals/{hospital_id}/status")
def update_status(
    hospital_id: uuid.UUID,
    emergency_available: bool = Query(...),
    er_wait_time_mins: int | None = Query(None, ge=0, le=600),
    actor: User = Depends(get_current_user),
):
    """Hospital admin updates their own ER status."""
    # Determine actor's hospital from admin records (best-effort)
    from sqlalchemy import select
    from app.db.models import HospitalAdmin
    db = get_session_factory()()
    try:
        admins = db.execute(select(HospitalAdmin)).scalars().all()
        actor_admin = next((a for a in admins if a.user_id == actor.id), None)
        actor_hospital_id = actor_admin.hospital_id if actor_admin else None
    finally:
        db.close()

    result = svc.update_emergency_status(
        hospital_id=hospital_id,
        actor_hospital_id=actor_hospital_id,
        emergency_available=emergency_available,
        er_wait_time_mins=er_wait_time_mins,
    )
    return JSONResponse(success_resp(data=result))

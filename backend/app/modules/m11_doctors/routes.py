"""
M11 Doctor Profiles & Availability — Extension routes.

M2 (hospital_registry) already owns:
  GET  /v1/doctors                           → list all doctors
  GET  /v1/doctors/{doctor_id}               → get doctor profile
  GET  /v1/hospitals/{hospital_id}/doctors   → list hospital doctors
  POST /v1/hospitals/{hospital_id}/doctors   → create doctor

M11 adds the missing operations:
  PATCH  /v1/doctors/{doctor_id}             → update doctor
  DELETE /v1/doctors/{doctor_id}             → delete doctor
  GET    /v1/doctors/{doctor_id}/availability → upcoming available slots
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse

from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User, UserRole
from app.db.session import get_session_factory
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m11_doctors import service as svc

# NOTE: No prefix — routes are declared with full /doctors/... paths to mesh
# cleanly with the M2 router's existing /doctors routes.
router = APIRouter(tags=["doctors"])


def _get_db():
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


def _require_admin(actor: User) -> None:
    if actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(
            status_code=403,
            error=ApiError(code="forbidden", message="super_admin only"),
        )


# ── availability (public) ─────────────────────────────────────────────────────

@router.get("/doctors/{doctor_id}/availability")
def get_availability(
    doctor_id: uuid.UUID,
    days: int = Query(7, ge=1, le=30),
    db=Depends(_get_db),
) -> JSONResponse:
    result = svc.get_availability(db, doctor_id=doctor_id, days=days)
    return JSONResponse(success_resp(data=result))


# ── update & delete (admin only) ──────────────────────────────────────────────

@router.patch("/doctors/{doctor_id}")
def update_doctor(
    doctor_id: uuid.UUID,
    name: str | None = Query(None),
    specialization: str | None = Query(None),
    available_today: bool | None = Query(None),
    consultation_fee: float | None = Query(None),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    _require_admin(actor)
    data = {
        "name": name,
        "specialization": specialization,
        "available_today": available_today,
        "consultation_fee": consultation_fee,
    }
    result = svc.update_doctor(db, doctor_id=doctor_id, data=data)
    return JSONResponse(success_resp(data=result))


@router.delete("/doctors/{doctor_id}", status_code=status.HTTP_200_OK)
def delete_doctor(
    doctor_id: uuid.UUID,
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    _require_admin(actor)
    result = svc.delete_doctor(db, doctor_id=doctor_id)
    return JSONResponse(success_resp(data=result))

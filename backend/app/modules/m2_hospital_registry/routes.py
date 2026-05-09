"""M2 — Hospital Registry: FastAPI route handlers."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse

from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User, UserRole
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m2_hospital_registry.deps import require_super_admin, require_own_hospital_admin
from app.modules.m2_hospital_registry.schemas import (
    DoctorCreateRequest,
    EmergencyStatusRequest,
    HospitalCreateRequest,
    HospitalServiceAddRequest,
    HospitalServiceUpdateRequest,
    HospitalUpdateRequest,
    HospitalVerifyRequest,
)
from app.modules.m2_hospital_registry import service as svc

router = APIRouter()


# ─────────────────────────────────────────────────────────────────────────────
# Service categories (no auth)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/services/categories")
def list_service_categories() -> JSONResponse:
    cats = svc.list_service_categories()
    return JSONResponse(success_resp(data=cats))


# ─────────────────────────────────────────────────────────────────────────────
# Global doctor search
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/doctors")
def list_all_doctors(
    specialization: str | None = Query(None),
) -> JSONResponse:
    doctors = svc.list_all_doctors(specialization=specialization)
    return JSONResponse(success_resp(data=doctors))


@router.get("/doctors/{doctor_id}")
def get_doctor(doctor_id: uuid.UUID) -> JSONResponse:
    try:
        doc = svc.get_doctor(doctor_id=doctor_id)
        return JSONResponse(success_resp(data=doc))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="doctor_not_found", message=str(e)),
        )


# ─────────────────────────────────────────────────────────────────────────────
# Hospital compare — MUST be registered BEFORE /{slug_or_id}
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/hospitals/compare")
def compare_hospitals(
    ids: str = Query(..., description="Comma-separated list of 2–3 hospital UUIDs"),
    service: str | None = Query(None),
    lat: float | None = Query(None, ge=-90, le=90),
    lng: float | None = Query(None, ge=-180, le=180),
) -> JSONResponse:
    id_list_str = [i.strip() for i in ids.split(",") if i.strip()]
    if len(id_list_str) < 2:
        raise ApiException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error=ApiError(code="min_hospitals", message="Minimum 2 hospitals required."),
        )
    if len(id_list_str) > 3:
        raise ApiException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error=ApiError(code="max_hospitals", message="Maximum 3 hospitals allowed."),
        )
    try:
        hospital_ids = [uuid.UUID(i) for i in id_list_str]
    except ValueError:
        raise ApiException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error=ApiError(code="invalid_id", message="One or more hospital IDs are not valid UUIDs."),
        )
    try:
        result = svc.compare_hospitals(
            hospital_ids=hospital_ids,
            service_slug=service,
            lat=lat,
            lng=lng,
        )
        return JSONResponse(success_resp(data=result))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )
    except ValueError as e:
        raise ApiException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error=ApiError(code="validation_error", message=str(e)),
        )


# ─────────────────────────────────────────────────────────────────────────────
# Hospital list & create
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/hospitals")
def list_hospitals(
    lat: float | None = Query(None, ge=-90.0, le=90.0),
    lng: float | None = Query(None, ge=-180.0, le=180.0),
    radius: float | None = Query(None, ge=0.1, le=500.0),
    area: str | None = Query(None),
    city: str | None = Query(None),
    type: str | None = Query(None),
    service: str | None = Query(None),
    max_price: float | None = Query(None, gt=0),
    verified_only: bool = Query(True),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    cursor: str | None = Query(None),
) -> JSONResponse:
    # Validate type enum
    valid_types = {"government", "private", "clinic"}
    if type is not None and type not in valid_types:
        raise ApiException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error=ApiError(code="invalid_type", message=f"type must be one of {sorted(valid_types)}"),
        )
    result = svc.list_hospitals(
        lat=lat,
        lng=lng,
        radius_km=radius,
        area=area,
        city=city,
        hospital_type=type,
        service_slug=service,
        max_price=max_price,
        verified_only=verified_only,
        page=page,
        limit=limit,
        cursor=cursor,
    )
    return JSONResponse(success_resp(
        data=result["data"],
        pagination={
            "total": result["total"],
            "page": result["page"],
            "limit": result["limit"],
            "has_more": result["has_more"],
            "next_cursor": result["next_cursor"],
        },
    ))


@router.post("/hospitals", status_code=status.HTTP_201_CREATED)
def create_hospital(
    payload: HospitalCreateRequest,
    actor: User = Depends(require_super_admin),
) -> JSONResponse:
    try:
        result = svc.create_hospital(data=payload.model_dump(), actor_id=actor.id)
        return JSONResponse(success_resp(data=result), status_code=status.HTTP_201_CREATED)
    except ValueError as e:
        raise ApiException(
            status_code=status.HTTP_409_CONFLICT,
            error=ApiError(code="slug_conflict", message=str(e)),
        )


# ─────────────────────────────────────────────────────────────────────────────
# Hospital detail / update / verify
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/hospitals/{slug_or_id}")
def get_hospital(slug_or_id: str) -> JSONResponse:
    try:
        try:
            hid = uuid.UUID(slug_or_id)
            result = svc.get_hospital_by_id(hid)
        except ValueError:
            result = svc.get_hospital_by_slug(slug_or_id)
        return JSONResponse(success_resp(data=result))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )


@router.patch("/hospitals/{hospital_id}")
def update_hospital(
    hospital_id: uuid.UUID,
    payload: HospitalUpdateRequest,
    _actor: User = Depends(require_own_hospital_admin),
) -> JSONResponse:
    try:
        data = {k: v for k, v in payload.model_dump().items() if v is not None}
        result = svc.update_hospital(hospital_id=hospital_id, data=data)
        return JSONResponse(success_resp(data=result))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )


@router.patch("/hospitals/{hospital_id}/verify")
def verify_hospital(
    hospital_id: uuid.UUID,
    payload: HospitalVerifyRequest,
    _actor: User = Depends(require_super_admin),
) -> JSONResponse:
    try:
        result = svc.verify_hospital(hospital_id=hospital_id, new_status=payload.status)
        return JSONResponse(success_resp(data=result))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )


@router.patch("/hospitals/{hospital_id}/emergency-status")
def set_emergency_status(
    hospital_id: uuid.UUID,
    payload: EmergencyStatusRequest,
    _actor: User = Depends(require_own_hospital_admin),
) -> JSONResponse:
    try:
        data = {"emergency_available": payload.emergency_available}
        result = svc.update_hospital(hospital_id=hospital_id, data=data)
        return JSONResponse(success_resp(data=result))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )


@router.get("/hospitals/{hospital_id}/stats")
def get_hospital_stats(
    hospital_id: uuid.UUID,
    from_date: str | None = Query(None),
    to_date: str | None = Query(None),
    _actor: User = Depends(require_own_hospital_admin),
) -> JSONResponse:
    try:
        result = svc.get_hospital_stats(hospital_id=hospital_id, from_date=from_date, to_date=to_date)
        return JSONResponse(success_resp(data=result))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )


@router.get("/hospitals/{hospital_id}/admins")
def get_hospital_admins(
    hospital_id: uuid.UUID,
    _actor: User = Depends(require_own_hospital_admin),
) -> JSONResponse:
    admins = svc.get_hospital_admins(hospital_id=hospital_id)
    return JSONResponse(success_resp(data=admins))


# ─────────────────────────────────────────────────────────────────────────────
# Hospital services (M2 style — by category slug)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/hospitals/{hospital_id}/services")
def get_hospital_services(hospital_id: uuid.UUID) -> JSONResponse:
    try:
        result = svc.get_hospital_services_by_slug(hospital_id=hospital_id)
        return JSONResponse(success_resp(data=result))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )


@router.post("/hospitals/{hospital_id}/services", status_code=status.HTTP_201_CREATED)
def add_hospital_service(
    hospital_id: uuid.UUID,
    payload: HospitalServiceAddRequest,
    _actor: User = Depends(require_own_hospital_admin),
) -> JSONResponse:
    try:
        result = svc.add_hospital_service(hospital_id=hospital_id, data=payload.model_dump())
        return JSONResponse(success_resp(data=result), status_code=status.HTTP_201_CREATED)
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="not_found", message=str(e)),
        )
    except svc.ConflictError as e:
        raise ApiException(
            status_code=status.HTTP_409_CONFLICT,
            error=ApiError(code="service_exists", message=str(e)),
        )


@router.patch("/hospitals/{hospital_id}/services/{service_id}")
def update_hospital_service(
    hospital_id: uuid.UUID,
    service_id: uuid.UUID,
    payload: HospitalServiceUpdateRequest,
    _actor: User = Depends(require_own_hospital_admin),
) -> JSONResponse:
    try:
        data = {k: v for k, v in payload.model_dump().items() if v is not None}
        result = svc.update_hospital_service(
            hospital_id=hospital_id,
            service_id=service_id,
            data=data,
        )
        return JSONResponse(success_resp(data=result))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="not_found", message=str(e)),
        )


# ─────────────────────────────────────────────────────────────────────────────
# Hospital doctors
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/hospitals/{hospital_id}/doctors")
def list_hospital_doctors(
    hospital_id: uuid.UUID,
    specialization: str | None = Query(None),
) -> JSONResponse:
    try:
        doctors = svc.list_doctors(hospital_id=hospital_id, specialization=specialization)
        return JSONResponse(success_resp(data=doctors))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )


@router.post("/hospitals/{hospital_id}/doctors", status_code=status.HTTP_201_CREATED)
def add_doctor(
    hospital_id: uuid.UUID,
    payload: DoctorCreateRequest,
    _actor: User = Depends(require_own_hospital_admin),
) -> JSONResponse:
    try:
        result = svc.create_doctor(hospital_id=hospital_id, data=payload.model_dump())
        return JSONResponse(success_resp(data=result), status_code=status.HTTP_201_CREATED)
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )

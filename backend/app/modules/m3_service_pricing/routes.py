"""M3 — Service & Pricing Catalog: FastAPI route handlers."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse

from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User, UserRole
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m2_hospital_registry.deps import (
    require_super_admin,
    require_own_hospital_admin,
)
from app.modules.m3_service_pricing.schemas import (
    ServiceCreateRequest,
    PricingUpsertRequest,
    PriceAlertCreateRequest,
    PriceFlagRequest,
)
from app.modules.m3_service_pricing import service as svc

router = APIRouter()


# ─────────────────────────────────────────────────────────────────────────────
# Master service catalog
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/services")
def list_services(
    category: str | None = Query(
        None,
        pattern=r"^(imaging|lab|procedure|consultation|emergency)$",
    ),
    search: str | None = Query(None),
) -> JSONResponse:
    services = svc.list_services(category=category, search=search)
    return JSONResponse(success_resp(data=services))


@router.post("/services", status_code=status.HTTP_201_CREATED)
def create_service(
    payload: ServiceCreateRequest,
    _actor: User = Depends(require_super_admin),
) -> JSONResponse:
    try:
        result = svc.create_service(data=payload.model_dump())
        return JSONResponse(success_resp(data=result), status_code=status.HTTP_201_CREATED)
    except ValueError as e:
        raise ApiException(
            status_code=status.HTTP_409_CONFLICT,
            error=ApiError(code="service_slug_conflict", message=str(e)),
        )


# ─────────────────────────────────────────────────────────────────────────────
# Per-hospital pricing
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/hospitals/{hospital_id}/pricing")
def list_hospital_pricing(hospital_id: uuid.UUID) -> JSONResponse:
    try:
        pricing = svc.list_hospital_pricing(hospital_id=hospital_id)
        return JSONResponse(success_resp(data=pricing))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )


@router.put("/hospitals/{hospital_id}/pricing/{service_id}")
def upsert_pricing(
    hospital_id: uuid.UUID,
    service_id: uuid.UUID,
    payload: PricingUpsertRequest,
    actor: User = Depends(require_own_hospital_admin),
) -> JSONResponse:
    try:
        result = svc.upsert_hospital_pricing(
            hospital_id=hospital_id,
            service_id=service_id,
            data=payload.model_dump(),
        )
        return JSONResponse(success_resp(data=result))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="not_found", message=str(e)),
        )


@router.get("/hospitals/{hospital_id}/pricing/{service_id}/history")
def get_price_history(
    hospital_id: uuid.UUID,
    service_id: uuid.UUID,
    from_date: str | None = Query(None),
    to_date: str | None = Query(None),
) -> JSONResponse:
    history = svc.get_pricing_history(
        hospital_id=hospital_id,
        service_id=service_id,
        from_date=from_date,
        to_date=to_date,
    )
    return JSONResponse(success_resp(data=history))


# ─────────────────────────────────────────────────────────────────────────────
# Price comparison
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/pricing/compare")
def compare_prices(
    service_id: uuid.UUID = Query(...),
    lat: float | None = Query(None, ge=-90.0, le=90.0),
    lng: float | None = Query(None, ge=-180.0, le=180.0),
    radius_km: float = Query(10.0, ge=0.1, le=100.0),
    max_price: float | None = Query(None, gt=0),
) -> JSONResponse:
    results = svc.compare_prices(
        service_id=service_id,
        lat=lat,
        lng=lng,
        radius_km=radius_km,
        max_price=max_price,
    )
    return JSONResponse(success_resp(data=results))


# ─────────────────────────────────────────────────────────────────────────────
# Price alerts  (patient JWT required)
# ─────────────────────────────────────────────────────────────────────────────

def _require_patient(current: User = Depends(get_current_user)) -> User:
    """Any authenticated user can manage their own alerts."""
    return current


@router.post("/pricing/alerts", status_code=status.HTTP_201_CREATED)
def create_price_alert(
    payload: PriceAlertCreateRequest,
    current: User = Depends(_require_patient),
) -> JSONResponse:
    result = svc.create_price_alert(user_id=current.id, data=payload.model_dump())
    return JSONResponse(success_resp(data=result), status_code=status.HTTP_201_CREATED)


@router.get("/pricing/alerts")
def list_price_alerts(current: User = Depends(_require_patient)) -> JSONResponse:
    alerts = svc.list_price_alerts(user_id=current.id)
    return JSONResponse(success_resp(data=alerts))


@router.delete("/pricing/alerts/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_price_alert(
    alert_id: uuid.UUID,
    current: User = Depends(_require_patient),
):
    try:
        svc.delete_price_alert(alert_id=alert_id, user_id=current.id)
        from fastapi import Response
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="alert_not_found", message=str(e)),
        )
    except PermissionError as e:
        raise ApiException(
            status_code=status.HTTP_403_FORBIDDEN,
            error=ApiError(code="forbidden", message=str(e)),
        )


# ─────────────────────────────────────────────────────────────────────────────
# Price flag
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/pricing/{hospital_id}/{service_id}/flag", status_code=status.HTTP_201_CREATED)
def flag_price(
    hospital_id: uuid.UUID,
    service_id: uuid.UUID,
    payload: PriceFlagRequest,
    current: User = Depends(_require_patient),
) -> JSONResponse:
    result = svc.flag_price(
        hospital_id=hospital_id,
        service_id=service_id,
        user_id=current.id,
        reason=payload.reason,
        notes=payload.notes,
    )
    return JSONResponse(success_resp(data=result), status_code=status.HTTP_201_CREATED)

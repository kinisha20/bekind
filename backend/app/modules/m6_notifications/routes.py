"""M6 Notifications — FastAPI route handlers."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse

from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User, UserRole
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m6_notifications import service as svc

router = APIRouter()


def _admin_only(actor: User) -> None:
    if actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(
            status_code=403,
            error=ApiError(code="forbidden", message="super_admin only"),
        )


@router.get("/notifications/log")
def get_notification_log(
    limit: int = Query(50, ge=1, le=200),
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    _admin_only(actor)
    return JSONResponse(success_resp(data=svc.get_log(limit=limit)))


@router.post("/notifications/send/booking-confirmed", status_code=status.HTTP_202_ACCEPTED)
def send_booking_confirmed(
    payload: dict,
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    _admin_only(actor)
    result = svc.dispatch_booking_confirmed(
        booking_ref=payload["booking_ref"],
        phone=payload["phone"],
        email=payload.get("email"),
        patient_name=payload.get("patient_name", "Patient"),
        hospital_name=payload.get("hospital_name", "Hospital"),
        slot_date=payload.get("slot_date", ""),
        slot_time=payload.get("slot_time", ""),
        amount=float(payload.get("amount", 0)),
    )
    return JSONResponse(success_resp(data=result), status_code=202)


@router.post("/notifications/send/booking-cancelled", status_code=status.HTTP_202_ACCEPTED)
def send_booking_cancelled(
    payload: dict,
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    _admin_only(actor)
    result = svc.dispatch_booking_cancelled(
        booking_ref=payload["booking_ref"],
        phone=payload["phone"],
        email=payload.get("email"),
        patient_name=payload.get("patient_name", "Patient"),
        refund_amount=payload.get("refund_amount"),
    )
    return JSONResponse(success_resp(data=result), status_code=202)


@router.post("/notifications/send/payment-success", status_code=status.HTTP_202_ACCEPTED)
def send_payment_success(
    payload: dict,
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    _admin_only(actor)
    result = svc.dispatch_payment_success(
        booking_ref=payload["booking_ref"],
        phone=payload["phone"],
        email=payload.get("email"),
        patient_name=payload.get("patient_name", "Patient"),
        amount=float(payload.get("amount", 0)),
        invoice_number=payload.get("invoice_number", ""),
    )
    return JSONResponse(success_resp(data=result), status_code=202)


@router.delete("/notifications/log", status_code=status.HTTP_200_OK)
def clear_notification_log(
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    _admin_only(actor)
    svc.clear_log()
    return JSONResponse(success_resp(data={"cleared": True}))

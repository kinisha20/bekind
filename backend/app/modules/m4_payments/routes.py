"""M4 Payments — FastAPI route handlers."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m4_payments import service as svc
from app.modules.m4_payments.schemas import (
    PaymentInitiateRequest,
    PaymentVerifyRequest,
    RefundRequest,
)

router = APIRouter()


def _handle(exc: Exception) -> None:
    if isinstance(exc, svc.PaymentNotFoundError):
        raise ApiException(status_code=404, error=ApiError(code="not_found", message=str(exc)))
    if isinstance(exc, svc.PaymentForbiddenError):
        raise ApiException(status_code=403, error=ApiError(code="forbidden", message=str(exc)))
    if isinstance(exc, svc.PaymentConflictError):
        raise ApiException(status_code=409, error=ApiError(code="conflict", message=str(exc)))
    if isinstance(exc, svc.PaymentBusinessError):
        raise ApiException(status_code=400, error=ApiError(code="business_rule", message=str(exc)))
    raise exc


@router.post("/payments/initiate", status_code=status.HTTP_201_CREATED)
def initiate_payment(
    payload: PaymentInitiateRequest,
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    try:
        result = svc.initiate_payment(
            booking_id=uuid.UUID(payload.booking_id),
            user_id=actor.id,
        )
        return JSONResponse(success_resp(data=result), status_code=201)
    except Exception as e:
        _handle(e)


@router.post("/payments/verify")
def verify_payment(
    payload: PaymentVerifyRequest,
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    try:
        result = svc.verify_payment(
            payment_id=uuid.UUID(payload.payment_id),
            user_id=actor.id,
            razorpay_order_id=payload.razorpay_order_id,
            razorpay_payment_id=payload.razorpay_payment_id,
            razorpay_signature=payload.razorpay_signature,
        )
        return JSONResponse(success_resp(data=result))
    except Exception as e:
        _handle(e)


@router.get("/payments/{payment_id}")
def get_payment(
    payment_id: uuid.UUID,
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    try:
        result = svc.get_payment(payment_id=payment_id, user_id=actor.id)
        return JSONResponse(success_resp(data=result))
    except Exception as e:
        _handle(e)


@router.get("/payments")
def get_payment_by_booking(
    booking_id: uuid.UUID,
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    try:
        result = svc.get_payment_by_booking(
            booking_id=booking_id, user_id=actor.id
        )
        return JSONResponse(success_resp(data=result))
    except Exception as e:
        _handle(e)


@router.post("/payments/{payment_id}/refund")
def refund_payment(
    payment_id: uuid.UUID,
    _payload: RefundRequest = RefundRequest(),
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    try:
        result = svc.refund_payment(payment_id=payment_id, user_id=actor.id)
        return JSONResponse(success_resp(data=result))
    except Exception as e:
        _handle(e)


@router.get("/invoices/{booking_id}")
def get_invoice(
    booking_id: uuid.UUID,
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    try:
        result = svc.get_invoice(booking_id=booking_id, user_id=actor.id)
        return JSONResponse(success_resp(data=result))
    except Exception as e:
        _handle(e)

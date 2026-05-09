"""M5 Reviews — FastAPI route handlers."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse

from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User, UserRole
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m5_reviews import service as svc

router = APIRouter()


def _guard(exc: Exception) -> None:
    if isinstance(exc, svc.ReviewNotFoundError):
        raise ApiException(status_code=404, error=ApiError(code="not_found", message=str(exc)))
    if isinstance(exc, svc.ReviewForbiddenError):
        raise ApiException(status_code=403, error=ApiError(code="forbidden", message=str(exc)))
    if isinstance(exc, svc.ReviewConflictError):
        raise ApiException(status_code=409, error=ApiError(code="conflict", message=str(exc)))
    if isinstance(exc, svc.ReviewBusinessError):
        raise ApiException(status_code=400, error=ApiError(code="business_rule", message=str(exc)))
    raise exc


@router.post("/reviews", status_code=status.HTTP_201_CREATED)
def submit_review(
    payload: dict,
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    try:
        result = svc.submit_review(user_id=actor.id, data=payload)
        return JSONResponse(success_resp(data=result), status_code=201)
    except Exception as e:
        _guard(e)


@router.get("/hospitals/{hospital_id}/reviews")
def list_hospital_reviews(
    hospital_id: uuid.UUID,
    approved_only: bool = Query(True),
) -> JSONResponse:
    try:
        result = svc.list_hospital_reviews(
            hospital_id=hospital_id, approved_only=approved_only
        )
        return JSONResponse(success_resp(data=result))
    except Exception as e:
        _guard(e)


@router.get("/doctors/{doctor_id}/reviews")
def list_doctor_reviews(doctor_id: uuid.UUID) -> JSONResponse:
    try:
        result = svc.list_doctor_reviews(doctor_id=doctor_id)
        return JSONResponse(success_resp(data=result))
    except Exception as e:
        _guard(e)


@router.patch("/reviews/{review_id}/moderate")
def moderate_review(
    review_id: uuid.UUID,
    payload: dict,
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    if actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(
            status_code=403,
            error=ApiError(code="forbidden", message="super_admin only"),
        )
    try:
        result = svc.moderate_review(
            review_id=review_id,
            new_status=payload.get("status", ""),
        )
        return JSONResponse(success_resp(data=result))
    except Exception as e:
        _guard(e)


@router.delete("/reviews/{review_id}")
def delete_review(
    review_id: uuid.UUID,
    actor: User = Depends(get_current_user),
) -> JSONResponse:
    try:
        result = svc.delete_review(review_id=review_id, user_id=actor.id)
        return JSONResponse(success_resp(data=result))
    except Exception as e:
        _guard(e)

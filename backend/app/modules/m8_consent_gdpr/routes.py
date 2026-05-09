"""M8 Consent & GDPR — FastAPI route handlers."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Body, status
from fastapi.responses import JSONResponse

from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User, UserRole
from app.db.session import get_session_factory
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m8_consent_gdpr import service as svc

router = APIRouter(prefix="/consent", tags=["consent", "gdpr"])


def _get_db():
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


def _self_or_admin(actor: User, user_id: uuid.UUID) -> None:
    if actor.id != user_id and actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(
            status_code=403,
            error=ApiError(code="forbidden", message="Access denied"),
        )


# ── consent endpoints ─────────────────────────────────────────────────────────

@router.post("", status_code=status.HTTP_201_CREATED)
def record_consent(
    version: str = Body(..., embed=True),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    """Record consent for the current user."""
    result = svc.record_consent(db, user_id=actor.id, version=version)
    return JSONResponse(success_resp(data=result), status_code=201)


@router.get("/status")
def consent_status(
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    return JSONResponse(success_resp(data=svc.get_consent_status(db, user_id=actor.id)))


@router.get("/history")
def consent_history(
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    return JSONResponse(success_resp(data=svc.get_consent_history(db, user_id=actor.id)))


@router.get("/history/{user_id}")
def consent_history_admin(
    user_id: uuid.UUID,
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    """Admin: fetch consent history for any user."""
    if actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(
            status_code=403,
            error=ApiError(code="forbidden", message="super_admin only"),
        )
    return JSONResponse(success_resp(data=svc.get_consent_history(db, user_id=user_id)))


# ── GDPR right-to-erasure ─────────────────────────────────────────────────────

@router.delete("/erasure", status_code=status.HTTP_200_OK)
def request_erasure(
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    """GDPR erasure for the authenticated user's own data."""
    result = svc.request_erasure(db, user_id=actor.id)
    return JSONResponse(success_resp(data=result))


@router.delete("/erasure/{user_id}", status_code=status.HTTP_200_OK)
def request_erasure_admin(
    user_id: uuid.UUID,
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    """Admin: erase any user's data."""
    if actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(
            status_code=403,
            error=ApiError(code="forbidden", message="super_admin only"),
        )
    result = svc.request_erasure(db, user_id=user_id)
    return JSONResponse(success_resp(data=result))


# ── data portability ──────────────────────────────────────────────────────────

@router.get("/export")
def export_my_data(
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    """GDPR data portability — export everything we hold about the caller."""
    result = svc.export_user_data(db, user_id=actor.id)
    return JSONResponse(success_resp(data=result))


@router.get("/export/{user_id}")
def export_user_data_admin(
    user_id: uuid.UUID,
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    """Admin: export data for any user."""
    if actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(
            status_code=403,
            error=ApiError(code="forbidden", message="super_admin only"),
        )
    result = svc.export_user_data(db, user_id=user_id)
    return JSONResponse(success_resp(data=result))

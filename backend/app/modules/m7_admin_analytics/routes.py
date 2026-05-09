"""M7 Admin Analytics — FastAPI route handlers."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User, UserRole
from app.db.session import get_session_factory
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m7_admin_analytics import service as svc

router = APIRouter(prefix="/admin/analytics", tags=["admin", "analytics"])


def _require_admin(actor: User) -> None:
    if actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(
            status_code=403,
            error=ApiError(code="forbidden", message="super_admin only"),
        )


def _get_db():
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


@router.get("/overview")
def get_overview(
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    _require_admin(actor)
    return JSONResponse(success_resp(data=svc.platform_overview(db)))


@router.get("/booking-trends")
def get_booking_trends(
    days: int = Query(7, ge=1, le=90),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    _require_admin(actor)
    return JSONResponse(success_resp(data=svc.booking_trends(db, days=days)))


@router.get("/top-hospitals")
def get_top_hospitals(
    limit: int = Query(10, ge=1, le=50),
    by: str = Query("bookings", pattern="^(bookings|revenue)$"),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    _require_admin(actor)
    return JSONResponse(success_resp(data=svc.top_hospitals(db, limit=limit, by=by)))


@router.get("/revenue")
def get_revenue(
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    _require_admin(actor)
    return JSONResponse(success_resp(data=svc.revenue_breakdown(db)))


@router.get("/review-sentiment")
def get_review_sentiment(
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    _require_admin(actor)
    return JSONResponse(success_resp(data=svc.review_sentiment(db)))


@router.get("/user-growth")
def get_user_growth(
    days: int = Query(30, ge=1, le=365),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
) -> JSONResponse:
    _require_admin(actor)
    return JSONResponse(success_resp(data=svc.user_growth(db, days=days)))

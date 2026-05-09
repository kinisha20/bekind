from __future__ import annotations

import os
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import select

from app.core.errors import ApiError, ApiException, format_api_error
from app.core.response import success as success_resp
from app.core.settings import get_settings
from app.core.phone import validate_phone
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m1_identity_auth.schemas import (
    LogoutRequest,
    OtpSendRequest,
    OtpSendResponse,
    OtpVerifyRequest,
    OtpVerifyResponse,
    RefreshRequest,
    UsersMePatchRequest,
    UsersMeResponse,
)
from app.modules.m1_identity_auth import service as svc
from app.core.redis_client import get_redis
from app.db.session import get_session_factory
from app.db.models import User, UserRole, RefreshToken
from app.core.rate_limit import RateLimitConfig, RateLimitError, rate_limit_dependency, request_ip

router = APIRouter()

auth_rate_limit_dep = rate_limit_dependency(
    RateLimitConfig(limit=10, window_seconds=15 * 60, key_prefix="auth"),
    key_func=request_ip,
)


def _deliver_otp(*, phone: str, otp: str) -> None:
    s = get_settings()
    mode = (s.otp_delivery_mode or "console").lower()

    if mode == "twilio" and s.twilio_enabled:
        from twilio.rest import Client

        client = Client(s.twilio_account_sid, s.twilio_auth_token)
        client.messages.create(
            body=f"Your BeKind OTP is {otp}. It expires in {s.otp_ttl_seconds} seconds.",
            to=f"+91{phone}",
            from_=s.twilio_from_number,
        )
        return

    # Console mode for local dev (OTP is still generated and stored server-side).
    # In production, set OTP_DELIVERY_MODE=twilio with TWILIO_ENABLED=true.
    print(f"[OTP][{phone}] {otp}")


@router.post("/otp/send")
def otp_send(req: OtpSendRequest, _=Depends(auth_rate_limit_dep)) -> JSONResponse:
    try:
        out = svc.send_otp(phone=req.phone)
        _deliver_otp(phone=out["phone"], otp=out["otp"])
        s = get_settings()
        return JSONResponse(
            success_resp(data={"expires_in": s.otp_ttl_seconds}, message="", pagination={})
        )
    except ValueError as e:
        raise ApiException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            error=ApiError(code="otp_send_blocked", message=str(e)),
        )


@router.post("/otp/verify")
def otp_verify(req: OtpVerifyRequest, _=Depends(auth_rate_limit_dep)) -> JSONResponse:
    try:
        out = svc.verify_otp(phone=req.phone, otp=req.otp)
        # contract: { access_token, refresh_token, user:{id,phone,role} }
        return JSONResponse(
            success_resp(data=out, message="", pagination={})
        )
    except ValueError as e:
        raise ApiException(
            status_code=status.HTTP_400_BAD_REQUEST,
            error=ApiError(code="otp_verify_failed", message=str(e)),
        )


@router.post("/refresh")
def refresh(req: RefreshRequest, _=Depends(auth_rate_limit_dep)) -> JSONResponse:
    try:
        out = svc.refresh_access_token(refresh_token=req.refresh_token)
        return JSONResponse(success_resp(data=out, message="", pagination={}))
    except Exception:
        raise ApiException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            error=ApiError(code="refresh_failed", message="Invalid refresh token."),
        )


@router.post("/logout")
def logout(req: LogoutRequest, _=Depends(auth_rate_limit_dep)) -> JSONResponse:
    ok = svc.logout(refresh_token=req.refresh_token)
    return JSONResponse(success_resp(data={"success": ok}, message="", pagination={}))


@router.get("/users/me")
def users_me(current: User = Depends(get_current_user)) -> JSONResponse:
    me = UsersMeResponse(
        id=current.id,
        phone=current.phone,
        email=current.email,
        name=current.name,
        role=current.role.value,
        created_at=current.created_at,
    )
    return JSONResponse(success_resp(data=me.model_dump(mode="json"), message="", pagination={}))


@router.patch("/users/me")
def users_me_patch(
    payload: UsersMePatchRequest,
    current: User = Depends(get_current_user),
) -> JSONResponse:
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        user = db.execute(select(User).where(User.id == current.id)).scalar_one()
        if payload.name is not None:
            user.name = payload.name.strip()
        if payload.email is not None:
            user.email = payload.email
        db.add(user)
        db.commit()
        db.refresh(user)

        me = UsersMeResponse(
            id=user.id,
            phone=user.phone,
            email=user.email,
            name=user.name,
            role=user.role.value,
            created_at=user.created_at,
        )
        return JSONResponse(success_resp(data=me.model_dump(mode="json"), message="", pagination={}))


@router.delete("/users/me", status_code=status.HTTP_204_NO_CONTENT)
def users_me_delete(
    current: User = Depends(get_current_user),
) -> Response:
    # DPDP: enqueue anonymization async job. This endpoint itself is fast.
    from app.core.celery_app import celery_app
    celery_app.send_task("anonymize_deleted_user", args=[str(current.id)])
    return Response(status_code=status.HTTP_204_NO_CONTENT)


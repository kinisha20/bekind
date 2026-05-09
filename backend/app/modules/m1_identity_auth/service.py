from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import Depends
from sqlalchemy import select

from app.core.jwt import create_access_token, create_refresh_token, hash_refresh_token, decode_refresh_token
from app.core.phone import validate_phone
from app.core.redis_client import get_redis
from app.db.session import get_session_factory
from app.db.models import RefreshToken, User, UserRole
from app.core.settings import get_settings


class OtpKeys:
    @staticmethod
    def otp_key(phone: str) -> str:
        return f"otp:{phone}"

    @staticmethod
    def lockout_key(phone: str) -> str:
        return f"otp:lockout:{phone}"

    @staticmethod
    def attempts_key(phone: str) -> str:
        return f"otp:attempts:{phone}"


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _redis_lockout_is_active(phone: str) -> bool:
    r = get_redis()
    return r.get(OtpKeys.lockout_key(phone)) is not None


def send_otp(*, phone: str) -> dict:
    s = get_settings()
    phone = validate_phone(phone)

    r = get_redis()
    if _redis_lockout_is_active(phone):
        # Keep response shape consistent. Caller can show "try later".
        # We treat lockout as a conflict with OTP workflow.
        raise ValueError("OTP locked for this phone number; try again later.")

    otp = f"{secrets.randbelow(1_000_000):06d}"
    r.set(OtpKeys.otp_key(phone), otp, ttl_seconds=s.otp_ttl_seconds)
    # Reset attempts when a new OTP is sent.
    try:
        r.delete(OtpKeys.attempts_key(phone))
    except Exception:
        pass
    # Delivery is handled by the route/service layer (Twilio/console).
    return {"phone": phone, "otp": otp}


def verify_otp(*, phone: str, otp: str) -> dict:
    s = get_settings()
    phone = validate_phone(phone)
    otp = otp.strip()

    r = get_redis()
    if _redis_lockout_is_active(phone):
        raise ValueError("OTP locked for this phone number; try again later.")

    stored = r.get(OtpKeys.otp_key(phone))
    if stored is None:
        raise ValueError("OTP expired or not found.")

    if stored != otp:
        attempts = r.incr(OtpKeys.attempts_key(phone), 1, ttl_seconds=s.otp_lockout_seconds)
        if attempts >= s.otp_lockout_after:
            r.set(OtpKeys.lockout_key(phone), "1", ttl_seconds=s.otp_lockout_seconds)
        raise ValueError("Invalid OTP.")

    # Success: clear OTP and lockout state.
    r.delete(OtpKeys.otp_key(phone))
    r.delete(OtpKeys.attempts_key(phone))
    r.delete(OtpKeys.lockout_key(phone))

    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        user = db.execute(select(User).where(User.phone == phone)).scalar_one_or_none()
        if user is None:
            user = User(phone=phone, role=UserRole.PATIENT)
            db.add(user)
            db.commit()
            db.refresh(user)

        access_token = create_access_token(user_id=user.id, role=user.role.value)
        refresh_token, jti = create_refresh_token(user_id=user.id)
        token_hash = hash_refresh_token(refresh_token)

        expires_at = _now_utc() + timedelta(days=s.refresh_token_expire_days)
        rt = RefreshToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
            revoked_at=None,
            last_used_at=None,
        )
        db.add(rt)
        db.commit()
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "user": {
                "id": str(user.id),
                "phone": user.phone,
                "role": user.role.value,
            },
        }


def refresh_access_token(*, refresh_token: str) -> dict:
    SessionLocal = get_session_factory()
    s = get_settings()
    payload = decode_refresh_token(refresh_token)
    if payload.get("type") != "refresh":
        raise ValueError("Invalid refresh token type.")

    user_id = UUID(payload["sub"])
    token_hash = hash_refresh_token(refresh_token)
    with SessionLocal() as db:
        rt = (
            db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
            .scalar_one_or_none()
        )
        if rt is None or rt.revoked_at is not None or rt.expires_at <= _now_utc():
            raise ValueError("Refresh token revoked or expired.")

        rt.revoked_at = _now_utc()
        db.add(rt)

        access_token = create_access_token(user_id=user_id, role=UserRole.PATIENT.value)
        # Role is fetched after user lookup for correctness.
        user = db.execute(select(User).where(User.id == user_id)).scalar_one()
        access_token = create_access_token(user_id=user.id, role=user.role.value)

        new_refresh_token, _jti2 = create_refresh_token(user_id=user.id)
        new_hash = hash_refresh_token(new_refresh_token)
        expires_at = _now_utc() + timedelta(days=s.refresh_token_expire_days)
        db.add(
            RefreshToken(
                user_id=user.id,
                token_hash=new_hash,
                expires_at=expires_at,
            )
        )
        db.commit()
        return {
            "access_token": access_token,
            "refresh_token": new_refresh_token,
            "user": {"id": str(user.id), "phone": user.phone, "role": user.role.value},
        }


def logout(*, refresh_token: str) -> bool:
    SessionLocal = get_session_factory()
    token_hash = hash_refresh_token(refresh_token)
    with SessionLocal() as db:
        rt = (
            db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
            .scalar_one_or_none()
        )
        if rt is None or rt.revoked_at is not None:
            return True
        rt.revoked_at = _now_utc()
        db.add(rt)
        db.commit()
        return True


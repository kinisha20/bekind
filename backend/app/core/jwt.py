from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt

from app.core.settings import Settings, get_settings


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def hash_refresh_token(token: str) -> str:
    # Store only hashes to reduce blast radius if DB is compromised.
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(*, user_id: UUID, role: str) -> str:
    s: Settings = get_settings()
    exp = _now_utc() + timedelta(minutes=s.access_token_expire_minutes)
    payload = {
        "iss": s.jwt_issuer,
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "exp": exp,
        "iat": _now_utc(),
    }
    return jwt.encode(payload, s.jwt_secret, algorithm="HS256")


def create_refresh_token(*, user_id: UUID) -> tuple[str, UUID]:
    s: Settings = get_settings()
    jti = uuid4()
    exp = _now_utc() + timedelta(days=s.refresh_token_expire_days)
    payload = {
        "iss": s.jwt_issuer,
        "sub": str(user_id),
        "role": "refresh",
        "type": "refresh",
        "jti": str(jti),
        "exp": exp,
        "iat": _now_utc(),
    }
    token = jwt.encode(payload, s.jwt_refresh_secret, algorithm="HS256")
    return token, jti


def decode_access_token(token: str) -> dict:
    s = get_settings()
    return jwt.decode(
        token,
        s.jwt_secret,
        algorithms=["HS256"],
        issuer=s.jwt_issuer,
        options={"require": ["exp", "sub", "role", "type"]},
    )


def decode_refresh_token(token: str) -> dict:
    s = get_settings()
    return jwt.decode(
        token,
        s.jwt_refresh_secret,
        algorithms=["HS256"],
        issuer=s.jwt_issuer,
        options={"require": ["exp", "sub", "jti", "type"]},
    )


from __future__ import annotations

import time
import uuid
from dataclasses import dataclass

import pytest

from app.core import settings as settings_mod
from app.core.jwt import decode_access_token
from app.core.phone import validate_phone
from app.modules.m1_identity_auth import service as svc


class InMemoryRedis:
    def __init__(self) -> None:
        self._store: dict[str, tuple[str, float | None]] = {}

    def _now(self) -> float:
        return time.time()

    def get(self, key: str) -> str | None:
        v = self._store.get(key)
        if v is None:
            return None
        value, expires_at = v
        if expires_at is not None and expires_at <= self._now():
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        expires_at = self._now() + ttl_seconds if ttl_seconds is not None else None
        self._store[key] = (value, expires_at)

    def delete(self, key: str) -> None:
        self._store.pop(key, None)

    def incr(self, key: str, amount: int = 1, ttl_seconds: int | None = None) -> int:
        cur = self.get(key)
        if cur is None:
            new_val = amount
        else:
            new_val = int(cur) + amount
        self.set(key, str(new_val), ttl_seconds=ttl_seconds or 0)  # ttl_seconds=0 -> immediate expiry not desired
        # If ttl_seconds is None, keep old expiry. For our tests, we always pass ttl_seconds.
        return new_val


class SessionStub:
    """
    Minimal SQLAlchemy session stub for OTP success path.
    Only implements operations used by `svc.verify_otp`.
    """

    def __init__(self) -> None:
        self._users_by_phone: dict[str, object] = {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, _stmt):
        class Result:
            def __init__(self, outer):
                self.outer = outer

            def scalar_one_or_none(self):
                # For our tests we always simulate "user does not exist yet".
                return None

        return Result(self)

    def add(self, obj):
        if getattr(obj, "id", None) is None:
            obj.id = uuid.uuid4()

    def commit(self):
        return None

    def refresh(self, obj):
        if getattr(obj, "id", None) is None:
            obj.id = uuid.uuid4()


def _reset_settings_cache(monkeypatch):
    settings_mod.get_settings.cache_clear()

    # Required for settings validation.
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@localhost:5432/db")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("ELASTICSEARCH_URL", "http://localhost:9200")
    monkeypatch.setenv("JWT_SECRET", "test_access_secret_change_me_1234567890")
    monkeypatch.setenv("JWT_REFRESH_SECRET", "test_refresh_secret_change_me_1234567890")
    monkeypatch.setenv("OTP_TTL_SECONDS", "60")
    monkeypatch.setenv("OTP_LOCKOUT_AFTER", "3")
    monkeypatch.setenv("OTP_LOCKOUT_SECONDS", "600")
    monkeypatch.setenv("OTP_DELIVERY_MODE", "console")
    monkeypatch.setenv("TWILIO_ENABLED", "false")
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:3000")
    monkeypatch.setenv("LOG_LEVEL", "INFO")


def test_validate_phone():
    assert validate_phone("+91 9876543210") == "9876543210"
    assert validate_phone("9876543210") == "9876543210"
    with pytest.raises(ValueError):
        validate_phone("123")


def test_otp_lockout_after_3_attempts(monkeypatch):
    _reset_settings_cache(monkeypatch)

    redis = InMemoryRedis()
    monkeypatch.setattr(svc, "get_redis", lambda: redis)

    phone = "9876543210"
    send_out = svc.send_otp(phone=phone)
    otp = send_out["otp"]

    # 3 wrong attempts -> lockout
    for _ in range(3):
        with pytest.raises(ValueError, match="Invalid OTP"):
            svc.verify_otp(phone=phone, otp="000000")

    # Even with correct OTP, lockout should apply.
    with pytest.raises(ValueError, match="OTP locked"):
        svc.verify_otp(phone=phone, otp=otp)


def test_otp_verify_success_issues_tokens(monkeypatch):
    _reset_settings_cache(monkeypatch)

    redis = InMemoryRedis()
    monkeypatch.setattr(svc, "get_redis", lambda: redis)

    monkeypatch.setattr(svc, "get_session_factory", lambda: SessionStub)

    phone = "9876543210"
    send_out = svc.send_otp(phone=phone)
    otp = send_out["otp"]

    out = svc.verify_otp(phone=phone, otp=otp)
    assert "access_token" in out
    assert "refresh_token" in out
    assert out["user"]["phone"] == phone
    assert out["user"]["role"] == "patient"

    # Validate access token can be decoded.
    payload = decode_access_token(out["access_token"])
    assert payload["type"] == "access"
    assert payload["role"] == "patient"


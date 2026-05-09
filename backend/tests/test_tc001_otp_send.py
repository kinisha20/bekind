"""
TC-001 – TC-016 | Module: Auth – OTP Send
POST /v1/auth/otp/send
"""
from __future__ import annotations
import pytest


# ── POSITIVE ──────────────────────────────────────────────────

def test_TC001_valid_10digit_phone(client):
    """TC-001 POSITIVE: Valid 10-digit Indian mobile number."""
    r = client.post("/v1/auth/otp/send", json={"phone": "9876543210"})
    assert r.status_code == 200
    body = r.json()
    assert body["data"]["expires_in"] == 60


def test_TC002_phone_with_plus91(client):
    """TC-002 POSITIVE: Phone with +91 country code prefix."""
    r = client.post("/v1/auth/otp/send", json={"phone": "+919876543210"})
    assert r.status_code == 200


def test_TC003_phone_with_91_no_plus(client):
    """TC-003 POSITIVE: Phone starting with 91 (no plus)."""
    r = client.post("/v1/auth/otp/send", json={"phone": "919876543210"})
    assert r.status_code == 200


# ── NEGATIVE ──────────────────────────────────────────────────

def test_TC004_empty_phone_field(client):
    """TC-004 NEGATIVE: Empty phone field → 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": ""})
    assert r.status_code == 422


def test_TC005_missing_phone_key(client):
    """TC-005 NEGATIVE: Missing phone key in payload → 422."""
    r = client.post("/v1/auth/otp/send", json={})
    assert r.status_code == 422


def test_TC006_phone_9_digits_too_short(client):
    """TC-006 NEGATIVE: 9-digit phone → 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": "987654321"})
    assert r.status_code == 422


def test_TC007_phone_11_digits_too_long(client):
    """TC-007 NEGATIVE: 11-digit phone → 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": "98765432101"})
    assert r.status_code == 422


def test_TC008_phone_with_letters(client):
    """TC-008 NEGATIVE: Phone with letters (alphanumeric) → 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": "98ABC43210"})
    assert r.status_code == 422


def test_TC009_phone_with_special_chars(client):
    """TC-009 NEGATIVE: Phone with special characters → 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": "98765-4321"})
    assert r.status_code == 422


def test_TC010_phone_starts_with_zero(client):
    """TC-010 NEGATIVE: Phone starting with 0 → 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": "0876543210"})
    assert r.status_code == 422


def test_TC011_phone_starts_with_1_us_format(client):
    """TC-011 NEGATIVE: Phone starting with 1 (US format) → 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": "1800202846"})
    assert r.status_code == 422


# ── EDGE ──────────────────────────────────────────────────────

def test_TC012_rate_limit_4th_request(client, fake_redis):
    """TC-012 EDGE: 4th OTP request within 10 min → 429."""
    phone = "9000000012"
    # Simulate lockout in fake_redis directly
    fake_redis.set(f"otp:lockout:{phone}", "1", ttl_seconds=600)
    r = client.post("/v1/auth/otp/send", json={"phone": phone})
    assert r.status_code == 429


def test_TC013_null_phone_value(client):
    """TC-013 EDGE: Null phone value → 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": None})
    assert r.status_code == 422


def test_TC014_phone_as_integer(client):
    """TC-014 EDGE: Phone as integer (type coercion) → 200 or 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": 9876543210})
    assert r.status_code in (200, 422)


# ── SECURITY ──────────────────────────────────────────────────

def test_TC015_sql_injection_in_phone(client):
    """TC-015 SECURITY: SQL injection in phone field → 422, no DB effect."""
    r = client.post("/v1/auth/otp/send", json={"phone": "'; DROP TABLE users;--"})
    assert r.status_code == 422


def test_TC016_xss_payload_in_phone(client):
    """TC-016 SECURITY: XSS payload in phone field → 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": "<script>alert(1)</script>"})
    assert r.status_code == 422

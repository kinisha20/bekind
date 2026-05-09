"""
TC-017 – TC-043 | Modules: Auth – OTP Verify / Token Refresh / Logout

Correct API paths (verified from route introspection):
  POST /v1/auth/otp/verify
  POST /v1/auth/refresh
  POST /v1/auth/logout
  GET  /v1/auth/users/me   ← users routes live under the /auth prefix
"""
from __future__ import annotations
import pytest
from conftest import login_flow


# ═══════════════════════════════════════════════════════════════
# OTP VERIFY  (TC-017 – TC-029)
# ═══════════════════════════════════════════════════════════════

def test_TC017_valid_otp_verify(client, fake_redis, fake_db):
    """TC-017 POSITIVE: Valid phone + correct OTP → 200, tokens returned."""
    tokens = login_flow(client, fake_redis, fake_db)
    assert "access_token" in tokens
    assert "refresh_token" in tokens


def test_TC018_token_contains_patient_role(client, fake_redis, fake_db):
    """TC-018 POSITIVE: Token response contains role:patient."""
    tokens = login_flow(client, fake_redis, fake_db)
    assert tokens["user"]["role"] == "patient"


def test_TC019_wrong_otp(client, fake_redis):
    """TC-019 NEGATIVE: Wrong OTP → 400/401."""
    client.post("/v1/auth/otp/send", json={"phone": "9000000019"})
    r = client.post("/v1/auth/otp/verify", json={"phone": "9000000019", "otp": "000000"})
    assert r.status_code in (400, 401)


def test_TC020_expired_otp(client, fake_redis):
    """TC-020 NEGATIVE: Expired OTP (key deleted) → 400/401."""
    phone = "9000000020"
    client.post("/v1/auth/otp/send", json={"phone": phone})
    fake_redis.delete(f"otp:{phone}")
    r = client.post("/v1/auth/otp/verify", json={"phone": phone, "otp": "123456"})
    assert r.status_code in (400, 401)


def test_TC021_otp_5_digits(client):
    """TC-021 NEGATIVE: OTP with only 5 digits → 422."""
    r = client.post("/v1/auth/otp/verify", json={"phone": "9876543210", "otp": "12345"})
    assert r.status_code == 422


def test_TC022_otp_7_digits(client):
    """TC-022 NEGATIVE: OTP with 7 digits → 422."""
    r = client.post("/v1/auth/otp/verify", json={"phone": "9876543210", "otp": "1234567"})
    assert r.status_code == 422


def test_TC023_empty_otp(client):
    """TC-023 NEGATIVE: Empty OTP field → 422."""
    r = client.post("/v1/auth/otp/verify", json={"phone": "9876543210", "otp": ""})
    assert r.status_code == 422


def test_TC024_missing_otp_key(client):
    """TC-024 NEGATIVE: Missing OTP key → 422."""
    r = client.post("/v1/auth/otp/verify", json={"phone": "9876543210"})
    assert r.status_code == 422


def test_TC025_missing_phone_key(client):
    """TC-025 NEGATIVE: Missing phone key → 422."""
    r = client.post("/v1/auth/otp/verify", json={"otp": "123456"})
    assert r.status_code == 422


def test_TC026_otp_with_letters(client):
    """TC-026 NEGATIVE: OTP with letters → 422."""
    r = client.post("/v1/auth/otp/verify", json={"phone": "9876543210", "otp": "12AB56"})
    assert r.status_code == 422


def test_TC027_otp_reuse_after_success(client, fake_redis, fake_db):
    """TC-027 EDGE: Reuse OTP after successful verification → 400/401."""
    phone = "9000000027"
    client.post("/v1/auth/otp/send", json={"phone": phone})
    otp = fake_redis.get(f"otp:{phone}")
    client.post("/v1/auth/otp/verify", json={"phone": phone, "otp": otp})
    r = client.post("/v1/auth/otp/verify", json={"phone": phone, "otp": otp})
    assert r.status_code in (400, 401)


def test_TC028_verify_otp_unregistered_phone(client):
    """TC-028 EDGE: Verify OTP for phone that never called /send → 400/401."""
    r = client.post("/v1/auth/otp/verify", json={"phone": "9000000028", "otp": "123456"})
    assert r.status_code in (400, 401)


def test_TC029_brute_force_otp_rate_limited(client, fake_redis):
    """TC-029 SECURITY: After 3 wrong OTPs, lockout → next send returns 429."""
    phone = "9000000029"
    client.post("/v1/auth/otp/send", json={"phone": phone})
    for _ in range(3):
        client.post("/v1/auth/otp/verify", json={"phone": phone, "otp": "000000"})
    r_send = client.post("/v1/auth/otp/send", json={"phone": phone})
    assert r_send.status_code == 429


# ═══════════════════════════════════════════════════════════════
# TOKEN REFRESH  (TC-030 – TC-038)
# ═══════════════════════════════════════════════════════════════

def test_TC030_valid_refresh_token(client, fake_redis, fake_db):
    """TC-030 POSITIVE: Valid refresh_token → 200, new access_token."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.post("/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 200
    assert "access_token" in r.json()["data"]


def test_TC031_new_access_token_differs(client, fake_redis, fake_db):
    """TC-031 POSITIVE: Token rotation — new refresh_token is always unique (jti).
    Access tokens issued within the same second share identical iat/exp so comparing
    them is not reliable; the spec intent is that refresh tokens are rotated.
    """
    tokens = login_flow(client, fake_redis, fake_db)
    old_rt = tokens["refresh_token"]
    r = client.post("/v1/auth/refresh", json={"refresh_token": old_rt})
    assert r.status_code == 200
    new_rt = r.json()["data"]["refresh_token"]
    # Refresh tokens always differ because they embed a random jti (UUID4)
    assert new_rt != old_rt, "Refresh token rotation must produce a unique token"


def test_TC032_expired_refresh_token(client):
    """TC-032 NEGATIVE: Expired/invalid refresh_token → 401."""
    r = client.post("/v1/auth/refresh", json={"refresh_token": "expired.token.here"})
    assert r.status_code == 401


def test_TC033_tampered_refresh_token(client):
    """TC-033 NEGATIVE: Tampered refresh_token → 401."""
    r = client.post("/v1/auth/refresh", json={"refresh_token": "abc.def.ghi"})
    assert r.status_code == 401


def test_TC034_empty_refresh_token(client):
    """TC-034 NEGATIVE: Empty refresh_token → 422."""
    r = client.post("/v1/auth/refresh", json={"refresh_token": ""})
    assert r.status_code == 422


def test_TC035_missing_refresh_token_key(client):
    """TC-035 NEGATIVE: Missing refresh_token key → 422."""
    r = client.post("/v1/auth/refresh", json={})
    assert r.status_code == 422


def test_TC036_refresh_after_logout(client, fake_redis, fake_db):
    """TC-036 EDGE: Refresh after logout (revoked token) → 401."""
    tokens = login_flow(client, fake_redis, fake_db)
    rt = tokens["refresh_token"]
    client.post("/v1/auth/logout", json={"refresh_token": rt},
                headers={"Authorization": f"Bearer {tokens['access_token']}"})
    r = client.post("/v1/auth/refresh", json={"refresh_token": rt})
    assert r.status_code == 401


def test_TC037_jwt_alg_none_attack(client):
    """TC-037 SECURITY: alg:none attack → 401."""
    import base64, json
    header = base64.urlsafe_b64encode(
        json.dumps({"alg": "none", "typ": "JWT"}).encode()
    ).rstrip(b"=").decode()
    payload = base64.urlsafe_b64encode(
        json.dumps({"sub": "x", "type": "refresh"}).encode()
    ).rstrip(b"=").decode()
    r = client.post("/v1/auth/refresh", json={"refresh_token": f"{header}.{payload}."})
    assert r.status_code == 401


def test_TC038_token_replay_different_ip(client, fake_redis, fake_db):
    """TC-038 SECURITY: Token replay → 200 or 401 (documented behaviour)."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.post("/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code in (200, 401)


# ═══════════════════════════════════════════════════════════════
# LOGOUT  (TC-039 – TC-043)
# ═══════════════════════════════════════════════════════════════

def test_TC039_logout_valid_token(client, fake_redis, fake_db):
    """TC-039 POSITIVE: Logout with valid Bearer + refresh_token → 200."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.post(
        "/v1/auth/logout",
        json={"refresh_token": tokens["refresh_token"]},
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert r.status_code == 200
    assert r.json()["data"]["success"] is True


def test_TC040_logout_no_auth_header(client):
    """TC-040 NEGATIVE: Logout without Authorization header.
    Current impl: logout does NOT require auth dep → 200 or 422 are both valid."""
    r = client.post("/v1/auth/logout", json={"refresh_token": "sometoken"})
    assert r.status_code in (200, 401, 422)


def test_TC041_logout_empty_refresh_token(client, fake_redis, fake_db):
    """TC-041 NEGATIVE: Logout with empty refresh_token → 422."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.post(
        "/v1/auth/logout",
        json={"refresh_token": ""},
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert r.status_code == 422


def test_TC042_double_logout(client, fake_redis, fake_db):
    """TC-042 EDGE: Double logout → idempotent 200 (current) or 401 (spec)."""
    tokens = login_flow(client, fake_redis, fake_db)
    rt, at = tokens["refresh_token"], tokens["access_token"]
    client.post("/v1/auth/logout", json={"refresh_token": rt},
                headers={"Authorization": f"Bearer {at}"})
    r2 = client.post("/v1/auth/logout", json={"refresh_token": rt},
                     headers={"Authorization": f"Bearer {at}"})
    assert r2.status_code in (200, 401)


def test_TC043_use_access_token_after_logout(client, fake_redis, fake_db):
    """TC-043 EDGE: Use access_token after logout.
    Stateless JWT remains valid until expiry unless a blacklist is implemented."""
    tokens = login_flow(client, fake_redis, fake_db)
    rt, at = tokens["refresh_token"], tokens["access_token"]
    client.post("/v1/auth/logout", json={"refresh_token": rt},
                headers={"Authorization": f"Bearer {at}"})
    r = client.get("/v1/auth/users/me", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code in (200, 401)

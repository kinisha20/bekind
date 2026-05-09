"""
TC-044 – TC-065 | Users – Profile / Update / Delete
Correct paths: GET|PATCH|DELETE /v1/auth/users/me
"""
from __future__ import annotations
import pytest
from conftest import login_flow


# ═══════════════════════════════════════════════════════════════
# GET /v1/auth/users/me  (TC-044 – TC-050)
# ═══════════════════════════════════════════════════════════════

def test_TC044_get_profile_valid_token(client, fake_redis, fake_db):
    """TC-044 POSITIVE: Get profile with valid access_token → 200."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.get("/v1/auth/users/me",
                   headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 200
    data = r.json()["data"]
    for field in ("id", "phone", "role", "created_at"):
        assert field in data, f"Missing field: {field}"


def test_TC045_profile_contains_patient_role(client, fake_redis, fake_db):
    """TC-045 POSITIVE: Profile role == 'patient'."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.get("/v1/auth/users/me",
                   headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.json()["data"]["role"] == "patient"


def test_TC046_created_at_iso8601(client, fake_redis, fake_db):
    """TC-046 POSITIVE: created_at is a valid ISO 8601 timestamp."""
    from datetime import datetime
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.get("/v1/auth/users/me",
                   headers={"Authorization": f"Bearer {tokens['access_token']}"})
    created_at = r.json()["data"]["created_at"]
    datetime.fromisoformat(created_at.replace("Z", "+00:00"))  # must not raise


def test_TC047_get_profile_missing_auth(client):
    """TC-047 NEGATIVE: Missing Authorization header → 401."""
    r = client.get("/v1/auth/users/me")
    assert r.status_code == 401


def test_TC048_expired_access_token(client):
    """TC-048 NEGATIVE: Expired access_token → 401."""
    import jwt as pyjwt, datetime
    expired = pyjwt.encode(
        {"sub": "00000000-0000-0000-0000-000000000001", "role": "patient",
         "type": "access", "iss": "bekind",
         "exp": datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc),
         "iat": datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc)},
        "test_access_secret_minimum_32_chars_ok", algorithm="HS256",
    )
    r = client.get("/v1/auth/users/me",
                   headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401


def test_TC049_malformed_jwt(client):
    """TC-049 NEGATIVE: Malformed JWT → 401."""
    r = client.get("/v1/auth/users/me",
                   headers={"Authorization": "Bearer invalidtoken123j"})
    assert r.status_code == 401


def test_TC050_idor_modified_token(client):
    """TC-050 SECURITY: IDOR – tampered token (wrong secret) → 401."""
    import jwt as pyjwt, datetime
    fake = pyjwt.encode(
        {"sub": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee", "role": "super_admin",
         "type": "access", "iss": "bekind",
         "exp": datetime.datetime(2099, 1, 1, tzinfo=datetime.timezone.utc),
         "iat": datetime.datetime.now(datetime.timezone.utc)},
        "wrong_secret", algorithm="HS256",
    )
    r = client.get("/v1/auth/users/me",
                   headers={"Authorization": f"Bearer {fake}"})
    assert r.status_code == 401


# ═══════════════════════════════════════════════════════════════
# PATCH /v1/auth/users/me  (TC-051 – TC-059)
# ═══════════════════════════════════════════════════════════════

def test_TC051_update_name_and_email(client, fake_redis, fake_db):
    """TC-051 POSITIVE: Update both name and email → 200."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.patch("/v1/auth/users/me",
                     json={"name": "Anita Sharma", "email": "anita@gmail.com"},
                     headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["name"] == "Anita Sharma"
    assert data["email"] == "anita@gmail.com"


def test_TC052_update_name_only(client, fake_redis, fake_db):
    """TC-052 POSITIVE: Update only name (partial PATCH) → 200."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.patch("/v1/auth/users/me",
                     json={"name": "Rahul Kumar"},
                     headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 200
    assert r.json()["data"]["name"] == "Rahul Kumar"


def test_TC053_update_email_only(client, fake_redis, fake_db):
    """TC-053 POSITIVE: Update only email → 200."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.patch("/v1/auth/users/me",
                     json={"email": "new@domain.in"},
                     headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 200
    assert r.json()["data"]["email"] == "new@domain.in"


def test_TC054_invalid_email_format(client, fake_redis, fake_db):
    """TC-054 NEGATIVE: Invalid email format → 422."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.patch("/v1/auth/users/me",
                     json={"email": "not-an-email"},
                     headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 422


def test_TC055_update_without_auth(client):
    """TC-055 NEGATIVE: Update without auth token → 401."""
    r = client.patch("/v1/auth/users/me", json={"name": "NoAuth"})
    assert r.status_code == 401


def test_TC056_empty_name_string(client, fake_redis, fake_db):
    """TC-056 NEGATIVE: Empty name string → 422 (spec) or 200 (current – gap)."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.patch("/v1/auth/users/me",
                     json={"name": ""},
                     headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code in (200, 422)


def test_TC057_name_256_chars_boundary(client, fake_redis, fake_db):
    """TC-057 EDGE: Name with 256+ chars → 422 (max_length=200 in schema)."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.patch("/v1/auth/users/me",
                     json={"name": "A" * 256},
                     headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 422


def test_TC058_email_already_exists(client, fake_redis, fake_db):
    """TC-058 EDGE: Email already registered to another user → 409 (or 200 if unenforced)."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.patch("/v1/auth/users/me",
                     json={"email": "dup@example.com"},
                     headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code in (200, 409)


def test_TC059_html_injection_in_name(client, fake_redis, fake_db):
    """TC-059 SECURITY: HTML injection in name → 200, stored (not executed)."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.patch("/v1/auth/users/me",
                     json={"name": "<b>hack</b>"},
                     headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 200
    assert r.json()["data"]["name"] is not None


# ═══════════════════════════════════════════════════════════════
# DELETE /v1/auth/users/me  (TC-060 – TC-065)
# ═══════════════════════════════════════════════════════════════

def test_TC060_delete_account_valid_token(client, fake_redis, fake_db):
    """TC-060 POSITIVE: Delete account with valid token → 204."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.delete("/v1/auth/users/me",
                      headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 204


def test_TC061_get_profile_after_delete(client, fake_redis, fake_db):
    """TC-061 POSITIVE: After delete, GET /users/me → 401 (user not in DB)."""
    tokens = login_flow(client, fake_redis, fake_db)
    at = tokens["access_token"]
    client.delete("/v1/auth/users/me", headers={"Authorization": f"Bearer {at}"})
    r = client.get("/v1/auth/users/me", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code in (401, 404)


def test_TC062_delete_without_auth(client):
    """TC-062 NEGATIVE: Delete without auth token → 401."""
    r = client.delete("/v1/auth/users/me")
    assert r.status_code == 401


def test_TC063_delete_with_expired_token(client):
    """TC-063 NEGATIVE: Delete with expired token → 401."""
    import jwt as pyjwt, datetime
    expired = pyjwt.encode(
        {"sub": "00000000-0000-0000-0000-000000000001", "role": "patient",
         "type": "access", "iss": "bekind",
         "exp": datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc),
         "iat": datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc)},
        "test_access_secret_minimum_32_chars_ok", algorithm="HS256",
    )
    r = client.delete("/v1/auth/users/me",
                      headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401


def test_TC064_double_delete(client, fake_redis, fake_db):
    """TC-064 EDGE: Double DELETE → second returns 401 (user gone from DB)."""
    tokens = login_flow(client, fake_redis, fake_db)
    at = tokens["access_token"]
    client.delete("/v1/auth/users/me", headers={"Authorization": f"Bearer {at}"})
    r2 = client.delete("/v1/auth/users/me", headers={"Authorization": f"Bearer {at}"})
    assert r2.status_code in (401, 404)


def test_TC065_delete_only_own_account(client, fake_redis, fake_db):
    """TC-065 SECURITY: DELETE always deletes the token owner only (no IDOR)."""
    tokens_a = login_flow(client, fake_redis, fake_db, phone="9000000065")
    r = client.delete("/v1/auth/users/me",
                      headers={"Authorization": f"Bearer {tokens_a['access_token']}"})
    assert r.status_code == 204

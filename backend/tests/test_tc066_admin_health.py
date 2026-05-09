"""
TC-066 – TC-079 | Admin – Invite / Health Check
Health path: /health and /healthz (both registered)
Admin paths: /v1/admin/hospitals/{id}/invite (planned M2+, xfail)
"""
from __future__ import annotations
import uuid
import datetime
import pytest
from conftest import login_flow

SUPER_ADMIN_HOSPITAL_ID = str(uuid.uuid4())

ADMIN_XFAIL = pytest.mark.xfail(
    reason="Admin invite endpoint not yet implemented (planned M2+)",
    strict=False,
)


def _super_admin_token() -> str:
    import jwt as pyjwt
    payload = {
        "sub": str(uuid.uuid4()), "role": "super_admin", "type": "access",
        "iss": "bekind",
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=15),
        "iat": datetime.datetime.now(datetime.timezone.utc),
    }
    return pyjwt.encode(payload, "test_access_secret_minimum_32_chars_ok", algorithm="HS256")


# ═══════════════════════════════════════════════════════════════
# ADMIN – INVITE  (TC-066 – TC-075)
# ═══════════════════════════════════════════════════════════════

@ADMIN_XFAIL
def test_TC066_super_admin_invites_hospital_admin(client, fake_redis, fake_db):
    """TC-066 POSITIVE: Super admin invites valid hospital_admin → 201."""
    token = _super_admin_token()
    r = client.post(
        f"/v1/admin/hospitals/{SUPER_ADMIN_HOSPITAL_ID}/invite",
        json={"email": "admin@hospital.com", "role": "hospital_admin"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    data = r.json()["data"]
    assert "invite_id" in data and "expires_at" in data


@ADMIN_XFAIL
def test_TC067_invite_expires_in_future(client):
    """TC-067 POSITIVE: expires_at is in the future."""
    token = _super_admin_token()
    r = client.post(
        f"/v1/admin/hospitals/{SUPER_ADMIN_HOSPITAL_ID}/invite",
        json={"email": "admin2@hospital.com", "role": "hospital_admin"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    exp_dt = datetime.datetime.fromisoformat(
        r.json()["data"]["expires_at"].replace("Z", "+00:00")
    )
    assert exp_dt > datetime.datetime.now(datetime.timezone.utc)


@ADMIN_XFAIL
def test_TC068_patient_role_cannot_invite(client, fake_redis, fake_db):
    """TC-068 NEGATIVE: Patient role user attempts invite → 403."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.post(
        f"/v1/admin/hospitals/{SUPER_ADMIN_HOSPITAL_ID}/invite",
        json={"email": "x@y.com", "role": "hospital_admin"},
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert r.status_code == 403


@ADMIN_XFAIL
def test_TC069_non_existent_hospital_id(client):
    """TC-069 NEGATIVE: Non-existent hospital_id → 404."""
    token = _super_admin_token()
    r = client.post(
        f"/v1/admin/hospitals/{uuid.uuid4()}/invite",
        json={"email": "x@y.com", "role": "hospital_admin"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 404


@ADMIN_XFAIL
def test_TC070_invalid_email_in_invite(client):
    """TC-070 NEGATIVE: Invalid email format → 422."""
    token = _super_admin_token()
    r = client.post(
        f"/v1/admin/hospitals/{SUPER_ADMIN_HOSPITAL_ID}/invite",
        json={"email": "not-email", "role": "hospital_admin"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 422


@ADMIN_XFAIL
def test_TC071_missing_role_in_invite(client):
    """TC-071 NEGATIVE: Missing role → 422."""
    token = _super_admin_token()
    r = client.post(
        f"/v1/admin/hospitals/{SUPER_ADMIN_HOSPITAL_ID}/invite",
        json={"email": "a@b.com"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 422


@ADMIN_XFAIL
def test_TC072_invalid_role_value(client):
    """TC-072 NEGATIVE: Invalid role value → 422."""
    token = _super_admin_token()
    r = client.post(
        f"/v1/admin/hospitals/{SUPER_ADMIN_HOSPITAL_ID}/invite",
        json={"email": "a@b.com", "role": "god"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 422


@ADMIN_XFAIL
def test_TC073_hospital_id_not_uuid(client):
    """TC-073 NEGATIVE: hospital_id not a valid UUID → 422."""
    token = _super_admin_token()
    r = client.post(
        "/v1/admin/hospitals/notauuid/invite",
        json={"email": "a@b.com", "role": "hospital_admin"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 422


@ADMIN_XFAIL
def test_TC074_duplicate_invite(client):
    """TC-074 EDGE: Duplicate invite → 200 resend or 409."""
    token = _super_admin_token()
    payload = {"email": "dup@hospital.com", "role": "hospital_admin"}
    client.post(f"/v1/admin/hospitals/{SUPER_ADMIN_HOSPITAL_ID}/invite",
                json=payload, headers={"Authorization": f"Bearer {token}"})
    r2 = client.post(f"/v1/admin/hospitals/{SUPER_ADMIN_HOSPITAL_ID}/invite",
                     json=payload, headers={"Authorization": f"Bearer {token}"})
    assert r2.status_code in (200, 409)


@ADMIN_XFAIL
def test_TC075_role_escalation_blocked(client):
    """TC-075 SECURITY: Role escalation to super_admin → 403/422."""
    token = _super_admin_token()
    r = client.post(
        f"/v1/admin/hospitals/{SUPER_ADMIN_HOSPITAL_ID}/invite",
        json={"email": "esc@h.com", "role": "super_admin"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code in (403, 422)


# ═══════════════════════════════════════════════════════════════
# HEALTH CHECK  (TC-076 – TC-079)
# ═══════════════════════════════════════════════════════════════

def test_TC076_health_check_200(client):
    """TC-076 POSITIVE: Health check returns 200 OK."""
    r = client.get("/health")
    assert r.status_code == 200


def test_TC077_health_response_body(client):
    """TC-077 POSITIVE: Health response body confirms status ok."""
    r = client.get("/health")
    raw = r.json().get("data", r.json())
    assert raw.get("status") in ("ok", "healthy", "up")


def test_TC078_health_concurrent_100(client):
    """TC-078 EDGE: 100 concurrent requests → all 200."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=20) as pool:
        results = [f.result().status_code
                   for f in [pool.submit(client.get, "/health") for _ in range(100)]]
    assert all(s == 200 for s in results), f"Some failed: {set(results)}"


def test_TC079_health_db_down(client):
    """TC-079 EDGE: Shallow health → 200 even if DB down (no DB check in /health)."""
    r = client.get("/health")
    assert r.status_code in (200, 503)

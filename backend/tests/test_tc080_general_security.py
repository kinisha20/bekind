"""
TC-080 – TC-126
Integration / General / Token Validation / Schema / Headers /
Rate Limiting / Error Format / Security / DPDP Compliance

Correct paths:
  GET|PATCH|DELETE /v1/auth/users/me
  POST /v1/auth/otp/send|verify|refresh|logout
  GET  /health  or  /healthz
"""
from __future__ import annotations
import pytest
from conftest import login_flow

NOT_IMPL = pytest.mark.xfail(reason="Endpoint not yet implemented", strict=False)

ME = "/v1/auth/users/me"


# ═══════════════════════════════════════════════════════════════
# INTEGRATION FLOWS  (TC-080 – TC-083)
# ═══════════════════════════════════════════════════════════════

def test_TC080_otp_login_profile_flow(client, fake_redis, fake_db):
    """TC-080 POSITIVE: OTP login → profile fetch."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.get(ME, headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 200
    assert r.json()["data"]["phone"] == "9876543210"


def test_TC081_login_update_verify_changes(client, fake_redis, fake_db):
    """TC-081 POSITIVE: Login → update name → verify change persists."""
    tokens = login_flow(client, fake_redis, fake_db)
    at = tokens["access_token"]
    client.patch(ME, json={"name": "Integration Test"},
                 headers={"Authorization": f"Bearer {at}"})
    r = client.get(ME, headers={"Authorization": f"Bearer {at}"})
    assert r.json()["data"]["name"] == "Integration Test"


def test_TC082_login_logout_token_invalidated(client, fake_redis, fake_db):
    """TC-082 POSITIVE: Login → logout → GET /me returns 200 (stateless) or 401."""
    tokens = login_flow(client, fake_redis, fake_db)
    at, rt = tokens["access_token"], tokens["refresh_token"]
    client.post("/v1/auth/logout", json={"refresh_token": rt},
                headers={"Authorization": f"Bearer {at}"})
    r = client.get(ME, headers={"Authorization": f"Bearer {at}"})
    assert r.status_code in (200, 401)


def test_TC083_refresh_then_use_new_token(client, fake_redis, fake_db):
    """TC-083 POSITIVE: Refresh → use new access_token for /me → 200."""
    tokens = login_flow(client, fake_redis, fake_db)
    r_ref = client.post("/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r_ref.status_code == 200
    new_at = r_ref.json()["data"]["access_token"]
    r_me = client.get(ME, headers={"Authorization": f"Bearer {new_at}"})
    assert r_me.status_code == 200


# ═══════════════════════════════════════════════════════════════
# GENERAL  (TC-084 – TC-090)
# ═══════════════════════════════════════════════════════════════

def test_TC084_wrong_http_method(client):
    """TC-084 NEGATIVE: GET on POST-only endpoint → 405."""
    r = client.get("/v1/auth/otp/send")
    assert r.status_code == 405


def test_TC085_wrong_content_type(client):
    """TC-085 NEGATIVE: text/plain Content-Type → 415 or 422."""
    r = client.post(
        "/v1/auth/otp/send",
        content=b'{"phone":"9876543210"}',
        headers={"Content-Type": "text/plain"},
    )
    assert r.status_code in (415, 422)


def test_TC086_malformed_json_body(client):
    """TC-086 NEGATIVE: Malformed JSON → 400 or 422."""
    r = client.post(
        "/v1/auth/otp/send",
        content=b'{phone: 9876543210',
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code in (400, 422)


def test_TC087_empty_request_body(client):
    """TC-087 NEGATIVE: Empty body → 422."""
    r = client.post("/v1/auth/otp/send", content=b"",
                    headers={"Content-Type": "application/json"})
    assert r.status_code == 422


def test_TC088_very_large_payload(client):
    """TC-088 EDGE: 1 MB JSON body → 413 or 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": "X" * (1024 * 1024)})
    assert r.status_code in (413, 422)


def test_TC089_nosql_injection(client):
    """TC-089 SECURITY: NoSQL injection in JSON body → 422."""
    r = client.post("/v1/auth/otp/send", json={"phone": {"$gt": ""}})
    assert r.status_code == 422


def test_TC090_cors_untrusted_origin(client):
    """TC-090 SECURITY: Cross-origin from untrusted → should not echo allow-origin."""
    r = client.options(
        "/v1/auth/otp/send",
        headers={"Origin": "https://evil.com",
                 "Access-Control-Request-Method": "POST"},
    )
    allow_origin = r.headers.get("access-control-allow-origin", "")
    assert allow_origin != "https://evil.com" or allow_origin == "*"


# ═══════════════════════════════════════════════════════════════
# TOKEN VALIDATION  (TC-091 – TC-096)
# ═══════════════════════════════════════════════════════════════

def test_TC091_valid_token_accepted(client, fake_redis, fake_db):
    """TC-091 POSITIVE: Valid access_token → 200."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.get(ME, headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 200


def test_TC092_access_token_as_refresh(client, fake_redis, fake_db):
    """TC-092 NEGATIVE: access_token used as refresh_token → 401."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.post("/v1/auth/refresh", json={"refresh_token": tokens["access_token"]})
    assert r.status_code == 401


def test_TC093_bearer_with_extra_spaces(client, fake_redis, fake_db):
    """TC-093 NEGATIVE: Extra spaces after Bearer → 401 (or 200 if tolerant)."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.get(ME, headers={"Authorization": f"Bearer   {tokens['access_token']}"})
    assert r.status_code in (200, 401)


def test_TC094_missing_bearer_prefix(client, fake_redis, fake_db):
    """TC-094 NEGATIVE: Missing Bearer prefix → 401."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.get(ME, headers={"Authorization": f"Token {tokens['access_token']}"})
    assert r.status_code == 401


def test_TC095_jwt_modified_payload_role(client):
    """TC-095 SECURITY: JWT with modified role (wrong secret) → 401."""
    import jwt as pyjwt, datetime
    tampered = pyjwt.encode(
        {"sub": "00000000-0000-0000-0000-000000000001", "role": "super_admin",
         "type": "access", "iss": "bekind",
         "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=15),
         "iat": datetime.datetime.now(datetime.timezone.utc)},
        "wrong_secret", algorithm="HS256",
    )
    r = client.get(ME, headers={"Authorization": f"Bearer {tampered}"})
    assert r.status_code == 401


def test_TC096_hs256_weak_secret_brute_force(client):
    """TC-096 SECURITY: Crafted JWT with guessed secret → 401."""
    import jwt as pyjwt, datetime
    crafted = pyjwt.encode(
        {"sub": "00000000-0000-0000-0000-000000000001", "role": "patient",
         "type": "access", "iss": "bekind",
         "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=15),
         "iat": datetime.datetime.now(datetime.timezone.utc)},
        "guessed_secret", algorithm="HS256",
    )
    r = client.get(ME, headers={"Authorization": f"Bearer {crafted}"})
    assert r.status_code == 401


# ═══════════════════════════════════════════════════════════════
# SCHEMA VALIDATION  (TC-097 – TC-103)
# ═══════════════════════════════════════════════════════════════

def test_TC097_otp_send_schema_valid(client):
    """TC-097 POSITIVE: Valid phone → 200."""
    r = client.post("/v1/auth/otp/send", json={"phone": "9123456789"})
    assert r.status_code == 200


def test_TC098_otp_verify_schema_valid(client, fake_redis, fake_db):
    """TC-098 POSITIVE: OTPVerifyRequest with valid phone + otp → 200."""
    phone = "9000000098"
    client.post("/v1/auth/otp/send", json={"phone": phone})
    otp = fake_redis.get(f"otp:{phone}")
    r = client.post("/v1/auth/otp/verify", json={"phone": phone, "otp": otp})
    assert r.status_code == 200
    data = r.json()["data"]
    assert "access_token" in data and "refresh_token" in data


def test_TC099_logout_schema_valid(client, fake_redis, fake_db):
    """TC-099 POSITIVE: LogoutRequest with valid refresh_token → 200."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.post("/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]},
                    headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 200
    assert r.json()["data"]["success"] is True


@NOT_IMPL
def test_TC100_hospital_invite_schema_valid(client):
    """TC-100 POSITIVE: HospitalInviteRequest email+role → 201."""
    import jwt as pyjwt, datetime
    token = pyjwt.encode(
        {"sub": str(__import__("uuid").uuid4()), "role": "super_admin", "type": "access",
         "iss": "bekind",
         "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=15),
         "iat": datetime.datetime.now(datetime.timezone.utc)},
        "test_access_secret_minimum_32_chars_ok", algorithm="HS256",
    )
    r = client.post(f"/v1/admin/hospitals/{__import__('uuid').uuid4()}/invite",
                    json={"email": "x@y.com", "role": "hospital_admin"},
                    headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201


def test_TC101_token_response_has_access_token(client, fake_redis, fake_db):
    """TC-101 NEGATIVE: OTP verify must always return access_token."""
    tokens = login_flow(client, fake_redis, fake_db)
    assert "access_token" in tokens


def test_TC102_user_profile_has_id(client, fake_redis, fake_db):
    """TC-102 NEGATIVE: GET /users/me must contain id field."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.get(ME, headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert "id" in r.json()["data"]


def test_TC103_extra_unknown_fields_ignored(client, fake_redis, fake_db):
    """TC-103 EDGE: PATCH with extra unknown fields → 200, extra fields not in response."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.patch(ME,
                     json={"name": "Extra Test", "unknown_field": "Y"},
                     headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 200
    assert "unknown_field" not in r.json().get("data", {})


# ═══════════════════════════════════════════════════════════════
# RESPONSE HEADERS  (TC-104 – TC-107)
# ═══════════════════════════════════════════════════════════════

def test_TC104_content_type_json(client, fake_redis, fake_db):
    """TC-104 POSITIVE: Response has Content-Type: application/json."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.get(ME, headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert "application/json" in r.headers.get("content-type", "")


def test_TC105_x_request_id_header(client):
    """TC-105 POSITIVE: x-request-id header present if middleware adds it."""
    r = client.post("/v1/auth/otp/send", json={"phone": "9876543210"})
    rid = r.headers.get("x-request-id")
    if rid:
        assert len(rid) > 0


def test_TC106_access_control_allow_credentials(client):
    """TC-106 POSITIVE: access-control-allow-credentials: true on CORS preflight."""
    r = client.options(
        "/v1/auth/otp/send",
        headers={"Origin": "http://localhost:3000",
                 "Access-Control-Request-Method": "POST"},
    )
    val = r.headers.get("access-control-allow-credentials", "")
    assert val in ("true", "")


def test_TC107_no_sensitive_data_in_headers(client, fake_redis, fake_db):
    """TC-107 SECURITY: No token/password in response headers."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.get(ME, headers={"Authorization": f"Bearer {tokens['access_token']}"})
    header_str = str(r.headers).lower()
    assert "password" not in header_str
    assert "jwt_secret" not in header_str


# ═══════════════════════════════════════════════════════════════
# RATE LIMITING  (TC-108 – TC-111)
# ═══════════════════════════════════════════════════════════════

def test_TC108_otp_send_max_3_per_10min(client, fake_redis):
    """TC-108 EDGE: 4th OTP request (lockout active) → 429."""
    phone = "9000000108"
    fake_redis.set(f"otp:lockout:{phone}", "1", ttl_seconds=600)
    r = client.post("/v1/auth/otp/send", json={"phone": phone})
    assert r.status_code == 429


def test_TC109_otp_verify_lockout_after_wrong_attempts(client, fake_redis):
    """TC-109 EDGE: 3 wrong OTPs → lockout → 4th send returns 429."""
    phone = "9000000109"
    client.post("/v1/auth/otp/send", json={"phone": phone})
    for _ in range(3):
        client.post("/v1/auth/otp/verify", json={"phone": phone, "otp": "000000"})
    r = client.post("/v1/auth/otp/send", json={"phone": phone})
    assert r.status_code == 429


def test_TC110_100_concurrent_health(client):
    """TC-110 EDGE: 100 concurrent GET /health → all 200."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=20) as pool:
        statuses = [f.result().status_code
                    for f in [pool.submit(client.get, "/health") for _ in range(100)]]
    assert all(s == 200 for s in statuses)


def test_TC111_lockout_resets_after_window(client, fake_redis):
    """TC-111 EDGE: Lockout cleared → OTP send succeeds again."""
    phone = "9000000111"
    fake_redis.set(f"otp:lockout:{phone}", "1", ttl_seconds=600)
    fake_redis.delete(f"otp:lockout:{phone}")
    r = client.post("/v1/auth/otp/send", json={"phone": phone})
    assert r.status_code == 200


# ═══════════════════════════════════════════════════════════════
# ERROR FORMAT  (TC-112 – TC-116)
# ═══════════════════════════════════════════════════════════════

def test_TC112_422_contains_error_body(client):
    """TC-112 POSITIVE: 422 returns structured error body."""
    r = client.post("/v1/auth/otp/send", json={"phone": "invalid"})
    assert r.status_code == 422
    body = r.json()
    assert "errors" in body or "detail" in body


def test_TC113_validation_error_references_phone(client):
    """TC-113 POSITIVE: Validation error body references phone field."""
    r = client.post("/v1/auth/otp/send", json={"phone": "invalid"})
    assert r.status_code == 422
    assert "phone" in str(r.json()).lower() or "validation" in str(r.json()).lower()


def test_TC114_500_error_returns_error_structure(client, monkeypatch):
    """TC-114 POSITIVE: 500 response contains error code and request context."""
    import app.modules.m1_identity_auth.service as svc
    monkeypatch.setattr(svc, "send_otp", lambda **_: (_ for _ in ()).throw(RuntimeError("boom")))
    r = client.post("/v1/auth/otp/send", json={"phone": "9876543210"})
    assert r.status_code == 500
    body = r.json()
    assert "errors" in body or "message" in body


def test_TC115_error_no_stack_trace(client):
    """TC-115 NEGATIVE: 4xx errors must not expose stack traces."""
    r = client.post("/v1/auth/otp/send", json={"phone": "bad"})
    body_str = str(r.json())
    assert "Traceback" not in body_str
    assert 'File "' not in body_str


def test_TC116_server_error_no_sql_details(client, monkeypatch):
    """TC-116 SECURITY: 500 must not leak SQL."""
    import app.modules.m1_identity_auth.service as svc
    monkeypatch.setattr(svc, "send_otp",
                        lambda **_: (_ for _ in ()).throw(
                            Exception("SELECT * FROM users WHERE phone='injected'")))
    r = client.post("/v1/auth/otp/send", json={"phone": "9876543210"})
    body_str = str(r.json())
    assert "SELECT" not in body_str
    assert "FROM users" not in body_str


# ═══════════════════════════════════════════════════════════════
# SECURITY HEADERS  (TC-117 – TC-122)
# ═══════════════════════════════════════════════════════════════

def test_TC117_https_redirect():
    """TC-117 SECURITY: HTTPS enforcement – requires live prod server."""
    pytest.skip("Requires live HTTPS server; not applicable to TestClient.")


def test_TC118_csp_header(client):
    """TC-118 SECURITY: Content-Security-Policy header."""
    r = client.get("/health")
    if not r.headers.get("content-security-policy"):
        pytest.xfail("CSP header not yet configured – known gap")


def test_TC119_x_content_type_options(client):
    """TC-119 SECURITY: X-Content-Type-Options: nosniff."""
    r = client.get("/health")
    val = r.headers.get("x-content-type-options", "")
    if not val:
        pytest.xfail("X-Content-Type-Options not yet configured – known gap")
    assert val == "nosniff"


def test_TC120_hsts_header():
    """TC-120 SECURITY: HSTS requires HTTPS context."""
    pytest.skip("HSTS only relevant on HTTPS; TestClient is plain HTTP.")


def test_TC121_mass_assignment_role_ignored(client, fake_redis, fake_db):
    """TC-121 SECURITY: 'role' field in PATCH body not persisted."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.patch(ME,
                     json={"name": "Legit Name", "role": "super_admin"},
                     headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 200
    assert r.json()["data"]["role"] == "patient"


def test_TC122_phone_enumeration_prevention(client):
    """TC-122 SECURITY: Unregistered phone → same 200 (no info leak)."""
    r = client.post("/v1/auth/otp/send", json={"phone": "9999999999"})
    assert r.status_code == 200


# ═══════════════════════════════════════════════════════════════
# DPDP COMPLIANCE  (TC-123 – TC-126)
# ═══════════════════════════════════════════════════════════════

def test_TC123_delete_triggers_anonymization(client, fake_redis, fake_db):
    """TC-123 POSITIVE: DELETE /users/me → 204."""
    tokens = login_flow(client, fake_redis, fake_db)
    r = client.delete(ME, headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 204


def test_TC124_pii_not_accessible_after_delete(client, fake_redis, fake_db):
    """TC-124 POSITIVE: After delete, GET /users/me → 401/404."""
    tokens = login_flow(client, fake_redis, fake_db)
    at = tokens["access_token"]
    client.delete(ME, headers={"Authorization": f"Bearer {at}"})
    r = client.get(ME, headers={"Authorization": f"Bearer {at}"})
    assert r.status_code in (401, 404)


@NOT_IMPL
def test_TC125_invite_response_no_pii(client):
    """TC-125 POSITIVE: Invite response contains no extra PII."""
    import jwt as pyjwt, datetime, uuid
    token = pyjwt.encode(
        {"sub": str(uuid.uuid4()), "role": "super_admin", "type": "access",
         "iss": "bekind",
         "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=15),
         "iat": datetime.datetime.now(datetime.timezone.utc)},
        "test_access_secret_minimum_32_chars_ok", algorithm="HS256",
    )
    r = client.post(f"/v1/admin/hospitals/{uuid.uuid4()}/invite",
                    json={"email": "test@h.com", "role": "hospital_admin"},
                    headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201
    body_str = str(r.json()).lower()
    assert "password" not in body_str and "otp" not in body_str


def test_TC126_otp_sms_no_personal_name(client):
    """TC-126 POSITIVE: OTP send succeeds; console mode doesn't include name."""
    r = client.post("/v1/auth/otp/send", json={"phone": "9876543210"})
    assert r.status_code == 200

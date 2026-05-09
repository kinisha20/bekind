import pathlib

code = r'''
"""
M8 Consent & GDPR — 28 test cases.
"""
import pytest
from conftest import seed_super_admin_tokens, login_flow


def _admin(client, fake_redis, fake_db, phone="9900000001"):
    t = seed_super_admin_tokens(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _patient_tok(client, fake_redis, fake_db, phone="9900000099"):
    t = login_flow(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _patient_data(client, fake_redis, fake_db, phone="9900000099"):
    t = login_flow(client, fake_redis, fake_db, phone=phone)
    return t, {"Authorization": "Bearer " + t["access_token"]}


# ═════════════════════════════════════════════════════════════════════════════
# Record Consent
# ═════════════════════════════════════════════════════════════════════════════

class TestRecordConsent:
    def test_M8_001_record_consent_201(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000001")
        r = client.post("/v1/consent", json={"version": "v2.1"}, headers=tok)
        assert r.status_code == 201

    def test_M8_002_record_consent_returns_version(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000002")
        r = client.post("/v1/consent", json={"version": "v2.1"}, headers=tok)
        assert r.json()["data"]["consent_version"] == "v2.1"

    def test_M8_003_record_consent_has_consented_at(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000003")
        r = client.post("/v1/consent", json={"version": "v2.1"}, headers=tok)
        assert "consented_at" in r.json()["data"]

    def test_M8_004_unauthenticated_401(self, client):
        r = client.post("/v1/consent", json={"version": "v2.1"})
        assert r.status_code == 401

    def test_M8_005_record_older_version(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000005")
        r = client.post("/v1/consent", json={"version": "v1.0"}, headers=tok)
        assert r.status_code == 201

    def test_M8_006_multiple_consents_same_user(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000006")
        client.post("/v1/consent", json={"version": "v1.0"}, headers=tok)
        r = client.post("/v1/consent", json={"version": "v2.1"}, headers=tok)
        assert r.status_code == 201


# ═════════════════════════════════════════════════════════════════════════════
# Consent Status
# ═════════════════════════════════════════════════════════════════════════════

class TestConsentStatus:
    def test_M8_007_status_200(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000007")
        r = client.get("/v1/consent/status", headers=tok)
        assert r.status_code == 200

    def test_M8_008_no_consent_has_consent_false(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000008")
        d = client.get("/v1/consent/status", headers=tok).json()["data"]
        assert d["has_consent"] is False

    def test_M8_009_after_consent_has_consent_true(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000009")
        client.post("/v1/consent", json={"version": "v2.1"}, headers=tok)
        d = client.get("/v1/consent/status", headers=tok).json()["data"]
        assert d["has_consent"] is True

    def test_M8_010_status_has_current_version(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000010")
        d = client.get("/v1/consent/status", headers=tok).json()["data"]
        assert "current_version" in d

    def test_M8_011_status_unauthenticated_401(self, client):
        r = client.get("/v1/consent/status")
        assert r.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# Consent History
# ═════════════════════════════════════════════════════════════════════════════

class TestConsentHistory:
    def test_M8_012_history_200(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000012")
        r = client.get("/v1/consent/history", headers=tok)
        assert r.status_code == 200

    def test_M8_013_empty_history_list(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000013")
        r = client.get("/v1/consent/history", headers=tok)
        assert r.json()["data"] == []

    def test_M8_014_history_after_consent(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000014")
        client.post("/v1/consent", json={"version": "v2.1"}, headers=tok)
        history = client.get("/v1/consent/history", headers=tok).json()["data"]
        assert len(history) == 1
        assert history[0]["consent_version"] == "v2.1"

    def test_M8_015_history_ordered_newest_first(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000015")
        client.post("/v1/consent", json={"version": "v1.0"}, headers=tok)
        client.post("/v1/consent", json={"version": "v2.1"}, headers=tok)
        history = client.get("/v1/consent/history", headers=tok).json()["data"]
        assert history[0]["consent_version"] == "v2.1"

    def test_M8_016_history_unauthenticated_401(self, client):
        r = client.get("/v1/consent/history")
        assert r.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# GDPR Data Export
# ═════════════════════════════════════════════════════════════════════════════

class TestDataExport:
    def test_M8_017_export_200(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000017")
        r = client.get("/v1/consent/export", headers=tok)
        assert r.status_code == 200

    def test_M8_018_export_has_profile(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000018")
        d = client.get("/v1/consent/export", headers=tok).json()["data"]
        assert "profile" in d and "phone" in d["profile"]

    def test_M8_019_export_has_bookings_list(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000019")
        d = client.get("/v1/consent/export", headers=tok).json()["data"]
        assert "bookings" in d and isinstance(d["bookings"], list)

    def test_M8_020_export_has_consent_history(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000020")
        d = client.get("/v1/consent/export", headers=tok).json()["data"]
        assert "consent_history" in d

    def test_M8_021_export_unauthenticated_401(self, client):
        r = client.get("/v1/consent/export")
        assert r.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# GDPR Erasure
# ═════════════════════════════════════════════════════════════════════════════

class TestGDPRErasure:
    def test_M8_022_erasure_200(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000022")
        r = client.delete("/v1/consent/erasure", headers=tok)
        assert r.status_code == 200

    def test_M8_023_erasure_returns_status(self, client, fake_redis, fake_db):
        tok = _patient_tok(client, fake_redis, fake_db, "9900000023")
        r = client.delete("/v1/consent/erasure", headers=tok)
        assert r.json()["data"]["status"] == "erasure_initiated"

    def test_M8_024_erasure_unauthenticated_401(self, client):
        r = client.delete("/v1/consent/erasure")
        assert r.status_code == 401

    def test_M8_025_admin_erasure_other_user_200(self, client, fake_redis, fake_db):
        # Create patient, then admin erases them
        data, ptok = _patient_data(client, fake_redis, fake_db, "9900000025")
        uid = data["user"]["id"]
        atk = _admin(client, fake_redis, fake_db, "9900000026")
        r = client.delete(f"/v1/consent/erasure/{uid}", headers=atk)
        assert r.status_code == 200

    def test_M8_026_patient_cannot_erase_other_user(self, client, fake_redis, fake_db):
        import uuid as _uuid
        tok = _patient_tok(client, fake_redis, fake_db, "9900000027")
        r = client.delete(f"/v1/consent/erasure/{_uuid.uuid4()}", headers=tok)
        assert r.status_code == 403


# ═════════════════════════════════════════════════════════════════════════════
# Admin History Lookup
# ═════════════════════════════════════════════════════════════════════════════

class TestAdminConsentHistory:
    def test_M8_027_admin_can_view_any_history(self, client, fake_redis, fake_db):
        data, _ = _patient_data(client, fake_redis, fake_db, "9900000028")
        uid = data["user"]["id"]
        atk = _admin(client, fake_redis, fake_db, "9900000029")
        r = client.get(f"/v1/consent/history/{uid}", headers=atk)
        assert r.status_code == 200

    def test_M8_028_patient_cannot_view_other_history(self, client, fake_redis, fake_db):
        import uuid as _uuid
        tok = _patient_tok(client, fake_redis, fake_db, "9900000030")
        r = client.get(f"/v1/consent/history/{_uuid.uuid4()}", headers=tok)
        assert r.status_code == 403
'''.lstrip()

pathlib.Path("tests/test_m8_consent_gdpr.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

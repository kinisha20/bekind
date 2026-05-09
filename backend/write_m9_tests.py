import pathlib

code = r'''
"""
M9 Audit Log & Compliance Reporting — 24 test cases.
"""
import pytest
from conftest import seed_super_admin_tokens, login_flow


def _admin(client, fake_redis, fake_db, phone="9910000001"):
    t = seed_super_admin_tokens(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _patient(client, fake_redis, fake_db, phone="9910000099"):
    t = login_flow(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}


# ═════════════════════════════════════════════════════════════════════════════
# Emit Event
# ═════════════════════════════════════════════════════════════════════════════

class TestEmitEvent:
    def test_M9_001_emit_201(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000001")
        r = client.post("/v1/admin/audit/emit?action=user_login", headers=tok)
        assert r.status_code == 201

    def test_M9_002_emit_returns_event_data(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000002")
        r = client.post("/v1/admin/audit/emit?action=booking_created&resource_id=abc123", headers=tok)
        d = r.json()["data"]
        assert d["action"] == "booking_created"
        assert d["resource_id"] == "abc123"

    def test_M9_003_emit_patient_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9910000099")
        r = client.post("/v1/admin/audit/emit?action=test", headers=tok)
        assert r.status_code == 403

    def test_M9_004_emit_unauthenticated_401(self, client):
        r = client.post("/v1/admin/audit/emit?action=test")
        assert r.status_code == 401

    def test_M9_005_emit_has_created_at(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000005")
        r = client.post("/v1/admin/audit/emit?action=user_deleted", headers=tok)
        assert "created_at" in r.json()["data"]


# ═════════════════════════════════════════════════════════════════════════════
# List Events
# ═════════════════════════════════════════════════════════════════════════════

class TestListEvents:
    def test_M9_006_list_events_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000006")
        r = client.get("/v1/admin/audit/events", headers=tok)
        assert r.status_code == 200

    def test_M9_007_list_events_has_items_and_total(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000007")
        d = client.get("/v1/admin/audit/events", headers=tok).json()["data"]
        assert "items" in d and "total" in d

    def test_M9_008_list_events_empty_by_default(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000008")
        d = client.get("/v1/admin/audit/events", headers=tok).json()["data"]
        assert d["total"] == 0

    def test_M9_009_list_events_after_emit(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000009")
        client.post("/v1/admin/audit/emit?action=test_event", headers=tok)
        d = client.get("/v1/admin/audit/events", headers=tok).json()["data"]
        assert d["total"] >= 1

    def test_M9_010_list_events_action_filter(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000010")
        client.post("/v1/admin/audit/emit?action=specific_action", headers=tok)
        client.post("/v1/admin/audit/emit?action=other_action", headers=tok)
        d = client.get("/v1/admin/audit/events?action=specific_action", headers=tok).json()["data"]
        assert all(item["action"] == "specific_action" for item in d["items"])

    def test_M9_011_list_events_limit_param(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000011")
        for i in range(5):
            client.post(f"/v1/admin/audit/emit?action=bulk_{i}", headers=tok)
        d = client.get("/v1/admin/audit/events?limit=2", headers=tok).json()["data"]
        assert len(d["items"]) <= 2

    def test_M9_012_list_events_patient_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9910000099")
        r = client.get("/v1/admin/audit/events", headers=tok)
        assert r.status_code == 403

    def test_M9_013_list_events_unauthenticated_401(self, client):
        r = client.get("/v1/admin/audit/events")
        assert r.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# Compliance Summary
# ═════════════════════════════════════════════════════════════════════════════

class TestComplianceSummary:
    def test_M9_014_summary_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000014")
        r = client.get("/v1/admin/audit/summary", headers=tok)
        assert r.status_code == 200

    def test_M9_015_summary_has_total_events(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000015")
        d = client.get("/v1/admin/audit/summary", headers=tok).json()["data"]
        assert "total_events" in d and "by_action" in d

    def test_M9_016_summary_counts_by_action(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000016")
        client.post("/v1/admin/audit/emit?action=login", headers=tok)
        client.post("/v1/admin/audit/emit?action=login", headers=tok)
        client.post("/v1/admin/audit/emit?action=logout", headers=tok)
        d = client.get("/v1/admin/audit/summary", headers=tok).json()["data"]
        assert d["by_action"].get("login", 0) >= 2

    def test_M9_017_summary_patient_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9910000099")
        r = client.get("/v1/admin/audit/summary", headers=tok)
        assert r.status_code == 403

    def test_M9_018_summary_unauthenticated_401(self, client):
        r = client.get("/v1/admin/audit/summary")
        assert r.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# Purge Old Events
# ═════════════════════════════════════════════════════════════════════════════

class TestPurgeEvents:
    def test_M9_019_purge_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000019")
        r = client.delete("/v1/admin/audit/purge?days=365", headers=tok)
        assert r.status_code == 200

    def test_M9_020_purge_returns_deleted_count(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000020")
        d = client.delete("/v1/admin/audit/purge?days=365", headers=tok).json()["data"]
        assert "deleted" in d

    def test_M9_021_purge_zero_when_no_old_events(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000021")
        # Emit a fresh event (created now — not old)
        client.post("/v1/admin/audit/emit?action=fresh_event", headers=tok)
        d = client.delete("/v1/admin/audit/purge?days=365", headers=tok).json()["data"]
        # Fresh events should NOT be deleted
        assert d["deleted"] == 0

    def test_M9_022_purge_patient_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9910000099")
        r = client.delete("/v1/admin/audit/purge?days=365", headers=tok)
        assert r.status_code == 403

    def test_M9_023_purge_unauthenticated_401(self, client):
        r = client.delete("/v1/admin/audit/purge?days=365")
        assert r.status_code == 401

    def test_M9_024_purge_returns_cutoff_days(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9910000024")
        d = client.delete("/v1/admin/audit/purge?days=90", headers=tok).json()["data"]
        assert d["cutoff_days"] == 90
'''.lstrip()

pathlib.Path("tests/test_m9_audit_log.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

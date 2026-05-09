import pathlib

code = r'''
"""M12 Waitlist & Queue Management — 24 test cases."""
import datetime
import pytest
from conftest import seed_super_admin_tokens, login_flow


def _admin(client, fake_redis, fake_db, phone="9940000001"):
    t = seed_super_admin_tokens(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _patient(client, fake_redis, fake_db, phone="9940000099"):
    t = login_flow(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _seed_slot(client, tok_admin):
    """Create hospital + bulk slots, then query to get a slot ID."""
    h = client.post("/v1/hospitals", json={
        "name": "WL Hospital", "address": "1 Road", "lat": 19.0, "lng": 72.8,
    }, headers=tok_admin).json()["data"]
    hid = h.get("id") or (h.get("hospital") or {}).get("id")
    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    # bulk create
    client.post(f"/v1/hospitals/{hid}/slots/bulk", json={
        "from_date": tomorrow,
        "to_date":   tomorrow,
        "start_time": "10:00",
        "end_time":   "11:00",
        "interval_minutes": 60,
    }, headers=tok_admin)
    # query to get the actual slot ID
    r = client.get(f"/v1/slots?hospital_id={hid}&date={tomorrow}")
    slots = r.json().get("data", [])
    if slots and isinstance(slots, list):
        return hid, slots[0]["id"]
    return hid, None


# ═══════════════════════════════════
# Join Waitlist
# ═══════════════════════════════════

class TestJoinWaitlist:
    def test_M12_001_join_201(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000001")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000091")
        r = client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p)
        assert r.status_code == 201

    def test_M12_002_join_returns_entry(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000002")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000092")
        d = client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p).json()["data"]
        assert "id" in d and d["status"] == "waiting"

    def test_M12_003_join_idempotent(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000003")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000093")
        e1 = client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p).json()["data"]["id"]
        e2 = client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p).json()["data"]["id"]
        assert e1 == e2

    def test_M12_004_join_unauthenticated_401(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000004")
        _, slot_id = _seed_slot(client, tok_a)
        r = client.post(f"/v1/waitlist/join?slot_id={slot_id}")
        assert r.status_code == 401

    def test_M12_005_join_invalid_slot_404(self, client, fake_redis, fake_db):
        tok_p = _patient(client, fake_redis, fake_db, "9940000094")
        r = client.post("/v1/waitlist/join?slot_id=00000000-0000-0000-0000-000000000000", headers=tok_p)
        assert r.status_code == 404

    def test_M12_006_position_increments(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000006")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p1 = _patient(client, fake_redis, fake_db, "9940000095")
        tok_p2 = _patient(client, fake_redis, fake_db, "9940000096")
        d1 = client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p1).json()["data"]
        d2 = client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p2).json()["data"]
        assert d1["position"] < d2["position"]


# ═══════════════════════════════════
# Leave Waitlist
# ═══════════════════════════════════

class TestLeaveWaitlist:
    def test_M12_007_leave_200(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000007")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000087")
        entry_id = client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p).json()["data"]["id"]
        r = client.delete(f"/v1/waitlist/leave/{entry_id}", headers=tok_p)
        assert r.status_code == 200

    def test_M12_008_leave_status_cancelled(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000008")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000088")
        entry_id = client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p).json()["data"]["id"]
        d = client.delete(f"/v1/waitlist/leave/{entry_id}", headers=tok_p).json()["data"]
        assert d["status"] == "cancelled"

    def test_M12_009_leave_other_user_403(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000009")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p1 = _patient(client, fake_redis, fake_db, "9940000081")
        tok_p2 = _patient(client, fake_redis, fake_db, "9940000082")
        entry_id = client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p1).json()["data"]["id"]
        r = client.delete(f"/v1/waitlist/leave/{entry_id}", headers=tok_p2)
        assert r.status_code == 403

    def test_M12_010_leave_unknown_404(self, client, fake_redis, fake_db):
        tok_p = _patient(client, fake_redis, fake_db, "9940000083")
        r = client.delete("/v1/waitlist/leave/00000000-0000-0000-0000-000000000000", headers=tok_p)
        assert r.status_code == 404


# ═══════════════════════════════════
# Position Query
# ═══════════════════════════════════

class TestPosition:
    def test_M12_011_position_200(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000011")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000071")
        client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p)
        r = client.get(f"/v1/waitlist/position?slot_id={slot_id}", headers=tok_p)
        assert r.status_code == 200

    def test_M12_012_position_has_fields(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000012")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000072")
        client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p)
        d = client.get(f"/v1/waitlist/position?slot_id={slot_id}", headers=tok_p).json()["data"]
        assert "position" in d and "estimated_wait_mins" in d

    def test_M12_013_position_not_on_list_404(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000013")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000073")
        r = client.get(f"/v1/waitlist/position?slot_id={slot_id}", headers=tok_p)
        assert r.status_code == 404


# ═══════════════════════════════════
# Admin List
# ═══════════════════════════════════

class TestAdminList:
    def test_M12_014_admin_list_200(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000014")
        _, slot_id = _seed_slot(client, tok_a)
        r = client.get(f"/v1/waitlist/slots/{slot_id}", headers=tok_a)
        assert r.status_code == 200

    def test_M12_015_admin_list_has_entries(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000015")
        _, slot_id = _seed_slot(client, tok_a)
        d = client.get(f"/v1/waitlist/slots/{slot_id}", headers=tok_a).json()["data"]
        assert "entries" in d and "total" in d

    def test_M12_016_admin_list_patient_403(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000016")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000074")
        r = client.get(f"/v1/waitlist/slots/{slot_id}", headers=tok_p)
        assert r.status_code == 403


# ═══════════════════════════════════
# Promote & Expire
# ═══════════════════════════════════

class TestPromoteExpire:
    def test_M12_017_promote_empty_queue(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000017")
        _, slot_id = _seed_slot(client, tok_a)
        d = client.post(f"/v1/waitlist/slots/{slot_id}/promote", headers=tok_a).json()["data"]
        assert d["promoted"] is False

    def test_M12_018_promote_first_in_queue(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000018")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000061")
        client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p)
        d = client.post(f"/v1/waitlist/slots/{slot_id}/promote", headers=tok_a).json()["data"]
        assert d["promoted"] is True and d["entry"]["status"] == "promoted"

    def test_M12_019_promote_patient_403(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000019")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000062")
        r = client.post(f"/v1/waitlist/slots/{slot_id}/promote", headers=tok_p)
        assert r.status_code == 403

    def test_M12_020_expire_200(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000020")
        r = client.post("/v1/waitlist/expire", headers=tok_a)
        assert r.status_code == 200

    def test_M12_021_expire_returns_count(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000021")
        d = client.post("/v1/waitlist/expire", headers=tok_a).json()["data"]
        assert "expired" in d

    def test_M12_022_expire_patient_403(self, client, fake_redis, fake_db):
        tok_p = _patient(client, fake_redis, fake_db, "9940000063")
        r = client.post("/v1/waitlist/expire", headers=tok_p)
        assert r.status_code == 403

    def test_M12_023_promote_unauthenticated_401(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000023")
        _, slot_id = _seed_slot(client, tok_a)
        r = client.post(f"/v1/waitlist/slots/{slot_id}/promote")
        assert r.status_code == 401

    def test_M12_024_list_shows_joined_user(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9940000024")
        _, slot_id = _seed_slot(client, tok_a)
        tok_p = _patient(client, fake_redis, fake_db, "9940000064")
        client.post(f"/v1/waitlist/join?slot_id={slot_id}", headers=tok_p)
        d = client.get(f"/v1/waitlist/slots/{slot_id}", headers=tok_a).json()["data"]
        assert d["total"] >= 1
'''.lstrip()

pathlib.Path("tests/test_m12_waitlist.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

import pathlib

code = r'''
"""M14 Telemedicine & Virtual Consultations — 24 test cases."""
import uuid
import datetime
import pytest
from conftest import seed_super_admin_tokens, login_flow


def _admin(c, r, d, phone="9960000001"):
    t = seed_super_admin_tokens(c, r, d, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _patient(c, r, d, phone="9960000099"):
    t = login_flow(c, r, d, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _seed_session(client, fake_redis, fake_db, patient_phone, admin_phone):
    """Create hospital → doctor → slot → booking → virtual session."""
    tok_a = _admin(client, fake_redis, fake_db, admin_phone)
    tok_p = _patient(client, fake_redis, fake_db, patient_phone)

    h = client.post("/v1/hospitals", json={
        "name": "TeleMed Hospital", "address": "12 Main Street", "lat": 19.0, "lng": 72.8,
    }, headers=tok_a).json()["data"]
    hid = h.get("id") or (h.get("hospital") or {}).get("id")

    doc = client.post(f"/v1/hospitals/{hid}/doctors", json={
        "name": "Dr. Video", "specialization": "general", "consultation_fee": 300,
    }, headers=tok_a).json()["data"]
    did = doc["id"]

    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    client.post(f"/v1/hospitals/{hid}/slots/bulk", json={
        "from_date": tomorrow, "to_date": tomorrow,
        "start_time": "09:00", "end_time": "10:00", "interval_minutes": 60,
        "doctor_id": did,
    }, headers=tok_a)
    slots = client.get(f"/v1/slots?hospital_id={hid}&date={tomorrow}").json().get("data", [])
    slot_id = slots[0]["id"] if slots else str(uuid.uuid4())

    bk = client.post("/v1/appointments", json={
        "slot_id": slot_id, "hospital_id": hid,
        "patient_name": "Test Patient", "patient_age": 30, "patient_gender": "male",
    }, headers=tok_p).json().get("data", {})
    booking_id = bk.get("id", str(uuid.uuid4()))

    r = client.post(f"/v1/telemedicine/sessions?booking_id={booking_id}&doctor_id={did}", headers=tok_p)
    sess = r.json().get("data", {})
    return sess.get("id"), tok_a, tok_p


# ═══════════════════════════════════
# Create Session
# ═══════════════════════════════════

class TestCreateSession:
    def test_M14_001_create_201(self, client, fake_redis, fake_db):
        sid, _, _ = _seed_session(client, fake_redis, fake_db, "9960000001", "9960000051")
        assert sid is not None

    def test_M14_002_create_has_join_url(self, client, fake_redis, fake_db):
        sid, _, tok_p = _seed_session(client, fake_redis, fake_db, "9960000002", "9960000052")
        d = client.get(f"/v1/telemedicine/sessions/{sid}", headers=tok_p).json()["data"]
        assert "join_url" in d and d["join_url"]

    def test_M14_003_create_status_scheduled(self, client, fake_redis, fake_db):
        sid, _, tok_p = _seed_session(client, fake_redis, fake_db, "9960000003", "9960000053")
        d = client.get(f"/v1/telemedicine/sessions/{sid}", headers=tok_p).json()["data"]
        assert d["status"] == "scheduled"

    def test_M14_004_create_has_room_token(self, client, fake_redis, fake_db):
        sid, _, tok_p = _seed_session(client, fake_redis, fake_db, "9960000004", "9960000054")
        d = client.get(f"/v1/telemedicine/sessions/{sid}", headers=tok_p).json()["data"]
        assert d["room_token"]

    def test_M14_005_create_unauthenticated_401(self, client):
        r = client.post(f"/v1/telemedicine/sessions?booking_id={uuid.uuid4()}&doctor_id={uuid.uuid4()}")
        assert r.status_code == 401


# ═══════════════════════════════════
# Get & List
# ═══════════════════════════════════

class TestGetSession:
    def test_M14_006_get_200(self, client, fake_redis, fake_db):
        sid, _, tok_p = _seed_session(client, fake_redis, fake_db, "9960000006", "9960000056")
        r = client.get(f"/v1/telemedicine/sessions/{sid}", headers=tok_p)
        assert r.status_code == 200

    def test_M14_007_get_unknown_404(self, client, fake_redis, fake_db):
        tok_p = _patient(client, fake_redis, fake_db, "9960000007")
        r = client.get(f"/v1/telemedicine/sessions/{uuid.uuid4()}", headers=tok_p)
        assert r.status_code == 404

    def test_M14_008_list_200(self, client, fake_redis, fake_db):
        _, _, tok_p = _seed_session(client, fake_redis, fake_db, "9960000008", "9960000058")
        r = client.get("/v1/telemedicine/sessions", headers=tok_p)
        assert r.status_code == 200

    def test_M14_009_list_has_sessions_key(self, client, fake_redis, fake_db):
        _, _, tok_p = _seed_session(client, fake_redis, fake_db, "9960000009", "9960000059")
        d = client.get("/v1/telemedicine/sessions", headers=tok_p).json()["data"]
        assert "sessions" in d and isinstance(d["sessions"], list)

    def test_M14_010_list_finds_created(self, client, fake_redis, fake_db):
        sid, _, tok_p = _seed_session(client, fake_redis, fake_db, "9960000010", "9960000060")
        d = client.get("/v1/telemedicine/sessions", headers=tok_p).json()["data"]
        assert sid in [s["id"] for s in d["sessions"]]


# ═══════════════════════════════════
# Lifecycle
# ═══════════════════════════════════

class TestLifecycle:
    def test_M14_011_start_200(self, client, fake_redis, fake_db):
        sid, tok_a, _ = _seed_session(client, fake_redis, fake_db, "9960000011", "9960000061")
        r = client.post(f"/v1/telemedicine/sessions/{sid}/start", headers=tok_a)
        assert r.status_code == 200

    def test_M14_012_start_sets_active(self, client, fake_redis, fake_db):
        sid, tok_a, _ = _seed_session(client, fake_redis, fake_db, "9960000012", "9960000062")
        client.post(f"/v1/telemedicine/sessions/{sid}/start", headers=tok_a)
        d = client.get(f"/v1/telemedicine/sessions/{sid}", headers=tok_a).json()["data"]
        assert d["status"] == "active"

    def test_M14_013_end_200(self, client, fake_redis, fake_db):
        sid, tok_a, _ = _seed_session(client, fake_redis, fake_db, "9960000013", "9960000063")
        client.post(f"/v1/telemedicine/sessions/{sid}/start", headers=tok_a)
        r = client.post(f"/v1/telemedicine/sessions/{sid}/end", headers=tok_a)
        assert r.status_code == 200

    def test_M14_014_end_sets_completed(self, client, fake_redis, fake_db):
        sid, tok_a, _ = _seed_session(client, fake_redis, fake_db, "9960000014", "9960000064")
        client.post(f"/v1/telemedicine/sessions/{sid}/start", headers=tok_a)
        client.post(f"/v1/telemedicine/sessions/{sid}/end", headers=tok_a)
        d = client.get(f"/v1/telemedicine/sessions/{sid}", headers=tok_a).json()["data"]
        assert d["status"] == "completed"

    def test_M14_015_cancel_200(self, client, fake_redis, fake_db):
        sid, tok_a, _ = _seed_session(client, fake_redis, fake_db, "9960000015", "9960000065")
        r = client.post(f"/v1/telemedicine/sessions/{sid}/cancel", headers=tok_a)
        assert r.status_code == 200

    def test_M14_016_cancel_sets_cancelled(self, client, fake_redis, fake_db):
        sid, tok_a, _ = _seed_session(client, fake_redis, fake_db, "9960000016", "9960000066")
        client.post(f"/v1/telemedicine/sessions/{sid}/cancel", headers=tok_a)
        d = client.get(f"/v1/telemedicine/sessions/{sid}", headers=tok_a).json()["data"]
        assert d["status"] == "cancelled"

    def test_M14_017_end_without_start_409(self, client, fake_redis, fake_db):
        sid, tok_a, _ = _seed_session(client, fake_redis, fake_db, "9960000017", "9960000067")
        r = client.post(f"/v1/telemedicine/sessions/{sid}/end", headers=tok_a)
        assert r.status_code == 409

    def test_M14_018_start_unauthenticated_401(self, client, fake_redis, fake_db):
        sid, _, _ = _seed_session(client, fake_redis, fake_db, "9960000018", "9960000068")
        r = client.post(f"/v1/telemedicine/sessions/{sid}/start")
        assert r.status_code == 401


# ═══════════════════════════════════
# Messages
# ═══════════════════════════════════

class TestMessages:
    def test_M14_019_send_201(self, client, fake_redis, fake_db):
        sid, tok_a, _ = _seed_session(client, fake_redis, fake_db, "9960000019", "9960000069")
        r = client.post(f"/v1/telemedicine/sessions/{sid}/messages?content=Hello+doctor", headers=tok_a)
        assert r.status_code == 201

    def test_M14_020_send_has_content(self, client, fake_redis, fake_db):
        sid, tok_a, _ = _seed_session(client, fake_redis, fake_db, "9960000020", "9960000070")
        d = client.post(f"/v1/telemedicine/sessions/{sid}/messages?content=Hi", headers=tok_a).json()["data"]
        assert d["content"] == "Hi"

    def test_M14_021_get_messages_200(self, client, fake_redis, fake_db):
        sid, tok_a, _ = _seed_session(client, fake_redis, fake_db, "9960000021", "9960000071")
        client.post(f"/v1/telemedicine/sessions/{sid}/messages?content=Test", headers=tok_a)
        r = client.get(f"/v1/telemedicine/sessions/{sid}/messages", headers=tok_a)
        assert r.status_code == 200

    def test_M14_022_get_messages_has_list(self, client, fake_redis, fake_db):
        sid, tok_a, _ = _seed_session(client, fake_redis, fake_db, "9960000022", "9960000072")
        d = client.get(f"/v1/telemedicine/sessions/{sid}/messages", headers=tok_a).json()["data"]
        assert "messages" in d and isinstance(d["messages"], list)

    def test_M14_023_send_unknown_session_404(self, client, fake_redis, fake_db):
        tok_p = _patient(client, fake_redis, fake_db, "9960000023")
        r = client.post(f"/v1/telemedicine/sessions/{uuid.uuid4()}/messages?content=X", headers=tok_p)
        assert r.status_code == 404

    def test_M14_024_send_unauthenticated_401(self, client, fake_redis, fake_db):
        sid, _, _ = _seed_session(client, fake_redis, fake_db, "9960000024", "9960000074")
        r = client.post(f"/v1/telemedicine/sessions/{sid}/messages?content=Hi")
        assert r.status_code == 401
'''.lstrip()

pathlib.Path("tests/test_m14_telemedicine.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

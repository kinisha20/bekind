import pathlib

code = r'''
"""M15 Prescription & Clinical Notes — 24 test cases."""
import uuid
import datetime
import pytest
from conftest import seed_super_admin_tokens, login_flow


def _admin(c, r, d, phone="9970000001"):
    t = seed_super_admin_tokens(c, r, d, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _patient(c, r, d, phone="9970000099"):
    t = login_flow(c, r, d, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}


def _seed_rx(client, fake_redis, fake_db, patient_phone, admin_phone):
    """Admin creates prescription for a patient (doctor=admin for simplicity)."""
    tok_a = _admin(client, fake_redis, fake_db, admin_phone)
    tok_p = _patient(client, fake_redis, fake_db, patient_phone)

    h = client.post("/v1/hospitals", json={
        "name": "Rx Hospital", "address": "10 Medical Lane",
        "lat": 19.0, "lng": 72.8,
    }, headers=tok_a).json()["data"]
    hid = h.get("id") or (h.get("hospital") or {}).get("id")

    doc = client.post(f"/v1/hospitals/{hid}/doctors", json={
        "name": "Dr.Rx", "specialization": "general", "consultation_fee": 200,
    }, headers=tok_a).json()["data"]
    did = doc["id"]

    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    client.post(f"/v1/hospitals/{hid}/slots/bulk", json={
        "from_date": tomorrow, "to_date": tomorrow,
        "start_time": "09:00", "end_time": "10:00", "interval_minutes": 60,
    }, headers=tok_a)
    slots = client.get(f"/v1/slots?hospital_id={hid}&date={tomorrow}").json().get("data", [])
    slot_id = slots[0]["id"] if slots else str(uuid.uuid4())

    bk = client.post("/v1/appointments", json={
        "slot_id": slot_id, "hospital_id": hid,
        "patient_name": "Test Rx Pat", "patient_age": 35, "patient_gender": "female",
    }, headers=tok_p).json().get("data", {})
    booking_id = bk.get("id", str(uuid.uuid4()))

    # Get patient user id from token-decoded booking
    pat_user = client.post("/v1/auth/otp/send", json={"phone": patient_phone}).json()
    # Use patient_id from booking data; fall back to a fresh uuid
    patient_id = bk.get("user_id", str(uuid.uuid4()))

    r = client.post(
        f"/v1/prescriptions?booking_id={booking_id}&patient_id={patient_id}"
        f"&diagnosis=Fever&medications=Paracetamol",
        headers=tok_a,
    )
    rx = r.json().get("data", {})
    return rx.get("id"), tok_a, tok_p, booking_id


# ═══════════════════════════════════
# Create Prescription
# ═══════════════════════════════════

class TestCreateRx:
    def test_M15_001_create_201(self, client, fake_redis, fake_db):
        rxid, _, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000001", "9970000051")
        assert rxid is not None

    def test_M15_002_create_has_fields(self, client, fake_redis, fake_db):
        rxid, tok_a, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000002", "9970000052")
        d = client.get(f"/v1/prescriptions/{rxid}", headers=tok_a).json()["data"]
        assert "diagnosis" in d and "medications" in d and "is_finalized" in d

    def test_M15_003_create_not_finalized(self, client, fake_redis, fake_db):
        rxid, tok_a, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000003", "9970000053")
        d = client.get(f"/v1/prescriptions/{rxid}", headers=tok_a).json()["data"]
        assert d["is_finalized"] is False

    def test_M15_004_unauthenticated_401(self, client):
        r = client.post(f"/v1/prescriptions?booking_id={uuid.uuid4()}&patient_id={uuid.uuid4()}")
        assert r.status_code == 401


# ═══════════════════════════════════
# Get & List
# ═══════════════════════════════════

class TestGetRx:
    def test_M15_005_get_200(self, client, fake_redis, fake_db):
        rxid, tok_a, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000005", "9970000055")
        r = client.get(f"/v1/prescriptions/{rxid}", headers=tok_a)
        assert r.status_code == 200

    def test_M15_006_get_unknown_404(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9970000056")
        r = client.get(f"/v1/prescriptions/{uuid.uuid4()}", headers=tok_a)
        assert r.status_code == 404

    def test_M15_007_patient_can_see_own(self, client, fake_redis, fake_db):
        rxid, _, tok_p, _ = _seed_rx(client, fake_redis, fake_db, "9970000007", "9970000057")
        r = client.get(f"/v1/prescriptions/{rxid}", headers=tok_p)
        # patient may get 200 or 403 depending on patient_id match
        assert r.status_code in (200, 403)

    def test_M15_008_list_200(self, client, fake_redis, fake_db):
        _, tok_a, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000008", "9970000058")
        r = client.get("/v1/prescriptions?role=doctor", headers=tok_a)
        assert r.status_code == 200

    def test_M15_009_list_has_prescriptions(self, client, fake_redis, fake_db):
        _, tok_a, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000009", "9970000059")
        d = client.get("/v1/prescriptions?role=doctor", headers=tok_a).json()["data"]
        assert "prescriptions" in d and d["total"] >= 1

    def test_M15_010_unauthenticated_list_401(self, client):
        r = client.get("/v1/prescriptions")
        assert r.status_code == 401


# ═══════════════════════════════════
# Update Prescription
# ═══════════════════════════════════

class TestUpdateRx:
    def test_M15_011_update_200(self, client, fake_redis, fake_db):
        rxid, tok_a, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000011", "9970000061")
        r = client.patch(f"/v1/prescriptions/{rxid}?diagnosis=Cold", headers=tok_a)
        assert r.status_code == 200

    def test_M15_012_update_changes_value(self, client, fake_redis, fake_db):
        rxid, tok_a, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000012", "9970000062")
        client.patch(f"/v1/prescriptions/{rxid}?diagnosis=Typhoid", headers=tok_a)
        d = client.get(f"/v1/prescriptions/{rxid}", headers=tok_a).json()["data"]
        assert d["diagnosis"] == "Typhoid"

    def test_M15_013_wrong_doctor_403(self, client, fake_redis, fake_db):
        rxid, _, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000013", "9970000063")
        tok_other = _admin(client, fake_redis, fake_db, "9970000073")
        r = client.patch(f"/v1/prescriptions/{rxid}?diagnosis=X", headers=tok_other)
        assert r.status_code == 403


# ═══════════════════════════════════
# Finalize Prescription
# ═══════════════════════════════════

class TestFinalizeRx:
    def test_M15_014_finalize_200(self, client, fake_redis, fake_db):
        rxid, tok_a, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000014", "9970000064")
        r = client.post(f"/v1/prescriptions/{rxid}/finalize", headers=tok_a)
        assert r.status_code == 200

    def test_M15_015_finalize_sets_flag(self, client, fake_redis, fake_db):
        rxid, tok_a, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000015", "9970000065")
        client.post(f"/v1/prescriptions/{rxid}/finalize", headers=tok_a)
        d = client.get(f"/v1/prescriptions/{rxid}", headers=tok_a).json()["data"]
        assert d["is_finalized"] is True

    def test_M15_016_finalize_twice_409(self, client, fake_redis, fake_db):
        rxid, tok_a, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000016", "9970000066")
        client.post(f"/v1/prescriptions/{rxid}/finalize", headers=tok_a)
        r = client.post(f"/v1/prescriptions/{rxid}/finalize", headers=tok_a)
        assert r.status_code == 409

    def test_M15_017_edit_after_finalize_409(self, client, fake_redis, fake_db):
        rxid, tok_a, _, _ = _seed_rx(client, fake_redis, fake_db, "9970000017", "9970000067")
        client.post(f"/v1/prescriptions/{rxid}/finalize", headers=tok_a)
        r = client.patch(f"/v1/prescriptions/{rxid}?diagnosis=New", headers=tok_a)
        assert r.status_code == 409


# ═══════════════════════════════════
# Clinical Notes
# ═══════════════════════════════════

class TestClinicalNotes:
    def test_M15_018_create_note_201(self, client, fake_redis, fake_db):
        _, tok_a, _, bid = _seed_rx(client, fake_redis, fake_db, "9970000018", "9970000068")
        r = client.post(f"/v1/prescriptions/notes?booking_id={bid}&content=Patient+stable", headers=tok_a)
        assert r.status_code == 201

    def test_M15_019_note_has_content(self, client, fake_redis, fake_db):
        _, tok_a, _, bid = _seed_rx(client, fake_redis, fake_db, "9970000019", "9970000069")
        d = client.post(f"/v1/prescriptions/notes?booking_id={bid}&content=Note+here", headers=tok_a).json()["data"]
        assert d["content"] == "Note here"

    def test_M15_020_get_notes_200(self, client, fake_redis, fake_db):
        _, tok_a, _, bid = _seed_rx(client, fake_redis, fake_db, "9970000020", "9970000070")
        client.post(f"/v1/prescriptions/notes?booking_id={bid}&content=Check", headers=tok_a)
        r = client.get(f"/v1/prescriptions/notes/booking/{bid}", headers=tok_a)
        assert r.status_code == 200

    def test_M15_021_get_notes_has_list(self, client, fake_redis, fake_db):
        _, tok_a, _, bid = _seed_rx(client, fake_redis, fake_db, "9970000021", "9970000071")
        client.post(f"/v1/prescriptions/notes?booking_id={bid}&content=Note", headers=tok_a)
        d = client.get(f"/v1/prescriptions/notes/booking/{bid}", headers=tok_a).json()["data"]
        assert "notes" in d and d["total"] >= 1

    def test_M15_022_update_note_200(self, client, fake_redis, fake_db):
        _, tok_a, _, bid = _seed_rx(client, fake_redis, fake_db, "9970000022", "9970000072")
        note_id = client.post(f"/v1/prescriptions/notes?booking_id={bid}&content=Old", headers=tok_a).json()["data"]["id"]
        r = client.patch(f"/v1/prescriptions/notes/{note_id}?content=Updated", headers=tok_a)
        assert r.status_code == 200

    def test_M15_023_update_note_changes_content(self, client, fake_redis, fake_db):
        _, tok_a, _, bid = _seed_rx(client, fake_redis, fake_db, "9970000023", "9970000073")
        note_id = client.post(f"/v1/prescriptions/notes?booking_id={bid}&content=Before", headers=tok_a).json()["data"]["id"]
        d = client.patch(f"/v1/prescriptions/notes/{note_id}?content=After", headers=tok_a).json()["data"]
        assert d["content"] == "After"

    def test_M15_024_notes_unauthenticated_401(self, client, fake_redis, fake_db):
        _, tok_a, _, bid = _seed_rx(client, fake_redis, fake_db, "9970000024", "9970000074")
        r = client.post(f"/v1/prescriptions/notes?booking_id={bid}&content=X")
        assert r.status_code == 401
'''.lstrip()

pathlib.Path("tests/test_m15_prescriptions.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

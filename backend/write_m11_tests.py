import pathlib

code = r'''
"""
M11 Doctor Profiles & Availability — 24 test cases.

M2 owns: GET /v1/doctors, GET /v1/doctors/{id}, POST /hospitals/{id}/doctors
M11 adds: PATCH /v1/doctors/{id}, DELETE /v1/doctors/{id}, GET /v1/doctors/{id}/availability
"""
import pytest
from conftest import seed_super_admin_tokens, login_flow


def _admin(client, fake_redis, fake_db, phone="9930000001"):
    t = seed_super_admin_tokens(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}


def _create_hospital(client, tok):
    r = client.post("/v1/hospitals", json={
        "name": "Test Hospital", "address": "1 Main Street",
        "lat": 19.0, "lng": 72.8,
    }, headers=tok)
    data = r.json().get("data", {})
    return data.get("id") or (data.get("hospital") or {}).get("id")


def _create_doctor(client, tok, hospital_id, name="Dr. Smith", spec="cardiology"):
    """Use M2 endpoint to create a doctor."""
    r = client.post(
        f"/v1/hospitals/{hospital_id}/doctors",
        json={"name": name, "specialization": spec, "consultation_fee": 500},
        headers=tok,
    )
    return r


# ═════════════════════════════════════════════════════════════════════════════
# Create Doctor (via M2 endpoint)
# ═════════════════════════════════════════════════════════════════════════════

class TestCreateDoctor:
    def test_M11_001_create_doctor_201(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000001")
        hid = _create_hospital(client, tok)
        r = _create_doctor(client, tok, hid)
        assert r.status_code == 201

    def test_M11_002_create_doctor_returns_profile(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000002")
        hid = _create_hospital(client, tok)
        d = _create_doctor(client, tok, hid, name="Dr. Priya").json()["data"]
        assert d["name"] == "Dr. Priya"

    def test_M11_003_create_doctor_has_id(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000003")
        hid = _create_hospital(client, tok)
        d = _create_doctor(client, tok, hid).json()["data"]
        assert "id" in d and d["id"]

    def test_M11_004_create_doctor_patient_403(self, client, fake_redis, fake_db):
        tok_admin = _admin(client, fake_redis, fake_db, "9930000004")
        hid = _create_hospital(client, tok_admin)
        patient = login_flow(client, fake_redis, fake_db, phone="9930000099")
        tok_p = {"Authorization": "Bearer " + patient["access_token"]}
        r = client.post(f"/v1/hospitals/{hid}/doctors",
                        json={"name": "X", "specialization": "gen", "consultation_fee": 100},
                        headers=tok_p)
        assert r.status_code == 403

    def test_M11_005_create_doctor_unauthenticated_401(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000005")
        hid = _create_hospital(client, tok)
        r = client.post(f"/v1/hospitals/{hid}/doctors",
                        json={"name": "X", "specialization": "gen", "consultation_fee": 100})
        assert r.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# List & Get Doctors (via M2 endpoints)
# ═════════════════════════════════════════════════════════════════════════════

class TestGetListDoctors:
    def test_M11_006_list_doctors_200(self, client, fake_redis, fake_db):
        r = client.get("/v1/doctors")
        assert r.status_code == 200

    def test_M11_007_list_returns_list(self, client, fake_redis, fake_db):
        # M2 list_all_doctors returns a list directly
        d = client.get("/v1/doctors").json()["data"]
        assert isinstance(d, list)

    def test_M11_008_list_finds_created_doctor(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000008")
        hid = _create_hospital(client, tok)
        _create_doctor(client, tok, hid, name="Dr. Unique")
        d = client.get("/v1/doctors").json()["data"]
        names = [doc["name"] for doc in d]
        assert any("Unique" in n for n in names)

    def test_M11_009_filter_by_specialization(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000009")
        hid = _create_hospital(client, tok)
        _create_doctor(client, tok, hid, name="Dr. Cardio", spec="neurology")
        d = client.get("/v1/doctors?specialization=neurology").json()["data"]
        assert all("neurology" in doc["specialization"].lower() for doc in d)

    def test_M11_010_get_doctor_by_id_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000010")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid).json()["data"]["id"]
        r = client.get(f"/v1/doctors/{doc_id}")
        assert r.status_code == 200

    def test_M11_011_get_doctor_404_unknown(self, client, fake_redis, fake_db):
        r = client.get(f"/v1/doctors/00000000-0000-0000-0000-000000000000")
        assert r.status_code == 404

    def test_M11_012_get_doctor_has_name(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000012")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid, name="Dr. Named").json()["data"]["id"]
        d = client.get(f"/v1/doctors/{doc_id}").json()["data"]
        assert d["name"] == "Dr. Named"

    def test_M11_013_list_hospital_doctors(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000013")
        hid = _create_hospital(client, tok)
        _create_doctor(client, tok, hid, name="Dr. HospFilter")
        r = client.get(f"/v1/hospitals/{hid}/doctors")
        assert r.status_code == 200


# ═════════════════════════════════════════════════════════════════════════════
# Update Doctor (M11 PATCH)
# ═════════════════════════════════════════════════════════════════════════════

class TestUpdateDoctor:
    def test_M11_014_update_doctor_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000014")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid).json()["data"]["id"]
        r = client.patch(f"/v1/doctors/{doc_id}",
                         params={"consultation_fee": 999}, headers=tok)
        assert r.status_code == 200

    def test_M11_015_update_reflects_name_change(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000015")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid, name="Dr. Before").json()["data"]["id"]
        client.patch(f"/v1/doctors/{doc_id}", params={"name": "Dr. After"}, headers=tok)
        d = client.get(f"/v1/doctors/{doc_id}").json()["data"]
        assert d["name"] == "Dr. After"

    def test_M11_016_update_patient_403(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000016")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid).json()["data"]["id"]
        patient = login_flow(client, fake_redis, fake_db, phone="9930000098")
        tok_p = {"Authorization": "Bearer " + patient["access_token"]}
        r = client.patch(f"/v1/doctors/{doc_id}", params={"name": "X"}, headers=tok_p)
        assert r.status_code == 403

    def test_M11_017_update_unauthenticated_401(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000017")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid).json()["data"]["id"]
        r = client.patch(f"/v1/doctors/{doc_id}", params={"name": "X"})
        assert r.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# Delete Doctor (M11 DELETE)
# ═════════════════════════════════════════════════════════════════════════════

class TestDeleteDoctor:
    def test_M11_018_delete_doctor_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000018")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid).json()["data"]["id"]
        r = client.delete(f"/v1/doctors/{doc_id}", headers=tok)
        assert r.status_code == 200

    def test_M11_019_delete_returns_deleted_true(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000019")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid).json()["data"]["id"]
        d = client.delete(f"/v1/doctors/{doc_id}", headers=tok).json()["data"]
        assert d["deleted"] is True

    def test_M11_020_delete_makes_doctor_404(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000020")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid).json()["data"]["id"]
        client.delete(f"/v1/doctors/{doc_id}", headers=tok)
        r = client.get(f"/v1/doctors/{doc_id}")
        assert r.status_code == 404

    def test_M11_021_delete_patient_403(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000021")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid).json()["data"]["id"]
        patient = login_flow(client, fake_redis, fake_db, phone="9930000097")
        tok_p = {"Authorization": "Bearer " + patient["access_token"]}
        r = client.delete(f"/v1/doctors/{doc_id}", headers=tok_p)
        assert r.status_code == 403


# ═════════════════════════════════════════════════════════════════════════════
# Availability (M11 GET)
# ═════════════════════════════════════════════════════════════════════════════

class TestDoctorAvailability:
    def test_M11_022_availability_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000022")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid).json()["data"]["id"]
        r = client.get(f"/v1/doctors/{doc_id}/availability")
        assert r.status_code == 200

    def test_M11_023_availability_has_slots_list(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9930000023")
        hid = _create_hospital(client, tok)
        doc_id = _create_doctor(client, tok, hid).json()["data"]["id"]
        d = client.get(f"/v1/doctors/{doc_id}/availability").json()["data"]
        assert "slots" in d and isinstance(d["slots"], list)

    def test_M11_024_availability_404_unknown(self, client, fake_redis, fake_db):
        r = client.get("/v1/doctors/00000000-0000-0000-0000-000000000000/availability")
        assert r.status_code == 404
'''.lstrip()

pathlib.Path("tests/test_m11_doctors.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

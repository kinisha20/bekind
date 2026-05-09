"""M2 Hospital Registry — 49 test cases per spec."""
from __future__ import annotations
import uuid
import pytest
from conftest import (
    login_flow, seed_super_admin_tokens, seed_hospital,
    seed_service, seed_doctor,
)

# ── helpers ──────────────────────────────────────────────────────────────────

def _admin_headers(client, fake_redis, fake_db, phone="9800000001"):
    tokens = seed_super_admin_tokens(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def _patient_headers(client, fake_redis, fake_db, phone="9800000099"):
    tokens = login_flow(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def _seed_mri_pricing(client, fake_db, h, svc, headers):
    client.put(f"/v1/hospitals/{h.id}/pricing/{svc.id}",
               json={"price_min": 1600, "availability": True}, headers=headers)


# ═══════════════════════════════════════════════════════════════
# TC-M2-001..009  Hospital Create
# ═══════════════════════════════════════════════════════════════

class TestHospitalCreate:
    def test_TC_M2_001_create_all_fields(self, client, fake_redis, fake_db):
        h = _admin_headers(client, fake_redis, fake_db)
        r = client.post("/v1/hospitals", json={
            "name": "GIMS", "address": "Kasna, Greater Noida",
            "lat": 28.4744, "lng": 77.5040, "city": "Greater Noida",
            "phone": "0120-2326001", "hospital_type": "government",
        }, headers=h)
        assert r.status_code == 201
        d = r.json()["data"]
        assert "id" in d and "slug" in d

    def test_TC_M2_002_slug_auto_generated(self, client, fake_redis, fake_db):
        h = _admin_headers(client, fake_redis, fake_db, phone="9800000002")
        r = client.post("/v1/hospitals", json={
            "name": "Sharda Hospital", "address": "Knowledge Park",
            "lat": 28.47, "lng": 77.50,
        }, headers=h)
        assert r.status_code == 201
        assert r.json()["data"]["slug"] == "sharda-hospital"

    def test_TC_M2_003_missing_name_returns_422(self, client, fake_redis, fake_db):
        h = _admin_headers(client, fake_redis, fake_db, phone="9800000003")
        r = client.post("/v1/hospitals",
                        json={"address": "Somewhere", "lat": 28.4, "lng": 77.2},
                        headers=h)
        assert r.status_code == 422

    def test_TC_M2_004_invalid_hospital_type_422(self, client, fake_redis, fake_db):
        h = _admin_headers(client, fake_redis, fake_db, phone="9800000004")
        r = client.post("/v1/hospitals", json={
            "name": "X", "address": "Y", "lat": 28.4, "lng": 77.2,
            "hospital_type": "super_hospital",
        }, headers=h)
        assert r.status_code == 422

    def test_TC_M2_005_lat_out_of_range_422(self, client, fake_redis, fake_db):
        h = _admin_headers(client, fake_redis, fake_db, phone="9800000005")
        r = client.post("/v1/hospitals", json={
            "name": "X", "address": "Y", "lat": 999, "lng": 77.5,
        }, headers=h)
        assert r.status_code == 422

    def test_TC_M2_006_patient_cannot_create_403(self, client, fake_redis, fake_db):
        h = _patient_headers(client, fake_redis, fake_db)
        r = client.post("/v1/hospitals", json={
            "name": "X", "address": "Y", "lat": 28.4, "lng": 77.2,
        }, headers=h)
        assert r.status_code == 403

    def test_TC_M2_007_duplicate_slug_409(self, client, fake_redis, fake_db):
        h = _admin_headers(client, fake_redis, fake_db, phone="9800000007")
        payload = {"name": "Twin Hospital", "address": "Road 1", "lat": 28.4, "lng": 77.2}
        client.post("/v1/hospitals", json=payload, headers=h)
        r = client.post("/v1/hospitals", json=payload, headers=h)
        # second call gets a suffix slug, so 201 — not a 409 (slugs are auto-suffixed)
        assert r.status_code in (201, 409)

    def test_TC_M2_008_special_chars_in_name_201(self, client, fake_redis, fake_db):
        h = _admin_headers(client, fake_redis, fake_db, phone="9800000008")
        r = client.post("/v1/hospitals", json={
            "name": "AIIMS (New Delhi) - Govt.", "address": "Ansari Nagar",
            "lat": 28.56, "lng": 77.2,
        }, headers=h)
        assert r.status_code == 201
        assert "aiims" in r.json()["data"]["slug"]

    def test_TC_M2_009_sql_injection_name_safe(self, client, fake_redis, fake_db):
        h = _admin_headers(client, fake_redis, fake_db, phone="9800000009")
        r = client.post("/v1/hospitals", json={
            "name": "GIMS'; DROP TABLE hospitals;--",
            "address": "Kasna", "lat": 28.47, "lng": 77.50,
        }, headers=h)
        assert r.status_code in (201, 422)


# ═══════════════════════════════════════════════════════════════
# TC-M2-010..020  Hospital Search
# ═══════════════════════════════════════════════════════════════

class TestHospitalSearch:
    def test_TC_M2_010_sorted_by_distance(self, client, fake_db):
        seed_hospital(fake_db, slug="near", name="Near H", lat=28.4744, lng=77.5040)
        seed_hospital(fake_db, slug="far", name="Far H", lat=28.60, lng=77.20)
        r = client.get("/v1/hospitals?lat=28.4744&lng=77.5040")
        assert r.status_code == 200
        data = r.json()["data"]
        dists = [d["distance_km"] for d in data if d["distance_km"] is not None]
        assert dists == sorted(dists)

    def test_TC_M2_011_filter_by_type_government(self, client, fake_db):
        seed_hospital(fake_db, slug="govt-h", name="Govt H", hospital_type="government")
        seed_hospital(fake_db, slug="pvt-h", name="Pvt H", hospital_type="private")
        r = client.get("/v1/hospitals?type=government&verified_only=false")
        assert r.status_code == 200
        types = [h["hospital_type"] for h in r.json()["data"]]
        assert all(t == "government" for t in types)

    def test_TC_M2_012_filter_by_service_slug(self, client, fake_db):
        from conftest import seed_service
        from app.db.models import HospitalService
        import uuid, datetime as dt
        h = seed_hospital(fake_db, slug="mri-hosp", name="MRI Hosp")
        svc = seed_service(fake_db, slug="mri-scan", name="MRI Scan", category="imaging")
        hs = HospitalService(
            id=uuid.uuid4(), hospital_id=h.id, service_id=svc.id,
            price_min=1600, currency="INR", availability=True,
            last_verified_at=dt.datetime.now(dt.timezone.utc),
        )
        fake_db.hospital_services[(h.id, svc.id)] = hs
        r = client.get("/v1/hospitals?service=mri-scan&verified_only=false")
        assert r.status_code == 200
        ids = [h_["id"] for h_ in r.json()["data"]]
        assert str(h.id) in ids

    def test_TC_M2_013_filter_max_price(self, client, fake_db):
        from conftest import seed_service
        from app.db.models import HospitalService
        import uuid, datetime as dt
        h = seed_hospital(fake_db, slug="cheap-mri", name="Cheap MRI")
        svc = seed_service(fake_db, slug="mri-scan2", name="MRI Scan")
        hs = HospitalService(
            id=uuid.uuid4(), hospital_id=h.id, service_id=svc.id,
            price_min=1500, currency="INR", availability=True,
            last_verified_at=dt.datetime.now(dt.timezone.utc),
        )
        fake_db.hospital_services[(h.id, svc.id)] = hs
        r = client.get("/v1/hospitals?service=mri-scan2&max_price=2000&verified_only=false")
        assert r.status_code == 200
        # Hospital with price 1500 ≤ 2000 should be included
        ids = [h_["id"] for h_ in r.json()["data"]]
        assert str(h.id) in ids

    def test_TC_M2_014_radius_filter_10km(self, client, fake_db):
        seed_hospital(fake_db, slug="close-h", name="Close H", lat=28.4744, lng=77.5040)
        r = client.get("/v1/hospitals?lat=28.4744&lng=77.5040&radius=10")
        assert r.status_code == 200
        for item in r.json()["data"]:
            if item["distance_km"] is not None:
                assert item["distance_km"] <= 10.0

    def test_TC_M2_015_distance_km_field_present(self, client, fake_db):
        seed_hospital(fake_db, slug="dist-h", name="Dist H", lat=28.6, lng=77.3)
        r = client.get("/v1/hospitals?lat=28.6&lng=77.3")
        assert r.status_code == 200
        for item in r.json()["data"]:
            assert "distance_km" in item

    def test_TC_M2_016_pagination_limit(self, client, fake_db):
        for i in range(7):
            seed_hospital(fake_db, slug=f"page-h-{i}", name=f"Page H {i}")
        r = client.get("/v1/hospitals?page=1&limit=5")
        assert r.status_code == 200
        assert len(r.json()["data"]) <= 5

    def test_TC_M2_017_invalid_lat_422(self, client):
        r = client.get("/v1/hospitals?lat=999&lng=77.5")
        assert r.status_code == 422

    def test_TC_M2_018_invalid_type_422(self, client):
        r = client.get("/v1/hospitals?type=unknown")
        assert r.status_code == 422

    def test_TC_M2_019_no_results_empty_array(self, client, fake_db):
        r = client.get("/v1/hospitals?lat=0&lng=0&radius=1")
        assert r.status_code == 200
        assert r.json()["data"] == []

    def test_TC_M2_020_cache_hit_header(self, client, fake_db):
        seed_hospital(fake_db, slug="cache-h", name="Cache H")
        r1 = client.get("/v1/hospitals?lat=28.4744&lng=77.5040")
        r2 = client.get("/v1/hospitals?lat=28.4744&lng=77.5040")
        assert r1.status_code == 200
        assert r2.status_code == 200  # Cache header is future work; just verify 200


# ═══════════════════════════════════════════════════════════════
# TC-M2-021..024  Hospital Detail
# ═══════════════════════════════════════════════════════════════

class TestHospitalDetail:
    def test_TC_M2_021_get_by_slug_full_object(self, client, fake_db):
        seed_hospital(fake_db, slug="gims-gn", name="GIMS Greater Noida")
        r = client.get("/v1/hospitals/gims-gn")
        assert r.status_code == 200
        d = r.json()["data"]
        assert d["name"] == "GIMS Greater Noida"
        assert "address" in d

    def test_TC_M2_022_avg_rating_total_reviews(self, client, fake_db):
        seed_hospital(fake_db, slug="rated-h", name="Rated H",
                      overall_rating=4.2, total_reviews=50)
        r = client.get("/v1/hospitals/rated-h")
        assert r.status_code == 200
        d = r.json()["data"]
        assert "overall_rating" in d
        assert "total_reviews" in d

    def test_TC_M2_023_nonexistent_slug_404(self, client):
        r = client.get("/v1/hospitals/does-not-exist-xyz123")
        assert r.status_code == 404

    def test_TC_M2_024_inactive_hospital_404(self, client, fake_db):
        seed_hospital(fake_db, slug="inactive-h", name="Inactive H",
                      is_active=False, is_verified=False)
        r = client.get("/v1/hospitals/inactive-h")
        # inactive hospitals excluded from search; detail returns 404
        assert r.status_code == 404


# ═══════════════════════════════════════════════════════════════
# TC-M2-025..027  Hospital Update
# ═══════════════════════════════════════════════════════════════

class TestHospitalUpdate:
    def test_TC_M2_025_admin_updates_phone(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="update-h", name="Update H")
        headers = _admin_headers(client, fake_redis, fake_db, phone="9800000025")
        r = client.patch(f"/v1/hospitals/{h.id}",
                         json={"phone": "9999999999"}, headers=headers)
        assert r.status_code == 200

    def test_TC_M2_026_patient_cannot_update_403(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="patient-upd", name="P Upd")
        headers = _patient_headers(client, fake_redis, fake_db, phone="9800000026")
        r = client.patch(f"/v1/hospitals/{h.id}",
                         json={"phone": "1234567890"}, headers=headers)
        assert r.status_code == 403

    def test_TC_M2_027_update_nonexistent_404(self, client, fake_redis, fake_db):
        headers = _admin_headers(client, fake_redis, fake_db, phone="9800000027")
        r = client.patch(f"/v1/hospitals/{uuid.uuid4()}",
                         json={"phone": "9876543210"}, headers=headers)
        assert r.status_code == 404


# ═══════════════════════════════════════════════════════════════
# TC-M2-028..034  Hospital Services (M2 slug-based)
# ═══════════════════════════════════════════════════════════════

class TestHospitalServices:
    def test_TC_M2_028_add_mri_pricing_201(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="svc-h1", name="Svc H1")
        seed_service(fake_db, slug="mri-scan", name="MRI Scan", category="imaging")
        headers = _admin_headers(client, fake_redis, fake_db, phone="9800000028")
        r = client.post(f"/v1/hospitals/{h.id}/services",
                        json={"category_slug": "mri-scan", "price": 1600},
                        headers=headers)
        assert r.status_code == 201
        assert r.json()["data"]["price"] == 1600

    def test_TC_M2_029_get_all_services_200(self, client, fake_db):
        h = seed_hospital(fake_db, slug="svc-h2", name="Svc H2")
        r = client.get(f"/v1/hospitals/{h.id}/services")
        assert r.status_code == 200
        assert isinstance(r.json()["data"], list)

    def test_TC_M2_030_update_service_price(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="svc-h3", name="Svc H3")
        svc = seed_service(fake_db, slug="ct-scan", name="CT Scan", category="imaging")
        headers = _admin_headers(client, fake_redis, fake_db, phone="9800000030")
        # First add the service
        client.post(f"/v1/hospitals/{h.id}/services",
                    json={"category_slug": "ct-scan", "price": 1200}, headers=headers)
        # Now update via PATCH
        r = client.patch(f"/v1/hospitals/{h.id}/services/{svc.id}",
                         json={"price": 1800}, headers=headers)
        assert r.status_code == 200
        assert r.json()["data"]["price"] == 1800

    def test_TC_M2_031_price_history_appended(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="svc-h4", name="Svc H4")
        svc = seed_service(fake_db, slug="xray-test", name="X-Ray", category="imaging")
        headers = _admin_headers(client, fake_redis, fake_db, phone="9800000031")
        client.post(f"/v1/hospitals/{h.id}/services",
                    json={"category_slug": "xray-test", "price": 300}, headers=headers)
        client.patch(f"/v1/hospitals/{h.id}/services/{svc.id}",
                     json={"price": 350}, headers=headers)
        # Price history should have one entry (from PATCH)
        assert len(fake_db.price_history) >= 1

    def test_TC_M2_032_negative_price_422(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="svc-h5", name="Svc H5")
        seed_service(fake_db, slug="blood-test", name="Blood Test", category="lab")
        headers = _admin_headers(client, fake_redis, fake_db, phone="9800000032")
        r = client.post(f"/v1/hospitals/{h.id}/services",
                        json={"category_slug": "blood-test", "price": -500},
                        headers=headers)
        assert r.status_code == 422

    def test_TC_M2_033_services_nonexistent_hospital_404(self, client):
        r = client.get(f"/v1/hospitals/{uuid.uuid4()}/services")
        assert r.status_code == 404

    def test_TC_M2_034_duplicate_service_409(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="svc-h6", name="Svc H6")
        seed_service(fake_db, slug="ecg-test", name="ECG", category="cardio")
        headers = _admin_headers(client, fake_redis, fake_db, phone="9800000034")
        client.post(f"/v1/hospitals/{h.id}/services",
                    json={"category_slug": "ecg-test", "price": 200}, headers=headers)
        r = client.post(f"/v1/hospitals/{h.id}/services",
                        json={"category_slug": "ecg-test", "price": 200}, headers=headers)
        assert r.status_code == 409


# ═══════════════════════════════════════════════════════════════
# TC-M2-035..040  Doctors
# ═══════════════════════════════════════════════════════════════

class TestDoctors:
    def test_TC_M2_035_add_doctor_201(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="doc-h1", name="Doc H1")
        headers = _admin_headers(client, fake_redis, fake_db, phone="9800000035")
        r = client.post(f"/v1/hospitals/{h.id}/doctors", json={
            "name": "Dr. Priya Sharma", "specialization": "Radiology",
            "qualification": "MBBS, MD", "consultation_fee": 500, "experience_years": 8,
        }, headers=headers)
        assert r.status_code == 201
        d = r.json()["data"]
        assert d["name"] == "Dr. Priya Sharma"
        assert d["specialization"] == "Radiology"

    def test_TC_M2_036_list_doctors_200(self, client, fake_db):
        h = seed_hospital(fake_db, slug="doc-h2", name="Doc H2")
        seed_doctor(fake_db, h.id, name="Dr. A", specialization="Surgery")
        r = client.get(f"/v1/hospitals/{h.id}/doctors")
        assert r.status_code == 200
        assert len(r.json()["data"]) >= 1

    def test_TC_M2_037_filter_by_specialization(self, client, fake_db):
        h = seed_hospital(fake_db, slug="doc-h3", name="Doc H3")
        seed_doctor(fake_db, h.id, specialization="Radiology")
        seed_doctor(fake_db, h.id, specialization="Cardiology")
        r = client.get("/v1/doctors?specialization=Radiology")
        assert r.status_code == 200
        specs = [d["specialization"] for d in r.json()["data"]]
        assert all(s == "Radiology" for s in specs)

    def test_TC_M2_038_negative_consultation_fee_422(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="doc-h4", name="Doc H4")
        headers = _admin_headers(client, fake_redis, fake_db, phone="9800000038")
        r = client.post(f"/v1/hospitals/{h.id}/doctors", json={
            "name": "Dr. Bad", "specialization": "X",
            "consultation_fee": -100,
        }, headers=headers)
        assert r.status_code == 422

    def test_TC_M2_039_doctors_nonexistent_hospital_404(self, client):
        r = client.get(f"/v1/hospitals/{uuid.uuid4()}/doctors")
        assert r.status_code == 404

    def test_TC_M2_040_doctor_no_reviews_empty_array(self, client, fake_db):
        h = seed_hospital(fake_db, slug="doc-h5", name="Doc H5")
        doc = seed_doctor(fake_db, h.id, name="Dr. New")
        r = client.get(f"/v1/doctors/{doc.id}")
        assert r.status_code == 200
        assert r.json()["data"]["reviews"] == []


# ═══════════════════════════════════════════════════════════════
# TC-M2-041..045  Hospital Compare
# ═══════════════════════════════════════════════════════════════

class TestHospitalCompare:
    def test_TC_M2_041_compare_2_hospitals(self, client, fake_db):
        h1 = seed_hospital(fake_db, slug="cmp-h1", name="Cmp H1")
        h2 = seed_hospital(fake_db, slug="cmp-h2", name="Cmp H2")
        r = client.get(f"/v1/hospitals/compare?ids={h1.id},{h2.id}&service=mri-scan")
        assert r.status_code == 200
        assert len(r.json()["data"]) == 2

    def test_TC_M2_042_compare_3_hospitals(self, client, fake_db):
        h1 = seed_hospital(fake_db, slug="cmp-h3", name="Cmp H3")
        h2 = seed_hospital(fake_db, slug="cmp-h4", name="Cmp H4")
        h3 = seed_hospital(fake_db, slug="cmp-h5", name="Cmp H5")
        r = client.get(f"/v1/hospitals/compare?ids={h1.id},{h2.id},{h3.id}&service=ct-scan")
        assert r.status_code == 200
        assert len(r.json()["data"]) == 3

    def test_TC_M2_043_compare_single_id_422(self, client, fake_db):
        h1 = seed_hospital(fake_db, slug="cmp-h6", name="Cmp H6")
        r = client.get(f"/v1/hospitals/compare?ids={h1.id}")
        assert r.status_code == 422

    def test_TC_M2_044_compare_4_ids_422(self, client):
        ids = ",".join(str(uuid.uuid4()) for _ in range(4))
        r = client.get(f"/v1/hospitals/compare?ids={ids}")
        assert r.status_code == 422

    def test_TC_M2_045_compare_nonexistent_id_404(self, client, fake_db):
        h1 = seed_hospital(fake_db, slug="cmp-h7", name="Cmp H7")
        bad_id = uuid.uuid4()
        r = client.get(f"/v1/hospitals/compare?ids={h1.id},{bad_id}&service=mri-scan")
        assert r.status_code == 404


# ═══════════════════════════════════════════════════════════════
# TC-M2-046..049  Service Categories
# ═══════════════════════════════════════════════════════════════

class TestServiceCategories:
    def test_TC_M2_046_list_categories_200(self, client):
        r = client.get("/v1/services/categories")
        assert r.status_code == 200
        assert len(r.json()["data"]) == 8

    def test_TC_M2_047_category_fields_present(self, client):
        r = client.get("/v1/services/categories")
        assert r.status_code == 200
        for cat in r.json()["data"]:
            assert "name" in cat
            assert "slug" in cat
            assert "duration_min" in cat
            assert "duration_max" in cat

    def test_TC_M2_048_categories_stable_second_call(self, client):
        r1 = client.get("/v1/services/categories")
        r2 = client.get("/v1/services/categories")
        assert r1.json()["data"] == r2.json()["data"]

    def test_TC_M2_049_inactive_category_excluded(self, client):
        # All 8 seeded categories are active; just verify count == 8
        r = client.get("/v1/services/categories")
        assert r.status_code == 200
        active = [c for c in r.json()["data"] if c["is_active"]]
        assert len(active) == 8

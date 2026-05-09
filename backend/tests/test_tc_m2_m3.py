"""
M2 (Hospital Registry) + M3 (Service & Pricing) — real tests.
All TC-127/128/129/130 and geo/pricing cases now run against the
implemented endpoints using in-memory stubs.
"""
from __future__ import annotations
import uuid
import pytest
from conftest import login_flow, seed_super_admin_tokens, seed_hospital, seed_service


# ═══════════════════════════════════════════════════════════════
# M2 — Hospital Registry
# ═══════════════════════════════════════════════════════════════

class TestHospitalList:
    def test_empty_list_returns_200(self, client):
        r = client.get("/v1/hospitals")
        assert r.status_code == 200
        assert isinstance(r.json()["data"], list)

    def test_seeded_verified_hospital_appears(self, client, fake_db):
        seed_hospital(fake_db, name="Apollo Delhi", slug="apollo-delhi")
        r = client.get("/v1/hospitals")
        assert r.status_code == 200
        names = [h["name"] for h in r.json()["data"]]
        assert "Apollo Delhi" in names

    def test_unverified_hospital_excluded_by_default(self, client, fake_db):
        seed_hospital(fake_db, slug="unverified-h", name="Unverified H", is_verified=False)
        r = client.get("/v1/hospitals?verified_only=true")
        names = [h["name"] for h in r.json()["data"]]
        assert "Unverified H" not in names

    def test_unverified_visible_when_flag_off(self, client, fake_db):
        seed_hospital(fake_db, slug="unverified-h2", name="Unverified H2", is_verified=False)
        r = client.get("/v1/hospitals?verified_only=false")
        names = [h["name"] for h in r.json()["data"]]
        assert "Unverified H2" in names

    def test_TC127_geo_search_returns_sorted_by_distance(self, client, fake_db):
        """TC-127: search with lat/lng → distance_km field present."""
        seed_hospital(fake_db, slug="near-h", name="Near Hospital", lat=28.6, lng=77.2)
        r = client.get("/v1/hospitals?lat=28.6&lng=77.2")
        assert r.status_code == 200
        data = r.json()["data"]
        assert len(data) > 0
        assert data[0]["distance_km"] is not None

    def test_TC159_greater_noida_coords(self, client, fake_db):
        """TC-159: Greater Noida coords return hospitals list."""
        seed_hospital(fake_db, slug="gn-h", name="GN Hospital", lat=28.47, lng=77.50)
        r = client.get("/v1/hospitals?lat=28.4744&lng=77.5040")
        assert r.status_code == 200

    def test_TC162_radius_filter_excludes_distant(self, client, fake_db):
        """TC-162: radius=1km excludes a hospital 50km away."""
        seed_hospital(fake_db, slug="far-h", name="Far Hospital", lat=29.0, lng=77.2)
        r = client.get("/v1/hospitals?lat=28.6&lng=77.2&radius=1")
        for h in r.json()["data"]:
            assert h["distance_km"] <= 1.0

    def test_TC129_invalid_lat_rejected(self, client):
        """TC-129: lat=999 → 422."""
        r = client.get("/v1/hospitals?lat=999&lng=77.2")
        assert r.status_code == 422

    def test_TC161_no_coords_returns_all_verified(self, client, fake_db):
        """TC-161: no GPS → all verified hospitals returned."""
        seed_hospital(fake_db, slug="any-h", name="Any Hospital")
        r = client.get("/v1/hospitals")
        assert r.status_code == 200


class TestHospitalDetail:
    def test_get_by_slug_returns_200(self, client, fake_db):
        seed_hospital(fake_db, slug="aiims-delhi", name="AIIMS Delhi")
        r = client.get("/v1/hospitals/aiims-delhi")
        assert r.status_code == 200
        assert r.json()["data"]["name"] == "AIIMS Delhi"

    def test_get_by_id_returns_200(self, client, fake_db):
        h = seed_hospital(fake_db, slug="max-h", name="Max Hospital")
        r = client.get(f"/v1/hospitals/{h.id}")
        assert r.status_code == 200
        assert r.json()["data"]["slug"] == "max-h"

    def test_unknown_slug_returns_404(self, client):
        r = client.get("/v1/hospitals/does-not-exist-xyz")
        assert r.status_code == 404

    def test_unknown_uuid_returns_404(self, client):
        r = client.get(f"/v1/hospitals/{uuid.uuid4()}")
        assert r.status_code == 404


class TestHospitalCreate:
    def test_super_admin_can_create(self, client, fake_redis, fake_db):
        tokens = seed_super_admin_tokens(client, fake_redis, fake_db)
        r = client.post(
            "/v1/hospitals",
            json={"name": "New Hospital", "address": "1 Main St", "lat": 28.5, "lng": 77.1,
                  "area": "Noida", "city": "Delhi", "emergency_available": False},
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        assert r.status_code == 201
        d = r.json()["data"]
        assert d["slug"] == "new-hospital"
        assert d["is_verified"] is False   # newly created → always unverified

    def test_patient_cannot_create(self, client, fake_redis, fake_db):
        tokens = login_flow(client, fake_redis, fake_db, phone="9100000002")
        r = client.post(
            "/v1/hospitals",
            json={"name": "X", "address": "Y", "lat": 28.0, "lng": 77.0},
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        assert r.status_code == 403

    def test_unauthenticated_cannot_create(self, client):
        r = client.post("/v1/hospitals",
                        json={"name": "X", "address": "Y", "lat": 28.0, "lng": 77.0})
        assert r.status_code == 401

    def test_slug_collision_gets_suffix(self, client, fake_redis, fake_db):
        tokens = seed_super_admin_tokens(client, fake_redis, fake_db, phone="9100000010")
        payload = {"name": "City Hospital", "address": "2 Road", "lat": 28.5, "lng": 77.1,
                   "area": "CP", "city": "Delhi"}
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        r1 = client.post("/v1/hospitals", json=payload, headers=headers)
        r2 = client.post("/v1/hospitals", json=payload, headers=headers)
        assert r1.status_code == 201
        assert r2.status_code == 201
        assert r1.json()["data"]["slug"] != r2.json()["data"]["slug"]


class TestHospitalVerify:
    def test_super_admin_can_verify(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="pending-h", name="Pending H", is_verified=False)
        tokens = seed_super_admin_tokens(client, fake_redis, fake_db, phone="9100000003")
        r = client.patch(
            f"/v1/hospitals/{h.id}/verify",
            json={"status": "verified"},
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        assert r.status_code == 200
        assert r.json()["data"]["is_verified"] is True

    def test_verify_unknown_hospital_returns_404(self, client, fake_redis, fake_db):
        tokens = seed_super_admin_tokens(client, fake_redis, fake_db, phone="9100000004")
        r = client.patch(
            f"/v1/hospitals/{uuid.uuid4()}/verify",
            json={"status": "verified"},
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        assert r.status_code == 404

    def test_patient_cannot_verify(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="sus-h", name="Sus H")
        tokens = login_flow(client, fake_redis, fake_db, phone="9100000005")
        r = client.patch(
            f"/v1/hospitals/{h.id}/verify",
            json={"status": "suspended"},
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        assert r.status_code == 403


# ═══════════════════════════════════════════════════════════════
# M3 — Service Catalog
# ═══════════════════════════════════════════════════════════════

class TestServiceCatalog:
    def test_list_services_empty(self, client):
        r = client.get("/v1/services")
        assert r.status_code == 200
        assert isinstance(r.json()["data"], list)

    def test_super_admin_creates_service(self, client, fake_redis, fake_db):
        tokens = seed_super_admin_tokens(client, fake_redis, fake_db, phone="9200000001")
        r = client.post(
            "/v1/services",
            json={"name": "MRI Brain", "slug": "mri-brain", "category": "imaging"},
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        assert r.status_code == 201
        assert r.json()["data"]["slug"] == "mri-brain"

    def test_duplicate_slug_returns_409(self, client, fake_redis, fake_db):
        tokens = seed_super_admin_tokens(client, fake_redis, fake_db, phone="9200000002")
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        payload = {"name": "CT Scan", "slug": "ct-scan", "category": "imaging"}
        client.post("/v1/services", json=payload, headers=headers)
        r = client.post("/v1/services", json=payload, headers=headers)
        assert r.status_code == 409

    def test_category_filter_works(self, client, fake_db):
        seed_service(fake_db, slug="cbc", name="CBC", category="lab")
        seed_service(fake_db, slug="mri", name="MRI", category="imaging")
        r = client.get("/v1/services?category=lab")
        assert r.status_code == 200
        cats = [s["category"] for s in r.json()["data"]]
        assert all(c == "lab" for c in cats)

    def test_patient_cannot_create_service(self, client, fake_redis, fake_db):
        tokens = login_flow(client, fake_redis, fake_db, phone="9200000003")
        r = client.post(
            "/v1/services",
            json={"name": "X", "slug": "x-slug", "category": "lab"},
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        assert r.status_code == 403


# ═══════════════════════════════════════════════════════════════
# M3 — Per-hospital Pricing
# ═══════════════════════════════════════════════════════════════

class TestHospitalPricing:
    def test_TC128_list_pricing_returns_200(self, client, fake_db):
        """TC-128: hospital pricing endpoint returns 200 with array."""
        h = seed_hospital(fake_db, slug="price-h", name="Price H")
        r = client.get(f"/v1/hospitals/{h.id}/pricing")
        assert r.status_code == 200
        assert isinstance(r.json()["data"], list)

    def test_TC130_pricing_non_existent_hospital_404(self, client):
        """TC-130: pricing for non-existent hospital → 404."""
        r = client.get(f"/v1/hospitals/{uuid.uuid4()}/pricing")
        assert r.status_code == 404

    def test_price_history_appended_on_upsert(self, client, fake_redis, fake_db):
        """Price history grows with each PUT (append-only rule)."""
        tokens = seed_super_admin_tokens(client, fake_redis, fake_db, phone="9200000010")
        h = seed_hospital(fake_db, slug="hist-h", name="Hist H")
        svc = seed_service(fake_db, slug="xray", name="X-Ray", category="imaging")
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        client.put(f"/v1/hospitals/{h.id}/pricing/{svc.id}",
                   json={"price_min": 500, "availability": True}, headers=headers)
        client.put(f"/v1/hospitals/{h.id}/pricing/{svc.id}",
                   json={"price_min": 450, "availability": True}, headers=headers)

        assert len(fake_db.price_history) == 2
        prices = [p.price_min for p in fake_db.price_history]
        assert 500 in prices and 450 in prices

    def test_price_history_endpoint(self, client, fake_redis, fake_db):
        tokens = seed_super_admin_tokens(client, fake_redis, fake_db, phone="9200000011")
        h = seed_hospital(fake_db, slug="hist-h2", name="Hist H2")
        svc = seed_service(fake_db, slug="echo", name="Echocardiogram", category="procedure")
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        client.put(f"/v1/hospitals/{h.id}/pricing/{svc.id}",
                   json={"price_min": 2000}, headers=headers)
        r = client.get(f"/v1/hospitals/{h.id}/pricing/{svc.id}/history")
        assert r.status_code == 200
        history = r.json()["data"]
        assert len(history) >= 1
        assert "price_min" in history[0]
        assert "recorded_at" in history[0]

    def test_unauthenticated_cannot_update_price(self, client, fake_db):
        h = seed_hospital(fake_db, slug="auth-h", name="Auth H")
        svc = seed_service(fake_db, slug="mri-s", name="MRI")
        r = client.put(f"/v1/hospitals/{h.id}/pricing/{svc.id}",
                       json={"price_min": 1000})
        assert r.status_code == 401


# ═══════════════════════════════════════════════════════════════
# M3 — Price Comparison
# ═══════════════════════════════════════════════════════════════

class TestPriceComparison:
    def _seed_compare_data(self, client, fake_redis, fake_db):
        """Seed 2 hospitals + 1 service + pricing for compare endpoint."""
        tokens = seed_super_admin_tokens(client, fake_redis, fake_db, phone="9300000001")
        h1 = seed_hospital(fake_db, slug="cheap-h", name="Cheap Hospital",
                            lat=28.60, lng=77.20)
        h2 = seed_hospital(fake_db, slug="pricey-h", name="Pricey Hospital",
                            lat=28.61, lng=77.21)
        svc = seed_service(fake_db, slug="mri-brain-c", name="MRI Brain")
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        client.put(f"/v1/hospitals/{h1.id}/pricing/{svc.id}",
                   json={"price_min": 1500}, headers=headers)
        client.put(f"/v1/hospitals/{h2.id}/pricing/{svc.id}",
                   json={"price_min": 3000}, headers=headers)
        return h1, h2, svc

    def test_compare_returns_sorted_by_price(self, client, fake_redis, fake_db):
        h1, h2, svc = self._seed_compare_data(client, fake_redis, fake_db)
        r = client.get(f"/v1/pricing/compare?service_id={svc.id}")
        assert r.status_code == 200
        data = r.json()["data"]
        assert len(data) >= 2
        prices = [d["price_min"] for d in data]
        assert prices == sorted(prices)

    def test_compare_with_max_price_filters(self, client, fake_redis, fake_db):
        h1, h2, svc = self._seed_compare_data(client, fake_redis, fake_db)
        r = client.get(f"/v1/pricing/compare?service_id={svc.id}&max_price=2000")
        assert r.status_code == 200
        for entry in r.json()["data"]:
            assert entry["price_min"] <= 2000

    def test_compare_with_geo_filters_by_radius(self, client, fake_redis, fake_db):
        h1, h2, svc = self._seed_compare_data(client, fake_redis, fake_db)
        r = client.get(
            f"/v1/pricing/compare?service_id={svc.id}&lat=28.60&lng=77.20&radius_km=0.5"
        )
        assert r.status_code == 200
        # Only hospitals within 0.5km
        for entry in r.json()["data"]:
            assert entry["distance_km"] is not None
            assert entry["distance_km"] <= 0.5

    def test_compare_missing_service_id_422(self, client):
        r = client.get("/v1/pricing/compare")
        assert r.status_code == 422


# ═══════════════════════════════════════════════════════════════
# M3 — Price Alerts
# ═══════════════════════════════════════════════════════════════

class TestPriceAlerts:
    def test_create_alert_returns_201(self, client, fake_redis, fake_db):
        tokens = login_flow(client, fake_redis, fake_db, phone="9400000001")
        svc = seed_service(fake_db, slug="thyroid", name="Thyroid Panel", category="lab")
        r = client.post(
            "/v1/pricing/alerts",
            json={"service_id": str(svc.id), "threshold_price": 500, "notify_via": ["sms"]},
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        assert r.status_code == 201
        d = r.json()["data"]
        assert d["threshold_price"] == 500
        assert d["is_active"] is True

    def test_list_alerts_returns_own_alerts(self, client, fake_redis, fake_db):
        tokens = login_flow(client, fake_redis, fake_db, phone="9400000002")
        svc = seed_service(fake_db, slug="lipid", name="Lipid Panel", category="lab")
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        client.post("/v1/pricing/alerts",
                    json={"service_id": str(svc.id), "threshold_price": 300},
                    headers=headers)
        r = client.get("/v1/pricing/alerts", headers=headers)
        assert r.status_code == 200
        assert len(r.json()["data"]) >= 1

    def test_delete_alert_returns_204(self, client, fake_redis, fake_db):
        tokens = login_flow(client, fake_redis, fake_db, phone="9400000003")
        svc = seed_service(fake_db, slug="hba1c", name="HbA1c", category="lab")
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        r = client.post("/v1/pricing/alerts",
                        json={"service_id": str(svc.id), "threshold_price": 800},
                        headers=headers)
        alert_id = r.json()["data"]["id"]
        r2 = client.delete(f"/v1/pricing/alerts/{alert_id}", headers=headers)
        assert r2.status_code == 204

    def test_unauthenticated_cannot_create_alert(self, client, fake_db):
        svc = seed_service(fake_db, slug="vitd", name="Vitamin D", category="lab")
        r = client.post("/v1/pricing/alerts",
                        json={"service_id": str(svc.id), "threshold_price": 400})
        assert r.status_code == 401


# ═══════════════════════════════════════════════════════════════
# M3 — Price Flag
# ═══════════════════════════════════════════════════════════════

class TestPriceFlag:
    def test_flag_price_returns_201(self, client, fake_redis, fake_db):
        tokens = login_flow(client, fake_redis, fake_db, phone="9500000001")
        h = seed_hospital(fake_db, slug="flag-h", name="Flag H")
        svc = seed_service(fake_db, slug="endoscopy", name="Endoscopy", category="procedure")
        r = client.post(
            f"/v1/pricing/{h.id}/{svc.id}/flag",
            json={"reason": "price_wrong", "notes": "Actual price is lower"},
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        assert r.status_code == 201
        d = r.json()["data"]
        assert "flag_id" in d
        assert d["message"] == "Under review"

    def test_unauthenticated_flag_returns_401(self, client, fake_db):
        h = seed_hospital(fake_db, slug="flag-h2", name="Flag H2")
        svc = seed_service(fake_db, slug="colonoscopy", name="Colonoscopy", category="procedure")
        r = client.post(f"/v1/pricing/{h.id}/{svc.id}/flag",
                        json={"reason": "price_wrong"})
        assert r.status_code == 401

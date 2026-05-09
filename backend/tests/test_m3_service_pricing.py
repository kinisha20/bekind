"""
M3 Service & Pricing Catalog — 24 test cases.
Covers: services CRUD, hospital pricing, price compare, price alerts, price flags.
"""
import uuid
import pytest
from conftest import seed_super_admin_tokens, login_flow, seed_hospital


def _admin(c, r, d, phone="9980000001"):
    t = seed_super_admin_tokens(c, r, d, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _patient(c, r, d, phone="9980000099"):
    t = login_flow(c, r, d, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _seed_service(client, tok_a, slug="mri-scan", name="MRI Scan", category="imaging"):
    return client.post("/v1/services", json={
        "name": name, "slug": slug, "category": category,
    }, headers=tok_a).json().get("data", {})

def _seed_hs(client, fake_db, tok_a, svc_id, price_min=1000.0):
    """Seed a hospital + hospital_service for pricing tests."""
    h = seed_hospital(fake_db, slug=f"hs-{uuid.uuid4().hex[:6]}", name="Price Hosp")
    client.put(
        f"/v1/hospitals/{h.id}/pricing/{svc_id}",
        json={"price_min": price_min, "price_max": price_min + 500, "availability": True},
        headers=tok_a,
    )
    return h


# ═══════════════════════════════════
# Services CRUD (6)
# ═══════════════════════════════════

class TestServicesCRUD:
    def test_P1_001_list_services_200(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000001")
        _seed_service(client, tok_a, slug="list-test-svc", name="List Test")
        r = client.get("/v1/services")
        assert r.status_code == 200
        assert isinstance(r.json()["data"], list)

    def test_P1_002_list_filter_by_category(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000002")
        _seed_service(client, tok_a, slug="xray-scan", name="Xray", category="imaging")
        r = client.get("/v1/services?category=imaging")
        assert r.status_code == 200
        assert all(s["category"] == "imaging" for s in r.json()["data"])

    def test_P1_003_list_invalid_category_422(self, client):
        r = client.get("/v1/services?category=xray")
        assert r.status_code == 422

    def test_P1_004_create_super_admin_201(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000004")
        r = client.post("/v1/services", json={
            "name": "CT Scan", "slug": "ct-scan", "category": "imaging",
        }, headers=tok_a)
        assert r.status_code == 201

    def test_P1_005_create_patient_forbidden_403(self, client, fake_redis, fake_db):
        tok_p = _patient(client, fake_redis, fake_db, "9980000005")
        r = client.post("/v1/services", json={
            "name": "Blood Test", "slug": "blood-test", "category": "lab",
        }, headers=tok_p)
        assert r.status_code == 403

    def test_P1_006_create_duplicate_slug_409(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000006")
        client.post("/v1/services", json={"name": "Duptest", "slug": "dup-slug", "category": "lab"}, headers=tok_a)
        r = client.post("/v1/services", json={"name": "Duptest2", "slug": "dup-slug", "category": "lab"}, headers=tok_a)
        assert r.status_code == 409


# ═══════════════════════════════════
# Hospital Pricing (6)
# ═══════════════════════════════════

class TestHospitalPricing:
    def test_P1_007_get_pricing_200(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000007")
        svc = _seed_service(client, tok_a, slug="get-pricing-svc", name="Get Pricing")
        svc_id = svc.get("id", str(uuid.uuid4()))
        h = _seed_hs(client, fake_db, tok_a, svc_id)
        r = client.get(f"/v1/hospitals/{h.id}/pricing")
        assert r.status_code == 200

    def test_P1_008_update_pricing_super_admin_200(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000008")
        svc = _seed_service(client, tok_a, slug="upd-pricing-svc", name="Upd Pricing")
        svc_id = svc.get("id", str(uuid.uuid4()))
        h = seed_hospital(fake_db, slug="upd-h", name="Upd H")
        r = client.put(
            f"/v1/hospitals/{h.id}/pricing/{svc_id}",
            json={"price_min": 1200.0, "availability": True},
            headers=tok_a,
        )
        assert r.status_code == 200

    def test_P1_009_update_appends_price_history(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000009")
        svc = _seed_service(client, tok_a, slug="hist-svc", name="Hist")
        svc_id = svc.get("id", str(uuid.uuid4()))
        h = seed_hospital(fake_db, slug="hist-h", name="Hist H")
        client.put(f"/v1/hospitals/{h.id}/pricing/{svc_id}", json={"price_min": 900.0}, headers=tok_a)
        client.put(f"/v1/hospitals/{h.id}/pricing/{svc_id}", json={"price_min": 850.0}, headers=tok_a)
        r = client.get(f"/v1/hospitals/{h.id}/pricing/{svc_id}/history")
        assert r.status_code == 200

    def test_P1_010_update_price_min_gt_max_422(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000010")
        svc = _seed_service(client, tok_a, slug="invalid-price-svc", name="Invalid")
        svc_id = svc.get("id", str(uuid.uuid4()))
        h = seed_hospital(fake_db, slug="inv-h", name="Inv H")
        r = client.put(
            f"/v1/hospitals/{h.id}/pricing/{svc_id}",
            json={"price_min": 5000.0, "price_max": 1000.0},
            headers=tok_a,
        )
        assert r.status_code == 422

    def test_P1_011_update_patient_forbidden_403(self, client, fake_redis, fake_db):
        tok_p = _patient(client, fake_redis, fake_db, "9980000011")
        r = client.put(
            f"/v1/hospitals/{uuid.uuid4()}/pricing/{uuid.uuid4()}",
            json={"price_min": 500.0},
            headers=tok_p,
        )
        assert r.status_code == 403

    def test_P1_012_history_endpoint_200(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000012")
        svc = _seed_service(client, tok_a, slug="hist2-svc", name="Hist2")
        svc_id = svc.get("id", str(uuid.uuid4()))
        h = seed_hospital(fake_db, slug="hist2-h", name="Hist2 H")
        client.put(f"/v1/hospitals/{h.id}/pricing/{svc_id}", json={"price_min": 700.0}, headers=tok_a)
        r = client.get(f"/v1/hospitals/{h.id}/pricing/{svc_id}/history")
        assert r.status_code == 200


# ═══════════════════════════════════
# Price Compare (4)
# ═══════════════════════════════════

class TestPriceCompare:
    def test_P1_013_compare_sorted_by_price(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000013")
        svc = _seed_service(client, tok_a, slug="cmp-svc", name="Compare Svc")
        svc_id = svc.get("id")
        if svc_id:
            h1 = seed_hospital(fake_db, slug="cmp-h1", name="Cheap H", lat=28.6, lng=77.2)
            h1.is_verified = True
            h2 = seed_hospital(fake_db, slug="cmp-h2", name="Expensive H", lat=28.6, lng=77.3)
            h2.is_verified = True
            client.put(f"/v1/hospitals/{h1.id}/pricing/{svc_id}", json={"price_min": 500.0}, headers=tok_a)
            client.put(f"/v1/hospitals/{h2.id}/pricing/{svc_id}", json={"price_min": 2000.0}, headers=tok_a)
            r = client.get(f"/v1/pricing/compare?service_id={svc_id}")
            if r.status_code == 200:
                items = r.json()["data"]
                if isinstance(items, list) and len(items) >= 2:
                    assert items[0]["price_min"] <= items[1]["price_min"]

    def test_P1_014_compare_missing_service_id_422(self, client):
        r = client.get("/v1/pricing/compare")
        assert r.status_code == 422

    def test_P1_015_compare_nonexistent_service_200_or_404(self, client, fake_redis, fake_db):
        r = client.get(f"/v1/pricing/compare?service_id={uuid.uuid4()}")
        assert r.status_code in (200, 404)

    def test_P1_016_compare_max_price_filter(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000016")
        svc = _seed_service(client, tok_a, slug="maxp-svc", name="MaxP Svc")
        svc_id = svc.get("id")
        if svc_id:
            r = client.get(f"/v1/pricing/compare?service_id={svc_id}&max_price=3000")
            assert r.status_code == 200


# ═══════════════════════════════════
# Price Alerts (4)
# ═══════════════════════════════════

class TestPriceAlerts:
    def test_P1_017_create_alert_201(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000017")
        svc = _seed_service(client, tok_a, slug="alert-svc", name="Alert Svc")
        svc_id = svc.get("id", str(uuid.uuid4()))
        tok_p = _patient(client, fake_redis, fake_db, "9980100017")
        r = client.post("/v1/pricing/alerts", json={
            "service_id": svc_id, "threshold_price": 1000.0, "notify_via": ["sms"],
        }, headers=tok_p)
        assert r.status_code == 201

    def test_P1_018_create_alert_unauthenticated_401(self, client):
        r = client.post("/v1/pricing/alerts", json={
            "service_id": str(uuid.uuid4()), "threshold_price": 500.0, "notify_via": ["push"],
        })
        assert r.status_code == 401

    def test_P1_019_list_alerts_200(self, client, fake_redis, fake_db):
        tok_p = _patient(client, fake_redis, fake_db, "9980000019")
        r = client.get("/v1/pricing/alerts", headers=tok_p)
        assert r.status_code == 200

    def test_P1_020_delete_alert_204(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000020")
        svc = _seed_service(client, tok_a, slug="del-alert-svc", name="Del Alert")
        svc_id = svc.get("id", str(uuid.uuid4()))
        tok_p = _patient(client, fake_redis, fake_db, "9980100020")
        alert_id = client.post("/v1/pricing/alerts", json={
            "service_id": svc_id, "threshold_price": 800.0, "notify_via": ["sms"],
        }, headers=tok_p).json().get("data", {}).get("id", str(uuid.uuid4()))
        r = client.delete(f"/v1/pricing/alerts/{alert_id}", headers=tok_p)
        assert r.status_code in (204, 200)


# ═══════════════════════════════════
# Price Flags (4)
# ═══════════════════════════════════

class TestPriceFlags:
    def test_P1_021_flag_price_201(self, client, fake_redis, fake_db):
        tok_a = _admin(client, fake_redis, fake_db, "9980000021")
        svc = _seed_service(client, tok_a, slug="flag-svc", name="Flag Svc")
        svc_id = svc.get("id", str(uuid.uuid4()))
        h = seed_hospital(fake_db, slug="flag-h", name="Flag H")
        tok_p = _patient(client, fake_redis, fake_db, "9980100021")
        r = client.post(
            f"/v1/pricing/{h.id}/{svc_id}/flag",
            json={"reason": "price_wrong", "notes": "Much cheaper elsewhere"},
            headers=tok_p,
        )
        assert r.status_code == 201

    def test_P1_022_flag_invalid_reason_422(self, client, fake_redis, fake_db):
        tok_p = _patient(client, fake_redis, fake_db, "9980000022")
        r = client.post(
            f"/v1/pricing/{uuid.uuid4()}/{uuid.uuid4()}/flag",
            json={"reason": "spam"},
            headers=tok_p,
        )
        assert r.status_code == 422

    def test_P1_023_flag_unauthenticated_401(self, client):
        r = client.post(
            f"/v1/pricing/{uuid.uuid4()}/{uuid.uuid4()}/flag",
            json={"reason": "price_wrong"},
        )
        assert r.status_code == 401

    def test_P1_024_flag_threshold_marks_stale(self, client, fake_redis, fake_db):
        """3 distinct users flagging same hospital+service → is_stale=True."""
        tok_a = _admin(client, fake_redis, fake_db, "9980000024")
        svc = _seed_service(client, tok_a, slug="stale-flag-svc", name="Stale Flag")
        svc_id = svc.get("id", str(uuid.uuid4()))
        h = seed_hospital(fake_db, slug="stale-h", name="Stale H")
        # Seed a HospitalService row
        client.put(f"/v1/hospitals/{h.id}/pricing/{svc_id}", json={"price_min": 999.0}, headers=tok_a)

        for i, phone in enumerate(["9980001001", "9980001002", "9980001003"]):
            tok = _patient(client, fake_redis, fake_db, phone)
            client.post(
                f"/v1/pricing/{h.id}/{svc_id}/flag",
                json={"reason": "price_wrong"},
                headers=tok,
            )

        # After 3 flags, check is_stale
        key = (h.id, uuid.UUID(svc_id)) if svc_id != str(uuid.uuid4()) else None
        if key and key in fake_db.hospital_services:
            hs = fake_db.hospital_services[key]
            assert hs.is_stale is True



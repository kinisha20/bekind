import pathlib

code = r'''
"""
M7 Admin Analytics — 32 test cases.
All endpoints are GET-only, admin-only.
"""
import pytest
from conftest import seed_super_admin_tokens, login_flow


# ── fixtures ──────────────────────────────────────────────────────────────────

def _admin(client, fake_redis, fake_db, phone="9800000001"):
    t = seed_super_admin_tokens(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _patient(client, fake_redis, fake_db, phone="9800000099"):
    t = login_flow(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}


# ── helper: seed a minimal booking + payment via API ─────────────────────────

def _seed_booking(client, fake_redis, fake_db, phone: str):
    """Login, create hospital+service+slot, book, confirm payment."""
    from conftest import seed_super_admin_tokens
    import uuid, datetime

    # Create patient token
    patient = login_flow(client, fake_redis, fake_db, phone=phone)
    ptok = {"Authorization": "Bearer " + patient["access_token"]}

    # Admin creates hospital
    admin_tok = _admin(client, fake_redis, fake_db, phone="9800000010")
    h = client.post("/v1/hospitals", json={
        "name": f"Analytics Hospital {phone}",
        "city": "Mumbai",
        "state": "Maharashtra",
        "pincode": "400001",
        "address": "1 Main St",
        "phone": phone[:10],
        "email": f"{phone}@h.in",
        "category": "general",
    }, headers=admin_tok)
    if h.status_code not in (200, 201):
        return None
    hid = h.json()["data"]["id"]

    # Create service + hospital-service
    svc = client.post("/v1/services", json={"name": f"Consult {phone}", "category": "consultation"}, headers=admin_tok)
    if svc.status_code not in (200, 201):
        return None
    sid = svc.json()["data"]["id"]

    client.post(f"/v1/hospitals/{hid}/services", json={"service_id": sid, "price": 999.0}, headers=admin_tok)

    # Create slot
    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    slot = client.post("/v1/slots", json={
        "hospital_id": hid, "service_id": sid,
        "date": tomorrow, "start_time": "10:00", "end_time": "10:30",
        "max_capacity": 5,
    }, headers=admin_tok)
    if slot.status_code not in (200, 201):
        return None
    slot_id = slot.json()["data"]["id"]

    # Book
    book = client.post("/v1/bookings", json={"slot_id": slot_id}, headers=ptok)
    if book.status_code not in (200, 201):
        return None
    bid = book.json()["data"]["id"]
    return {"booking_id": bid, "hospital_id": hid}


# ═════════════════════════════════════════════════════════════════════════════
# Platform Overview
# ═════════════════════════════════════════════════════════════════════════════

class TestPlatformOverview:
    def test_M7_001_overview_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000001")
        r = client.get("/v1/admin/analytics/overview", headers=tok)
        assert r.status_code == 200

    def test_M7_002_overview_has_user_count(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000002")
        r = client.get("/v1/admin/analytics/overview", headers=tok)
        d = r.json()["data"]
        assert "total_users" in d

    def test_M7_003_overview_has_hospital_count(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000003")
        r = client.get("/v1/admin/analytics/overview", headers=tok)
        d = r.json()["data"]
        assert "total_hospitals" in d

    def test_M7_004_overview_has_revenue(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000004")
        r = client.get("/v1/admin/analytics/overview", headers=tok)
        d = r.json()["data"]
        assert "total_revenue_inr" in d

    def test_M7_005_overview_patient_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9800000099")
        r = client.get("/v1/admin/analytics/overview", headers=tok)
        assert r.status_code == 403

    def test_M7_006_overview_unauthenticated_401(self, client):
        r = client.get("/v1/admin/analytics/overview")
        assert r.status_code == 401

    def test_M7_007_overview_counts_non_negative(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000007")
        d = client.get("/v1/admin/analytics/overview", headers=tok).json()["data"]
        assert d["total_users"] >= 0
        assert d["total_hospitals"] >= 0
        assert d["total_bookings"] >= 0
        assert d["total_revenue_inr"] >= 0.0

    def test_M7_008_overview_has_reviews_count(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000008")
        d = client.get("/v1/admin/analytics/overview", headers=tok).json()["data"]
        assert "total_reviews" in d


# ═════════════════════════════════════════════════════════════════════════════
# Booking Trends
# ═════════════════════════════════════════════════════════════════════════════

class TestBookingTrends:
    def test_M7_009_trends_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000009")
        r = client.get("/v1/admin/analytics/booking-trends", headers=tok)
        assert r.status_code == 200

    def test_M7_010_trends_returns_list(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000010")
        r = client.get("/v1/admin/analytics/booking-trends", headers=tok)
        assert isinstance(r.json()["data"], list)

    def test_M7_011_trends_default_7_days(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000011")
        r = client.get("/v1/admin/analytics/booking-trends", headers=tok)
        assert len(r.json()["data"]) == 7

    def test_M7_012_trends_custom_days(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000012")
        r = client.get("/v1/admin/analytics/booking-trends?days=14", headers=tok)
        assert len(r.json()["data"]) == 14

    def test_M7_013_trends_each_row_has_date_and_bookings(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000013")
        rows = client.get("/v1/admin/analytics/booking-trends", headers=tok).json()["data"]
        for row in rows:
            assert "date" in row and "bookings" in row and "revenue" in row

    def test_M7_014_trends_patient_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9800000099")
        r = client.get("/v1/admin/analytics/booking-trends", headers=tok)
        assert r.status_code == 403

    def test_M7_015_trends_unauthenticated_401(self, client):
        r = client.get("/v1/admin/analytics/booking-trends")
        assert r.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# Top Hospitals
# ═════════════════════════════════════════════════════════════════════════════

class TestTopHospitals:
    def test_M7_016_top_hospitals_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000016")
        r = client.get("/v1/admin/analytics/top-hospitals", headers=tok)
        assert r.status_code == 200

    def test_M7_017_top_hospitals_returns_list(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000017")
        r = client.get("/v1/admin/analytics/top-hospitals", headers=tok)
        assert isinstance(r.json()["data"], list)

    def test_M7_018_top_hospitals_by_revenue(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000018")
        r = client.get("/v1/admin/analytics/top-hospitals?by=revenue", headers=tok)
        assert r.status_code == 200

    def test_M7_019_top_hospitals_limit_param(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000019")
        r = client.get("/v1/admin/analytics/top-hospitals?limit=3", headers=tok)
        assert len(r.json()["data"]) <= 3

    def test_M7_020_top_hospitals_patient_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9800000099")
        r = client.get("/v1/admin/analytics/top-hospitals", headers=tok)
        assert r.status_code == 403

    def test_M7_021_top_hospitals_row_schema(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000021")
        rows = client.get("/v1/admin/analytics/top-hospitals", headers=tok).json()["data"]
        for row in rows:
            assert "hospital_id" in row
            assert "bookings" in row
            assert "revenue_inr" in row


# ═════════════════════════════════════════════════════════════════════════════
# Revenue
# ═════════════════════════════════════════════════════════════════════════════

class TestRevenue:
    def test_M7_022_revenue_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000022")
        r = client.get("/v1/admin/analytics/revenue", headers=tok)
        assert r.status_code == 200

    def test_M7_023_revenue_has_total(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000023")
        d = client.get("/v1/admin/analytics/revenue", headers=tok).json()["data"]
        assert "total_inr" in d and "breakdown" in d

    def test_M7_024_revenue_patient_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9800000099")
        r = client.get("/v1/admin/analytics/revenue", headers=tok)
        assert r.status_code == 403

    def test_M7_025_revenue_unauthenticated_401(self, client):
        r = client.get("/v1/admin/analytics/revenue")
        assert r.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# Review Sentiment
# ═════════════════════════════════════════════════════════════════════════════

class TestReviewSentiment:
    def test_M7_026_sentiment_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000026")
        r = client.get("/v1/admin/analytics/review-sentiment", headers=tok)
        assert r.status_code == 200

    def test_M7_027_sentiment_schema(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000027")
        d = client.get("/v1/admin/analytics/review-sentiment", headers=tok).json()["data"]
        assert "total_reviews" in d
        assert "average_rating" in d
        assert "moderation_funnel" in d

    def test_M7_028_sentiment_patient_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9800000099")
        r = client.get("/v1/admin/analytics/review-sentiment", headers=tok)
        assert r.status_code == 403


# ═════════════════════════════════════════════════════════════════════════════
# User Growth
# ═════════════════════════════════════════════════════════════════════════════

class TestUserGrowth:
    def test_M7_029_user_growth_200(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000029")
        r = client.get("/v1/admin/analytics/user-growth", headers=tok)
        assert r.status_code == 200

    def test_M7_030_user_growth_returns_list(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000030")
        r = client.get("/v1/admin/analytics/user-growth", headers=tok)
        assert isinstance(r.json()["data"], list)

    def test_M7_031_user_growth_default_30_days(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9800000031")
        r = client.get("/v1/admin/analytics/user-growth", headers=tok)
        assert len(r.json()["data"]) == 30

    def test_M7_032_user_growth_patient_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9800000099")
        r = client.get("/v1/admin/analytics/user-growth", headers=tok)
        assert r.status_code == 403
'''.lstrip()

import pathlib
pathlib.Path("tests/test_m7_analytics.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

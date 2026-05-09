import pathlib      

code = r'''
import uuid, pytest
from conftest import (
    login_flow, seed_super_admin_tokens, seed_hospital, seed_slot, seed_doctor,
)

def _tok(client, fake_redis, fake_db, phone):
    t = login_flow(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}, uuid.UUID(t["user"]["id"])

def _admin_tok(client, fake_redis, fake_db, phone):
    t = seed_super_admin_tokens(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _completed_booking(client, fake_redis, fake_db, phone):
    """Login, book slot, mark booking COMPLETED. Returns (headers, booking_id, hospital_id)."""
    from app.db.models import BookingStatus
    h = seed_hospital(fake_db, slug=f"rv-{phone[-4:]}", name=f"RV{phone[-4:]}")
    slot = seed_slot(fake_db, h.id)
    tok, uid = _tok(client, fake_redis, fake_db, phone=phone)
    rb = client.post("/v1/appointments", json={
        "slot_id": str(slot.id), "hospital_id": str(h.id),
        "patient_name": "Reviewer", "patient_age": 28,
        "patient_phone": "9876543210", "patient_gender": "female",
    }, headers=tok)
    assert rb.status_code == 201, rb.text
    bid = rb.json()["data"]["id"]
    # Manually mark completed
    fake_db.bookings_by_id[uuid.UUID(bid)].status = BookingStatus.COMPLETED
    return tok, bid, str(h.id)


class TestSubmitReview:
    def test_M5_001_submit_review_201(self, client, fake_redis, fake_db):
        tok, bid, hid = _completed_booking(client, fake_redis, fake_db, "9500000001")
        r = client.post("/v1/reviews", json={
            "booking_id": bid, "rating": 5,
            "title": "Excellent!", "body": "Great service.",
        }, headers=tok)
        assert r.status_code == 201
        d = r.json()["data"]
        assert d["rating"] == 5
        assert d["moderation_status"] == "pending_moderation"

    def test_M5_002_pending_moderation_by_default(self, client, fake_redis, fake_db):
        tok, bid, hid = _completed_booking(client, fake_redis, fake_db, "9500000002")
        r = client.post("/v1/reviews", json={"booking_id": bid, "rating": 4}, headers=tok)
        assert r.json()["data"]["moderation_status"] == "pending_moderation"

    def test_M5_003_not_completed_booking_400(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="rv003", name="RV003")
        slot = seed_slot(fake_db, h.id)
        tok, uid = _tok(client, fake_redis, fake_db, phone="9500000003")
        rb = client.post("/v1/appointments", json={
            "slot_id": str(slot.id), "hospital_id": str(h.id),
            "patient_name": "T", "patient_age": 22,
            "patient_phone": "9876543210", "patient_gender": "male",
        }, headers=tok)
        bid = rb.json()["data"]["id"]
        r = client.post("/v1/reviews", json={"booking_id": bid, "rating": 3}, headers=tok)
        assert r.status_code == 400

    def test_M5_004_idor_other_booking_403(self, client, fake_redis, fake_db):
        tok1, bid1, hid1 = _completed_booking(client, fake_redis, fake_db, "9500000004")
        tok2, uid2 = _tok(client, fake_redis, fake_db, phone="9500000005")
        r = client.post("/v1/reviews", json={"booking_id": bid1, "rating": 3}, headers=tok2)
        assert r.status_code == 403

    def test_M5_005_duplicate_review_409(self, client, fake_redis, fake_db):
        tok, bid, hid = _completed_booking(client, fake_redis, fake_db, "9500000006")
        client.post("/v1/reviews", json={"booking_id": bid, "rating": 4}, headers=tok)
        r = client.post("/v1/reviews", json={"booking_id": bid, "rating": 5}, headers=tok)
        assert r.status_code == 409

    def test_M5_006_rating_zero_400(self, client, fake_redis, fake_db):
        tok, bid, hid = _completed_booking(client, fake_redis, fake_db, "9500000007")
        r = client.post("/v1/reviews", json={"booking_id": bid, "rating": 0}, headers=tok)
        assert r.status_code == 400

    def test_M5_007_rating_6_400(self, client, fake_redis, fake_db):
        tok, bid, hid = _completed_booking(client, fake_redis, fake_db, "9500000008")
        r = client.post("/v1/reviews", json={"booking_id": bid, "rating": 6}, headers=tok)
        assert r.status_code == 400

    def test_M5_008_unauthenticated_401(self, client, fake_db):
        r = client.post("/v1/reviews", json={"booking_id": str(uuid.uuid4()), "rating": 4})
        assert r.status_code == 401

    def test_M5_009_review_with_doctor_id(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="rv009", name="RV009")
        doc = seed_doctor(fake_db, h.id, name="Dr. Test")
        slot = seed_slot(fake_db, h.id)
        tok, uid = _tok(client, fake_redis, fake_db, phone="9500000009")
        from app.db.models import BookingStatus
        rb = client.post("/v1/appointments", json={
            "slot_id": str(slot.id), "hospital_id": str(h.id),
            "patient_name": "T", "patient_age": 22,
            "patient_phone": "9876543210", "patient_gender": "male",
        }, headers=tok)
        bid = rb.json()["data"]["id"]
        fake_db.bookings_by_id[uuid.UUID(bid)].status = BookingStatus.COMPLETED
        r = client.post("/v1/reviews", json={
            "booking_id": bid, "rating": 5, "doctor_id": str(doc.id)
        }, headers=tok)
        assert r.status_code == 201
        assert r.json()["data"]["doctor_id"] == str(doc.id)

    def test_M5_010_nonexistent_booking_404(self, client, fake_redis, fake_db):
        tok, uid = _tok(client, fake_redis, fake_db, phone="9500000010")
        r = client.post("/v1/reviews", json={
            "booking_id": str(uuid.uuid4()), "rating": 4
        }, headers=tok)
        assert r.status_code == 404


class TestListReviews:
    def _approved_review(self, client, fake_redis, fake_db, phone):
        tok, bid, hid = _completed_booking(client, fake_redis, fake_db, phone)
        client.post("/v1/reviews", json={"booking_id": bid, "rating": 4}, headers=tok)
        # Find and approve
        rev = next(iter(fake_db.reviews_by_id.values()))
        from app.db.models import ReviewModerationStatus
        rev.moderation_status = ReviewModerationStatus.APPROVED
        return hid

    def test_M5_011_list_approved_only(self, client, fake_redis, fake_db):
        hid = self._approved_review(client, fake_redis, fake_db, "9500000011")
        r = client.get(f"/v1/hospitals/{hid}/reviews")
        assert r.status_code == 200
        assert all(rv["moderation_status"] == "approved" for rv in r.json()["data"])

    def test_M5_012_pending_excluded_by_default(self, client, fake_redis, fake_db):
        tok, bid, hid = _completed_booking(client, fake_redis, fake_db, "9500000012")
        client.post("/v1/reviews", json={"booking_id": bid, "rating": 3}, headers=tok)
        r = client.get(f"/v1/hospitals/{hid}/reviews")
        assert r.status_code == 200
        # Pending review should not appear
        assert len(r.json()["data"]) == 0

    def test_M5_013_all_reviews_with_approved_false(self, client, fake_redis, fake_db):
        tok, bid, hid = _completed_booking(client, fake_redis, fake_db, "9500000013")
        client.post("/v1/reviews", json={"booking_id": bid, "rating": 3}, headers=tok)
        r = client.get(f"/v1/hospitals/{hid}/reviews?approved_only=false")
        assert r.status_code == 200
        assert len(r.json()["data"]) >= 1

    def test_M5_014_hospital_not_found_404(self, client):
        r = client.get(f"/v1/hospitals/{uuid.uuid4()}/reviews")
        assert r.status_code == 404

    def test_M5_015_doctor_reviews_empty(self, client, fake_db):
        h = seed_hospital(fake_db, slug="rv015", name="RV015")
        doc = seed_doctor(fake_db, h.id)
        r = client.get(f"/v1/doctors/{doc.id}/reviews")
        assert r.status_code == 200
        assert r.json()["data"] == []

    def test_M5_016_doctor_not_found_404(self, client):
        r = client.get(f"/v1/doctors/{uuid.uuid4()}/reviews")
        assert r.status_code == 404


class TestModerateReview:
    def _submit_review(self, client, fake_redis, fake_db, phone):
        tok, bid, hid = _completed_booking(client, fake_redis, fake_db, phone)
        r = client.post("/v1/reviews", json={"booking_id": bid, "rating": 4}, headers=tok)
        return r.json()["data"]["id"], hid

    def test_M5_017_approve_200(self, client, fake_redis, fake_db):
        rid, hid = self._submit_review(client, fake_redis, fake_db, "9500000017")
        atk = _admin_tok(client, fake_redis, fake_db, phone="9500001017")
        r = client.patch(f"/v1/reviews/{rid}/moderate",
                         json={"status": "approved"}, headers=atk)
        assert r.status_code == 200
        assert r.json()["data"]["moderation_status"] == "approved"

    def test_M5_018_rating_recomputed_on_approve(self, client, fake_redis, fake_db):
        rid, hid = self._submit_review(client, fake_redis, fake_db, "9500000018")
        atk = _admin_tok(client, fake_redis, fake_db, phone="9500001018")
        client.patch(f"/v1/reviews/{rid}/moderate",
                     json={"status": "approved"}, headers=atk)
        hospital = list(fake_db.hospitals_by_id.values())
        h = next((h for h in hospital if str(h.id) == hid), None)
        assert h is not None
        assert h.overall_rating == 4.0
        assert h.total_reviews == 1

    def test_M5_019_reject_200(self, client, fake_redis, fake_db):
        rid, hid = self._submit_review(client, fake_redis, fake_db, "9500000019")
        atk = _admin_tok(client, fake_redis, fake_db, phone="9500001019")
        r = client.patch(f"/v1/reviews/{rid}/moderate",
                         json={"status": "rejected"}, headers=atk)
        assert r.status_code == 200
        assert r.json()["data"]["moderation_status"] == "rejected"

    def test_M5_020_patient_cannot_moderate_403(self, client, fake_redis, fake_db):
        rid, hid = self._submit_review(client, fake_redis, fake_db, "9500000020")
        tok, uid = _tok(client, fake_redis, fake_db, phone="9500000020")
        r = client.patch(f"/v1/reviews/{rid}/moderate",
                         json={"status": "approved"}, headers=tok)
        assert r.status_code == 403

    def test_M5_021_invalid_status_400(self, client, fake_redis, fake_db):
        rid, hid = self._submit_review(client, fake_redis, fake_db, "9500000021")
        atk = _admin_tok(client, fake_redis, fake_db, phone="9500001021")
        r = client.patch(f"/v1/reviews/{rid}/moderate",
                         json={"status": "super_approved"}, headers=atk)
        assert r.status_code == 400

    def test_M5_022_moderate_nonexistent_404(self, client, fake_redis, fake_db):
        atk = _admin_tok(client, fake_redis, fake_db, phone="9500001022")
        r = client.patch(f"/v1/reviews/{uuid.uuid4()}/moderate",
                         json={"status": "approved"}, headers=atk)
        assert r.status_code == 404


class TestDeleteReview:
    def _make_review(self, client, fake_redis, fake_db, phone):
        tok, bid, hid = _completed_booking(client, fake_redis, fake_db, phone)
        r = client.post("/v1/reviews", json={"booking_id": bid, "rating": 5}, headers=tok)
        return tok, r.json()["data"]["id"]

    def test_M5_023_delete_own_review_200(self, client, fake_redis, fake_db):
        tok, rid = self._make_review(client, fake_redis, fake_db, "9500000023")
        r = client.delete(f"/v1/reviews/{rid}", headers=tok)
        assert r.status_code == 200
        assert r.json()["data"]["deleted"] is True

    def test_M5_024_soft_delete_not_visible(self, client, fake_redis, fake_db):
        tok, rid = self._make_review(client, fake_redis, fake_db, "9500000024")
        client.delete(f"/v1/reviews/{rid}", headers=tok)
        assert not fake_db.reviews_by_id[uuid.UUID(rid)].is_active

    def test_M5_025_delete_idor_403(self, client, fake_redis, fake_db):
        tok1, rid = self._make_review(client, fake_redis, fake_db, "9500000025")
        tok2, uid2 = _tok(client, fake_redis, fake_db, phone="9500000026")
        r = client.delete(f"/v1/reviews/{rid}", headers=tok2)
        assert r.status_code == 403

    def test_M5_026_delete_nonexistent_404(self, client, fake_redis, fake_db):
        tok, uid = _tok(client, fake_redis, fake_db, phone="9500000027")
        r = client.delete(f"/v1/reviews/{uuid.uuid4()}", headers=tok)
        assert r.status_code == 404

    def test_M5_027_unauthenticated_delete_401(self, client):
        r = client.delete(f"/v1/reviews/{uuid.uuid4()}")
        assert r.status_code == 401
'''.lstrip()

pathlib.Path("tests/test_m5_reviews.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

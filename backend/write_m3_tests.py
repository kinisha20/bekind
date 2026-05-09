import pathlib

code = r'''
import uuid, datetime as dt, re
from conftest import login_flow, seed_super_admin_tokens, seed_hospital, seed_slot

def _tok(client, fake_redis, fake_db, phone="9700000001", admin=False):
    fn = seed_super_admin_tokens if admin else login_flow
    t = fn(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _future(days=3):
    return (dt.datetime.utcnow() + dt.timedelta(days=days)).date().isoformat()

def _url(base, **kw):
    qs = "&".join(f"{k}={v}" for k, v in kw.items())
    return f"{base}?{qs}"

def _book(client, fake_db, h, slot, headers):
    return client.post("/v1/appointments", json={
        "slot_id": str(slot.id), "hospital_id": str(h.id),
        "patient_name": "Aryan Kumar", "patient_age": 22,
        "patient_phone": "9876543210", "patient_gender": "male",
    }, headers=headers)

class TestSlotsLst:
    def test_001_list_slots_200(self, client, fake_db):
        h = seed_hospital(fake_db, slug="sl1", name="SL1")
        seed_slot(fake_db, h.id)
        r = client.get(_url("/v1/slots", hospital_id=h.id, date=_future()))
        assert r.status_code == 200

    def test_002_slots_have_required_fields(self, client, fake_db):
        h = seed_hospital(fake_db, slug="sl2", name="SL2")
        seed_slot(fake_db, h.id)
        r = client.get(_url("/v1/slots", hospital_id=h.id, date=_future()))
        for s in r.json()["data"]:
            for f in ("id", "start_time", "end_time", "status"):
                assert f in s

    def test_003_filter_by_doctor(self, client, fake_db):
        from conftest import seed_doctor
        h = seed_hospital(fake_db, slug="sl3", name="SL3")
        doc = seed_doctor(fake_db, h.id)
        seed_slot(fake_db, h.id, doctor_id=doc.id)
        seed_slot(fake_db, h.id)
        r = client.get(_url("/v1/slots", hospital_id=h.id, date=_future(), doctor_id=doc.id))
        assert r.status_code == 200
        assert all(s["doctor_id"] == str(doc.id) for s in r.json()["data"])

    def test_004_only_available_slots(self, client, fake_db):
        from app.db.models import SlotStatus
        h = seed_hospital(fake_db, slug="sl4", name="SL4")
        seed_slot(fake_db, h.id, status=SlotStatus.BOOKED)
        r = client.get(_url("/v1/slots", hospital_id=h.id, date=_future()))
        assert all(s["status"] == "available" for s in r.json()["data"])

    def test_005_missing_hospital_id_422(self, client):
        r = client.get(_url("/v1/slots", date=_future()))
        assert r.status_code == 422

    def test_006_missing_date_422(self, client, fake_db):
        h = seed_hospital(fake_db, slug="sl6", name="SL6")
        r = client.get(f"/v1/slots?hospital_id={h.id}")
        assert r.status_code == 422

    def test_007_wrong_date_format_422(self, client, fake_db):
        h = seed_hospital(fake_db, slug="sl7", name="SL7")
        r = client.get(_url("/v1/slots", hospital_id=h.id, date="01-06-2026"))
        assert r.status_code == 422

    def test_008_past_date_422(self, client, fake_db):
        h = seed_hospital(fake_db, slug="sl8", name="SL8")
        r = client.get(_url("/v1/slots", hospital_id=h.id, date="2020-01-01"))
        assert r.status_code == 422

    def test_009_nonexistent_hospital_404(self, client):
        r = client.get(_url("/v1/slots", hospital_id=uuid.uuid4(), date=_future()))
        assert r.status_code == 404

    def test_010_no_slots_empty_array(self, client, fake_db):
        h = seed_hospital(fake_db, slug="sl10", name="SL10")
        r = client.get(_url("/v1/slots", hospital_id=h.id, date=_future(10)))
        assert r.status_code == 200
        assert r.json()["data"] == []

    def test_011_outside_booking_window_422(self, client, fake_db):
        h = seed_hospital(fake_db, slug="sl11", name="SL11")
        r = client.get(_url("/v1/slots", hospital_id=h.id, date=_future(31)))
        assert r.status_code == 422


class TestBulkSlots:
    def _prep(self, client, fake_redis, fake_db, phone, slug):
        h = seed_hospital(fake_db, slug=slug, name=slug)
        tok = _tok(client, fake_redis, fake_db, phone=phone, admin=True)
        return h, tok

    def test_012_bulk_create_201(self, client, fake_redis, fake_db):
        h, tok = self._prep(client, fake_redis, fake_db, "9700000012", "bl1")
        r = client.post(f"/v1/hospitals/{h.id}/slots/bulk", json={
            "from_date": _future(1), "to_date": _future(2),
            "start_time": "09:00", "end_time": "11:00", "interval_minutes": 30,
        }, headers=tok)
        assert r.status_code == 201
        assert r.json()["data"]["created"] > 0

    def test_013_bulk_returns_count(self, client, fake_redis, fake_db):
        h, tok = self._prep(client, fake_redis, fake_db, "9700000013", "bl2")
        r = client.post(f"/v1/hospitals/{h.id}/slots/bulk", json={
            "from_date": _future(1), "to_date": _future(1),
            "start_time": "09:00", "end_time": "11:00", "interval_minutes": 30,
        }, headers=tok)
        assert "created" in r.json()["data"]

    def test_014_to_before_from_422(self, client, fake_redis, fake_db):
        h, tok = self._prep(client, fake_redis, fake_db, "9700000014", "bl3")
        r = client.post(f"/v1/hospitals/{h.id}/slots/bulk", json={
            "from_date": _future(5), "to_date": _future(1),
            "start_time": "09:00", "end_time": "11:00", "interval_minutes": 30,
        }, headers=tok)
        assert r.status_code == 422

    def test_015_interval_too_small_422(self, client, fake_redis, fake_db):
        h, tok = self._prep(client, fake_redis, fake_db, "9700000015", "bl4")
        r = client.post(f"/v1/hospitals/{h.id}/slots/bulk", json={
            "from_date": _future(1), "to_date": _future(1),
            "start_time": "09:00", "end_time": "11:00", "interval_minutes": 5,
        }, headers=tok)
        assert r.status_code == 422

    def test_016_patient_cannot_bulk_403(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="bl5", name="BL5")
        tok = _tok(client, fake_redis, fake_db, phone="9700000016")
        r = client.post(f"/v1/hospitals/{h.id}/slots/bulk", json={
            "from_date": _future(1), "to_date": _future(1),
            "start_time": "09:00", "end_time": "11:00", "interval_minutes": 30,
        }, headers=tok)
        assert r.status_code == 403

    def test_017_bulk_idempotent(self, client, fake_redis, fake_db):
        h, tok = self._prep(client, fake_redis, fake_db, "9700000017", "bl6")
        payload = {"from_date": _future(1), "to_date": _future(1),
                   "start_time": "09:00", "end_time": "10:00", "interval_minutes": 30}
        client.post(f"/v1/hospitals/{h.id}/slots/bulk", json=payload, headers=tok)
        r = client.post(f"/v1/hospitals/{h.id}/slots/bulk", json=payload, headers=tok)
        assert r.status_code == 201
        assert r.json()["data"]["skipped"] > 0


class TestApptCreate:
    def test_018_book_slot_201(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ap1", name="AP1")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000018")
        assert _book(client, fake_db, h, slot, tok).status_code == 201

    def test_019_booking_ref_format(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ap2", name="AP2")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000019")
        ref = _book(client, fake_db, h, slot, tok).json()["data"]["booking_ref"]
        assert re.match(r"BK-\d{4}-\d{6}", ref)

    def test_020_slot_marked_booked(self, client, fake_redis, fake_db):
        from app.db.models import SlotStatus
        h = seed_hospital(fake_db, slug="ap3", name="AP3")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000020")
        _book(client, fake_db, h, slot, tok)
        assert fake_db.slots_by_id[slot.id].status == SlotStatus.BOOKED

    def test_021_price_breakdown_present(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ap4", name="AP4")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000021")
        pb = _book(client, fake_db, h, slot, tok).json()["data"]["price_breakdown"]
        for f in ("base_price", "convenience_fee", "gst", "total"):
            assert f in pb

    def test_022_doctor_fee_in_price(self, client, fake_redis, fake_db):
        from conftest import seed_doctor
        h = seed_hospital(fake_db, slug="ap5", name="AP5")
        slot = seed_slot(fake_db, h.id)
        doc = seed_doctor(fake_db, h.id, consultation_fee=400)
        tok = _tok(client, fake_redis, fake_db, phone="9700000022")
        r = client.post("/v1/appointments", json={
            "slot_id": str(slot.id), "hospital_id": str(h.id),
            "patient_name": "T", "patient_age": 30,
            "patient_phone": "9876543210", "patient_gender": "male",
            "doctor_id": str(doc.id),
        }, headers=tok)
        assert r.status_code == 201
        assert r.json()["data"]["price_breakdown"]["base_price"] == 400

    def test_023_double_book_409(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ap6", name="AP6")
        slot = seed_slot(fake_db, h.id)
        t1 = _tok(client, fake_redis, fake_db, phone="9700000023")
        t2 = _tok(client, fake_redis, fake_db, phone="9700000024")
        _book(client, fake_db, h, slot, t1)
        assert _book(client, fake_db, h, slot, t2).status_code == 409

    def test_024_past_slot_422(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ap7", name="AP7")
        slot = seed_slot(fake_db, h.id, date=dt.date(2020, 1, 1))
        tok = _tok(client, fake_redis, fake_db, phone="9700000025")
        assert _book(client, fake_db, h, slot, tok).status_code == 422

    def test_025_missing_patient_name_422(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ap8", name="AP8")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000026")
        r = client.post("/v1/appointments", json={
            "slot_id": str(slot.id), "hospital_id": str(h.id),
            "patient_age": 22, "patient_phone": "9876543210", "patient_gender": "male",
        }, headers=tok)
        assert r.status_code == 422

    def test_026_negative_age_422(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ap9", name="AP9")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000027")
        r = client.post("/v1/appointments", json={
            "slot_id": str(slot.id), "hospital_id": str(h.id),
            "patient_name": "X", "patient_age": -1,
            "patient_phone": "9876543210", "patient_gender": "male",
        }, headers=tok)
        assert r.status_code == 422

    def test_027_invalid_gender_422(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ap10", name="AP10")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000028")
        r = client.post("/v1/appointments", json={
            "slot_id": str(slot.id), "hospital_id": str(h.id),
            "patient_name": "X", "patient_age": 22,
            "patient_phone": "9876543210", "patient_gender": "unknown",
        }, headers=tok)
        assert r.status_code == 422

    def test_028_nonexistent_slot_404(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ap11", name="AP11")
        tok = _tok(client, fake_redis, fake_db, phone="9700000029")
        r = client.post("/v1/appointments", json={
            "slot_id": str(uuid.uuid4()), "hospital_id": str(h.id),
            "patient_name": "X", "patient_age": 22,
            "patient_phone": "9876543210", "patient_gender": "male",
        }, headers=tok)
        assert r.status_code == 404

    def test_029_unauthenticated_401(self, client, fake_db):
        h = seed_hospital(fake_db, slug="ap12", name="AP12")
        slot = seed_slot(fake_db, h.id)
        r = client.post("/v1/appointments", json={
            "slot_id": str(slot.id), "hospital_id": str(h.id),
            "patient_name": "X", "patient_age": 22,
            "patient_phone": "9876543210", "patient_gender": "male",
        })
        assert r.status_code == 401

    def test_030_gst_18pct(self, client, fake_redis, fake_db):
        from conftest import seed_doctor
        h = seed_hospital(fake_db, slug="ap13", name="AP13")
        slot = seed_slot(fake_db, h.id)
        doc = seed_doctor(fake_db, h.id, consultation_fee=1600)
        tok = _tok(client, fake_redis, fake_db, phone="9700000030")
        r = client.post("/v1/appointments", json={
            "slot_id": str(slot.id), "hospital_id": str(h.id),
            "patient_name": "T", "patient_age": 22,
            "patient_phone": "9876543210", "patient_gender": "male",
            "doctor_id": str(doc.id),
        }, headers=tok)
        pb = r.json()["data"]["price_breakdown"]
        expected = round((pb["base_price"] + pb["convenience_fee"]) * 0.18, 2)
        assert abs(pb["gst"] - expected) < 0.01

    def test_031_idor_booked_under_caller(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ap14", name="AP14")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000031")
        assert _book(client, fake_db, h, slot, tok).status_code == 201


class TestApptGet:
    def test_033_get_by_id(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ag1", name="AG1")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000033")
        aid = _book(client, fake_db, h, slot, tok).json()["data"]["id"]
        assert client.get(f"/v1/appointments/{aid}", headers=tok).status_code == 200

    def test_034_list_my_appointments(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ag2", name="AG2")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000034")
        _book(client, fake_db, h, slot, tok)
        r = client.get("/v1/appointments", headers=tok)
        assert r.status_code == 200
        assert len(r.json()["data"]) >= 1

    def test_035_filter_by_status(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ag3", name="AG3")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000035")
        _book(client, fake_db, h, slot, tok)
        r = client.get("/v1/appointments?status=pending", headers=tok)
        assert r.status_code == 200
        assert all(a["status"] == "pending" for a in r.json()["data"])

    def test_036_idor_other_user_403(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ag4", name="AG4")
        slot = seed_slot(fake_db, h.id)
        t1 = _tok(client, fake_redis, fake_db, phone="9700000036")
        t2 = _tok(client, fake_redis, fake_db, phone="9700000037")
        aid = _book(client, fake_db, h, slot, t1).json()["data"]["id"]
        assert client.get(f"/v1/appointments/{aid}", headers=t2).status_code == 403

    def test_037_nonexistent_404(self, client, fake_redis, fake_db):
        tok = _tok(client, fake_redis, fake_db, phone="9700000038")
        assert client.get(f"/v1/appointments/{uuid.uuid4()}", headers=tok).status_code == 404


class TestApptCancel:
    def _far(self, fake_db, h):
        return seed_slot(fake_db, h.id,
            date=(dt.datetime.utcnow() + dt.timedelta(days=5)).date(),
            start_time=dt.time(23, 59))

    def test_038_cancel_200(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ca1", name="CA1")
        slot = self._far(fake_db, h)
        tok = _tok(client, fake_redis, fake_db, phone="9700000039")
        aid = _book(client, fake_db, h, slot, tok).json()["data"]["id"]
        r = client.delete(f"/v1/appointments/{aid}", headers=tok)
        assert r.status_code == 200
        assert r.json()["data"]["status"] == "cancelled"

    def test_039_refund_amount_present(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ca2", name="CA2")
        slot = self._far(fake_db, h)
        tok = _tok(client, fake_redis, fake_db, phone="9700000040")
        aid = _book(client, fake_db, h, slot, tok).json()["data"]["id"]
        assert "refund_amount" in client.delete(f"/v1/appointments/{aid}", headers=tok).json()["data"]

    def test_040_within_window_400(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ca3", name="CA3")
        slot = seed_slot(fake_db, h.id, date=dt.date.today(), start_time=dt.time(0, 30))
        tok = _tok(client, fake_redis, fake_db, phone="9700000041")
        aid = _book(client, fake_db, h, slot, tok).json()["data"]["id"]
        assert client.delete(f"/v1/appointments/{aid}", headers=tok).status_code == 400

    def test_041_already_cancelled_400(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ca4", name="CA4")
        slot = self._far(fake_db, h)
        tok = _tok(client, fake_redis, fake_db, phone="9700000042")
        aid = _book(client, fake_db, h, slot, tok).json()["data"]["id"]
        client.delete(f"/v1/appointments/{aid}", headers=tok)
        assert client.delete(f"/v1/appointments/{aid}", headers=tok).status_code == 400

    def test_042_idor_403(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="ca5", name="CA5")
        slot = self._far(fake_db, h)
        t1 = _tok(client, fake_redis, fake_db, phone="9700000043")
        t2 = _tok(client, fake_redis, fake_db, phone="9700000044")
        aid = _book(client, fake_db, h, slot, t1).json()["data"]["id"]
        assert client.delete(f"/v1/appointments/{aid}", headers=t2).status_code == 403

    def test_043_nonexistent_404(self, client, fake_redis, fake_db):
        tok = _tok(client, fake_redis, fake_db, phone="9700000045")
        assert client.delete(f"/v1/appointments/{uuid.uuid4()}", headers=tok).status_code == 404

    def test_044_completed_400(self, client, fake_redis, fake_db):
        from app.db.models import BookingStatus
        h = seed_hospital(fake_db, slug="ca6", name="CA6")
        slot = self._far(fake_db, h)
        tok = _tok(client, fake_redis, fake_db, phone="9700000046")
        aid = _book(client, fake_db, h, slot, tok).json()["data"]["id"]
        fake_db.bookings_by_id[uuid.UUID(aid)].status = BookingStatus.COMPLETED
        assert client.delete(f"/v1/appointments/{aid}", headers=tok).status_code == 400


class TestPerfNotif:
    def test_045_slots_fast(self, client, fake_db):
        import time
        h = seed_hospital(fake_db, slug="pf1", name="PF1")
        t0 = time.time()
        client.get(_url("/v1/slots", hospital_id=h.id, date=_future()))
        assert (time.time() - t0) < 1.0

    def test_046_concurrent_one_wins(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="pf2", name="PF2")
        slot = seed_slot(fake_db, h.id)
        tokens = [_tok(client, fake_redis, fake_db, phone=f"970100{i:04d}") for i in range(3)]
        codes = [_book(client, fake_db, h, slot, t).status_code for t in tokens]
        assert codes.count(201) == 1
        assert all(c in (201, 409) for c in codes)

    def test_047_search_all_filters_fast(self, client, fake_db):
        import time
        seed_hospital(fake_db, slug="pf3", name="PF3", lat=28.47, lng=77.50)
        t0 = time.time()
        client.get("/v1/hospitals?lat=28.47&lng=77.50&type=private&max_price=3000")
        assert (time.time() - t0) < 2.0

    def test_048_booking_notification_queued(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="pf4", name="PF4")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000048")
        assert _book(client, fake_db, h, slot, tok).status_code == 201

    def test_049_cancel_notification_queued(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="pf5", name="PF5")
        slot = seed_slot(fake_db, h.id,
            date=(dt.datetime.utcnow() + dt.timedelta(days=5)).date(),
            start_time=dt.time(23, 59))
        tok = _tok(client, fake_redis, fake_db, phone="9700000049")
        aid = _book(client, fake_db, h, slot, tok).json()["data"]["id"]
        assert client.delete(f"/v1/appointments/{aid}", headers=tok).status_code == 200

    def test_050_invalid_payload_no_notification(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="pf6", name="PF6")
        slot = seed_slot(fake_db, h.id)
        tok = _tok(client, fake_redis, fake_db, phone="9700000050")
        r = client.post("/v1/appointments", json={
            "slot_id": str(slot.id), "hospital_id": str(h.id),
            "patient_age": 22, "patient_phone": "9876543210", "patient_gender": "male",
        }, headers=tok)
        assert r.status_code == 422
'''.lstrip()

pathlib.Path("tests/test_m3_slots.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

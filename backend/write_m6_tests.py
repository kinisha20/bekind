import pathlib

code = r'''
import pytest
from conftest import seed_super_admin_tokens, login_flow


def _admin(client, fake_redis, fake_db, phone="9700000001"):
    t = seed_super_admin_tokens(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _patient(client, fake_redis, fake_db, phone="9700000002"):
    t = login_flow(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _confirmed_payload():
    return {
        "booking_ref": "BK-TESTREF01",
        "phone": "9876543210",
        "email": "test@bekind.in",
        "patient_name": "Ramesh Kumar",
        "hospital_name": "Apollo Delhi",
        "slot_date": "2026-06-01",
        "slot_time": "10:00",
        "amount": 1927.0,
    }

def _cancelled_payload():
    return {
        "booking_ref": "BK-TESTREF01",
        "phone": "9876543210",
        "email": "test@bekind.in",
        "patient_name": "Ramesh Kumar",
        "refund_amount": 1927.0,
    }

def _payment_payload():
    return {
        "booking_ref": "BK-TESTREF01",
        "phone": "9876543210",
        "email": "test@bekind.in",
        "patient_name": "Ramesh Kumar",
        "amount": 1927.0,
        "invoice_number": "INV-BK-TESTREF01",
    }


class TestNotificationLog:
    def test_M6_001_admin_can_view_log(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000001")
        r = client.get("/v1/notifications/log", headers=tok)
        assert r.status_code == 200
        assert isinstance(r.json()["data"], list)

    def test_M6_002_patient_forbidden_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9700000002")
        r = client.get("/v1/notifications/log", headers=tok)
        assert r.status_code == 403

    def test_M6_003_unauthenticated_401(self, client):
        r = client.get("/v1/notifications/log")
        assert r.status_code == 401

    def test_M6_004_log_limit_param(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000004")
        r = client.get("/v1/notifications/log?limit=5", headers=tok)
        assert r.status_code == 200
        assert len(r.json()["data"]) <= 5

    def test_M6_005_clear_log_admin(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000005")
        client.post("/v1/notifications/send/booking-confirmed",
                    json=_confirmed_payload(), headers=tok)
        r = client.delete("/v1/notifications/log", headers=tok)
        assert r.status_code == 200
        assert r.json()["data"]["cleared"] is True

    def test_M6_006_log_empty_after_clear(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000006")
        client.delete("/v1/notifications/log", headers=tok)
        r = client.get("/v1/notifications/log", headers=tok)
        assert r.json()["data"] == []

    def test_M6_007_clear_log_patient_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9700000007")
        r = client.delete("/v1/notifications/log", headers=tok)
        assert r.status_code == 403


class TestBookingConfirmedNotification:
    def test_M6_008_send_booking_confirmed_202(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000008")
        r = client.post("/v1/notifications/send/booking-confirmed",
                        json=_confirmed_payload(), headers=tok)
        assert r.status_code == 202

    def test_M6_009_log_contains_entry(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000009")
        client.delete("/v1/notifications/log", headers=tok)
        client.post("/v1/notifications/send/booking-confirmed",
                    json=_confirmed_payload(), headers=tok)
        log = client.get("/v1/notifications/log", headers=tok).json()["data"]
        assert any(e["event"] == "booking_confirmed" for e in log)

    def test_M6_010_log_entry_has_booking_ref(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000010")
        client.delete("/v1/notifications/log", headers=tok)
        client.post("/v1/notifications/send/booking-confirmed",
                    json=_confirmed_payload(), headers=tok)
        log = client.get("/v1/notifications/log", headers=tok).json()["data"]
        entry = next(e for e in log if e["event"] == "booking_confirmed")
        assert entry["payload"]["booking_ref"] == "BK-TESTREF01"

    def test_M6_011_patient_cannot_send_confirmed_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9700000011")
        r = client.post("/v1/notifications/send/booking-confirmed",
                        json=_confirmed_payload(), headers=tok)
        assert r.status_code == 403

    def test_M6_012_response_has_id_and_queued_at(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000012")
        r = client.post("/v1/notifications/send/booking-confirmed",
                        json=_confirmed_payload(), headers=tok)
        d = r.json()["data"]
        assert "id" in d and "queued_at" in d

    def test_M6_013_recipient_is_phone(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000013")
        r = client.post("/v1/notifications/send/booking-confirmed",
                        json=_confirmed_payload(), headers=tok)
        assert r.json()["data"]["recipient"] == "9876543210"


class TestBookingCancelledNotification:
    def test_M6_014_send_cancelled_202(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000014")
        r = client.post("/v1/notifications/send/booking-cancelled",
                        json=_cancelled_payload(), headers=tok)
        assert r.status_code == 202

    def test_M6_015_log_contains_cancelled(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000015")
        client.delete("/v1/notifications/log", headers=tok)
        client.post("/v1/notifications/send/booking-cancelled",
                    json=_cancelled_payload(), headers=tok)
        log = client.get("/v1/notifications/log", headers=tok).json()["data"]
        assert any(e["event"] == "booking_cancelled" for e in log)

    def test_M6_016_refund_amount_in_payload(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000016")
        client.delete("/v1/notifications/log", headers=tok)
        client.post("/v1/notifications/send/booking-cancelled",
                    json=_cancelled_payload(), headers=tok)
        log = client.get("/v1/notifications/log", headers=tok).json()["data"]
        entry = next(e for e in log if e["event"] == "booking_cancelled")
        assert entry["payload"]["refund_amount"] == 1927.0

    def test_M6_017_patient_cannot_send_cancelled_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9700000017")
        r = client.post("/v1/notifications/send/booking-cancelled",
                        json=_cancelled_payload(), headers=tok)
        assert r.status_code == 403


class TestPaymentSuccessNotification:
    def test_M6_018_send_payment_success_202(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000018")
        r = client.post("/v1/notifications/send/payment-success",
                        json=_payment_payload(), headers=tok)
        assert r.status_code == 202

    def test_M6_019_log_contains_payment_success(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000019")
        client.delete("/v1/notifications/log", headers=tok)
        client.post("/v1/notifications/send/payment-success",
                    json=_payment_payload(), headers=tok)
        log = client.get("/v1/notifications/log", headers=tok).json()["data"]
        assert any(e["event"] == "payment_success" for e in log)

    def test_M6_020_invoice_number_in_payload(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000020")
        client.delete("/v1/notifications/log", headers=tok)
        client.post("/v1/notifications/send/payment-success",
                    json=_payment_payload(), headers=tok)
        log = client.get("/v1/notifications/log", headers=tok).json()["data"]
        entry = next(e for e in log if e["event"] == "payment_success")
        assert entry["payload"]["invoice_number"] == "INV-BK-TESTREF01"

    def test_M6_021_patient_cannot_send_payment_403(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9700000021")
        r = client.post("/v1/notifications/send/payment-success",
                        json=_payment_payload(), headers=tok)
        assert r.status_code == 403


class TestMultipleNotifications:
    def test_M6_022_multiple_entries_stacked(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000022")
        client.delete("/v1/notifications/log", headers=tok)
        client.post("/v1/notifications/send/booking-confirmed",
                    json=_confirmed_payload(), headers=tok)
        client.post("/v1/notifications/send/booking-cancelled",
                    json=_cancelled_payload(), headers=tok)
        log = client.get("/v1/notifications/log", headers=tok).json()["data"]
        events = [e["event"] for e in log]
        assert "booking_confirmed" in events
        assert "booking_cancelled" in events

    def test_M6_023_log_ordered_most_recent_first(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000023")
        client.delete("/v1/notifications/log", headers=tok)
        client.post("/v1/notifications/send/booking-confirmed",
                    json=_confirmed_payload(), headers=tok)
        client.post("/v1/notifications/send/payment-success",
                    json=_payment_payload(), headers=tok)
        log = client.get("/v1/notifications/log", headers=tok).json()["data"]
        assert log[0]["event"] == "payment_success"   # most recent first

    def test_M6_024_each_entry_has_unique_id(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9700000024")
        client.delete("/v1/notifications/log", headers=tok)
        client.post("/v1/notifications/send/booking-confirmed",
                    json=_confirmed_payload(), headers=tok)
        client.post("/v1/notifications/send/booking-cancelled",
                    json=_cancelled_payload(), headers=tok)
        log = client.get("/v1/notifications/log", headers=tok).json()["data"]
        ids = [e["id"] for e in log]
        assert len(set(ids)) == len(ids)

    def test_M6_025_unauthenticated_send_confirmed_401(self, client):
        r = client.post("/v1/notifications/send/booking-confirmed",
                        json=_confirmed_payload())
        assert r.status_code == 401

    def test_M6_026_unauthenticated_send_cancelled_401(self, client):
        r = client.post("/v1/notifications/send/booking-cancelled",
                        json=_cancelled_payload())
        assert r.status_code == 401

    def test_M6_027_unauthenticated_send_payment_401(self, client):
        r = client.post("/v1/notifications/send/payment-success",
                        json=_payment_payload())
        assert r.status_code == 401
'''.lstrip()

pathlib.Path("tests/test_m6_notifications.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

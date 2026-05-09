import pathlib, hashlib, hmac

# Generate a valid Razorpay test signature for a given order_id + payment_id
def make_sig(order_id, payment_id, secret="test_secret"):
    payload = f"{order_id}|{payment_id}"
    return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()

code = r'''
import uuid, hashlib, hmac as _hmac, pytest
from conftest import (
    login_flow, seed_super_admin_tokens, seed_hospital,
    seed_slot, seed_payment,
)

# ── helper to compute valid razorpay signature ─────────────────
def _sig(order_id, payment_id, secret="test_secret"):
    msg = f"{order_id}|{payment_id}".encode()
    return _hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()

def _tok(client, fake_redis, fake_db, phone="9600000001"):
    t = login_flow(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}, t["user"]["id"]

def _book_and_pay(client, fake_redis, fake_db, phone):
    """Full flow: login → book slot → initiate payment. Returns (headers, booking_id, payment_id, order_id)."""
    h = seed_hospital(fake_db, slug=f"mph-{phone[-4:]}", name=f"H{phone[-4:]}")
    slot = seed_slot(fake_db, h.id)
    tok, user_id = _tok(client, fake_redis, fake_db, phone=phone)
    rb = client.post("/v1/appointments", json={
        "slot_id": str(slot.id), "hospital_id": str(h.id),
        "patient_name": "Test", "patient_age": 25,
        "patient_phone": "9876543210", "patient_gender": "male",
    }, headers=tok)
    assert rb.status_code == 201, rb.text
    booking_id = rb.json()["data"]["id"]
    ri = client.post("/v1/payments/initiate",
                     json={"booking_id": booking_id}, headers=tok)
    assert ri.status_code == 201, ri.text
    pd = ri.json()["data"]
    return tok, booking_id, pd["id"], pd["razorpay_order"]["id"]


class TestPaymentInitiate:
    def test_M4_001_initiate_returns_order_id(self, client, fake_redis, fake_db):
        tok, bid, pid, order_id = _book_and_pay(client, fake_redis, fake_db, "9600000001")
        assert order_id.startswith("order_")
        assert pid is not None

    def test_M4_002_amount_matches_breakdown(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="mp2", name="MP2")
        slot = seed_slot(fake_db, h.id)
        tok, uid = _tok(client, fake_redis, fake_db, phone="9600000002")
        rb = client.post("/v1/appointments", json={
            "slot_id": str(slot.id), "hospital_id": str(h.id),
            "patient_name": "T", "patient_age": 22,
            "patient_phone": "9876543210", "patient_gender": "male",
        }, headers=tok)
        bid = rb.json()["data"]["id"]
        ri = client.post("/v1/payments/initiate",
                         json={"booking_id": bid}, headers=tok)
        d = ri.json()["data"]
        assert d["cgst"] > 0 and d["sgst"] > 0
        assert abs(d["amount"] - (d["base_price"] + d["convenience_fee"] + d["cgst"] + d["sgst"])) < 0.01

    def test_M4_003_cgst_sgst_each_9pct(self, client, fake_redis, fake_db):
        h = seed_hospital(fake_db, slug="mp3", name="MP3")
        slot = seed_slot(fake_db, h.id)
        tok, uid = _tok(client, fake_redis, fake_db, phone="9600000003")
        rb = client.post("/v1/appointments", json={
            "slot_id": str(slot.id), "hospital_id": str(h.id),
            "patient_name": "T", "patient_age": 22,
            "patient_phone": "9876543210", "patient_gender": "male",
        }, headers=tok)
        bid = rb.json()["data"]["id"]
        ri = client.post("/v1/payments/initiate",
                         json={"booking_id": bid}, headers=tok)
        d = ri.json()["data"]
        base = d["base_price"] + d["convenience_fee"]
        assert abs(d["cgst"] - round(base * 0.09, 2)) < 0.01
        assert abs(d["sgst"] - round(base * 0.09, 2)) < 0.01

    def test_M4_004_idempotent_second_initiate(self, client, fake_redis, fake_db):
        tok, bid, pid, order_id = _book_and_pay(client, fake_redis, fake_db, "9600000004")
        bid_uuid = str(bid)
        ri2 = client.post("/v1/payments/initiate",
                          json={"booking_id": bid_uuid}, headers=tok)
        assert ri2.status_code == 201
        assert ri2.json()["data"]["id"] == pid  # same payment returned

    def test_M4_005_nonexistent_booking_404(self, client, fake_redis, fake_db):
        tok, uid = _tok(client, fake_redis, fake_db, phone="9600000005")
        r = client.post("/v1/payments/initiate",
                        json={"booking_id": str(uuid.uuid4())}, headers=tok)
        assert r.status_code == 404

    def test_M4_006_other_user_booking_403(self, client, fake_redis, fake_db):
        tok1, bid, pid, oid = _book_and_pay(client, fake_redis, fake_db, "9600000006")
        tok2, uid2 = _tok(client, fake_redis, fake_db, phone="9600000007")
        r = client.post("/v1/payments/initiate",
                        json={"booking_id": bid}, headers=tok2)
        assert r.status_code == 403

    def test_M4_007_unauthenticated_401(self, client, fake_db):
        r = client.post("/v1/payments/initiate",
                        json={"booking_id": str(uuid.uuid4())})
        assert r.status_code == 401

    def test_M4_008_already_paid_409(self, client, fake_redis, fake_db):
        from app.db.models import PaymentTransactionStatus
        tok, bid, pid, oid = _book_and_pay(client, fake_redis, fake_db, "9600000008")
        # Manually mark payment as PAID
        fake_db.payments_by_id[uuid.UUID(pid)].status = PaymentTransactionStatus.PAID
        r = client.post("/v1/payments/initiate",
                        json={"booking_id": bid}, headers=tok)
        assert r.status_code == 409


class TestPaymentVerify:
    def test_M4_009_verify_valid_signature(self, client, fake_redis, fake_db):
        tok, bid, pid, order_id = _book_and_pay(client, fake_redis, fake_db, "9600000009")
        rp_pay_id = "pay_" + uuid.uuid4().hex[:16]
        sig = _sig(order_id, rp_pay_id)
        r = client.post("/v1/payments/verify", json={
            "payment_id": pid,
            "razorpay_order_id": order_id,
            "razorpay_payment_id": rp_pay_id,
            "razorpay_signature": sig,
        }, headers=tok)
        assert r.status_code == 200
        assert r.json()["data"]["status"] == "paid"

    def test_M4_010_booking_marked_paid(self, client, fake_redis, fake_db):
        from app.db.models import PaymentStatus
        tok, bid, pid, order_id = _book_and_pay(client, fake_redis, fake_db, "9600000010")
        rp_pay_id = "pay_" + uuid.uuid4().hex[:16]
        sig = _sig(order_id, rp_pay_id)
        client.post("/v1/payments/verify", json={
            "payment_id": pid, "razorpay_order_id": order_id,
            "razorpay_payment_id": rp_pay_id, "razorpay_signature": sig,
        }, headers=tok)
        booking = fake_db.bookings_by_id[uuid.UUID(bid)]
        assert booking.payment_status == PaymentStatus.PAID

    def test_M4_011_invalid_signature_400(self, client, fake_redis, fake_db):
        tok, bid, pid, order_id = _book_and_pay(client, fake_redis, fake_db, "9600000011")
        r = client.post("/v1/payments/verify", json={
            "payment_id": pid, "razorpay_order_id": order_id,
            "razorpay_payment_id": "pay_fake",
            "razorpay_signature": "bad_signature",
        }, headers=tok)
        assert r.status_code == 400

    def test_M4_012_double_verify_409(self, client, fake_redis, fake_db):
        tok, bid, pid, order_id = _book_and_pay(client, fake_redis, fake_db, "9600000012")
        rp_pay_id = "pay_" + uuid.uuid4().hex[:16]
        sig = _sig(order_id, rp_pay_id)
        payload = {"payment_id": pid, "razorpay_order_id": order_id,
                   "razorpay_payment_id": rp_pay_id, "razorpay_signature": sig}
        client.post("/v1/payments/verify", json=payload, headers=tok)
        r = client.post("/v1/payments/verify", json=payload, headers=tok)
        assert r.status_code == 409

    def test_M4_013_idor_verify_403(self, client, fake_redis, fake_db):
        tok1, bid, pid, order_id = _book_and_pay(client, fake_redis, fake_db, "9600000013")
        tok2, uid2 = _tok(client, fake_redis, fake_db, phone="9600000014")
        rp_pay_id = "pay_" + uuid.uuid4().hex[:16]
        sig = _sig(order_id, rp_pay_id)
        r = client.post("/v1/payments/verify", json={
            "payment_id": pid, "razorpay_order_id": order_id,
            "razorpay_payment_id": rp_pay_id, "razorpay_signature": sig,
        }, headers=tok2)
        assert r.status_code == 403

    def test_M4_014_nonexistent_payment_404(self, client, fake_redis, fake_db):
        tok, uid = _tok(client, fake_redis, fake_db, phone="9600000015")
        r = client.post("/v1/payments/verify", json={
            "payment_id": str(uuid.uuid4()),
            "razorpay_order_id": "ord_x",
            "razorpay_payment_id": "pay_x",
            "razorpay_signature": "sig_x",
        }, headers=tok)
        assert r.status_code == 404


class TestPaymentGet:
    def test_M4_015_get_payment_by_id(self, client, fake_redis, fake_db):
        tok, bid, pid, order_id = _book_and_pay(client, fake_redis, fake_db, "9600000015a")
        r = client.get(f"/v1/payments/{pid}", headers=tok)
        assert r.status_code == 200
        assert r.json()["data"]["id"] == pid

    def test_M4_016_get_payment_by_booking(self, client, fake_redis, fake_db):
        tok, bid, pid, order_id = _book_and_pay(client, fake_redis, fake_db, "9600000016")
        r = client.get(f"/v1/payments?booking_id={bid}", headers=tok)
        assert r.status_code == 200
        assert r.json()["data"]["booking_id"] == bid

    def test_M4_017_get_nonexistent_404(self, client, fake_redis, fake_db):
        tok, uid = _tok(client, fake_redis, fake_db, phone="9600000017")
        r = client.get(f"/v1/payments/{uuid.uuid4()}", headers=tok)
        assert r.status_code == 404

    def test_M4_018_idor_get_403(self, client, fake_redis, fake_db):
        tok1, bid, pid, oid = _book_and_pay(client, fake_redis, fake_db, "9600000018")
        tok2, uid2 = _tok(client, fake_redis, fake_db, phone="9600000019")
        r = client.get(f"/v1/payments/{pid}", headers=tok2)
        assert r.status_code == 403

    def test_M4_019_unauthenticated_get_401(self, client, fake_db):
        r = client.get(f"/v1/payments/{uuid.uuid4()}")
        assert r.status_code == 401


class TestRefund:
    def _paid_payment(self, client, fake_redis, fake_db, phone):
        from app.db.models import PaymentTransactionStatus, BookingStatus
        tok, bid, pid, order_id = _book_and_pay(client, fake_redis, fake_db, phone)
        # Mark payment PAID
        p = fake_db.payments_by_id[uuid.UUID(pid)]
        p.status = PaymentTransactionStatus.PAID
        # Cancel the booking
        b = fake_db.bookings_by_id[uuid.UUID(bid)]
        b.status = BookingStatus.CANCELLED
        return tok, bid, pid

    def test_M4_020_refund_paid_cancelled_200(self, client, fake_redis, fake_db):
        tok, bid, pid = self._paid_payment(client, fake_redis, fake_db, "9600000020")
        r = client.post(f"/v1/payments/{pid}/refund", headers=tok)
        assert r.status_code == 200
        assert r.json()["data"]["status"] == "refunded"
        assert r.json()["data"]["refund_id"] is not None

    def test_M4_021_refund_amount_equals_total(self, client, fake_redis, fake_db):
        tok, bid, pid = self._paid_payment(client, fake_redis, fake_db, "9600000021")
        r = client.post(f"/v1/payments/{pid}/refund", headers=tok)
        d = r.json()["data"]
        assert d["refund_amount"] == d["amount"]

    def test_M4_022_booking_payment_status_refunded(self, client, fake_redis, fake_db):
        from app.db.models import PaymentStatus
        tok, bid, pid = self._paid_payment(client, fake_redis, fake_db, "9600000022")
        client.post(f"/v1/payments/{pid}/refund", headers=tok)
        b = fake_db.bookings_by_id[uuid.UUID(bid)]
        assert b.payment_status == PaymentStatus.REFUNDED

    def test_M4_023_refund_non_cancelled_400(self, client, fake_redis, fake_db):
        from app.db.models import PaymentTransactionStatus
        tok, bid, pid, oid = _book_and_pay(client, fake_redis, fake_db, "9600000023")
        fake_db.payments_by_id[uuid.UUID(pid)].status = PaymentTransactionStatus.PAID
        # Booking NOT cancelled (still pending)
        r = client.post(f"/v1/payments/{pid}/refund", headers=tok)
        assert r.status_code == 400

    def test_M4_024_refund_initiated_payment_400(self, client, fake_redis, fake_db):
        tok, bid, pid, oid = _book_and_pay(client, fake_redis, fake_db, "9600000024")
        # Payment still INITIATED
        r = client.post(f"/v1/payments/{pid}/refund", headers=tok)
        assert r.status_code == 400

    def test_M4_025_refund_idor_403(self, client, fake_redis, fake_db):
        tok1, bid, pid = self._paid_payment(client, fake_redis, fake_db, "9600000025")
        tok2, uid2 = _tok(client, fake_redis, fake_db, phone="9600000026")
        r = client.post(f"/v1/payments/{pid}/refund", headers=tok2)
        assert r.status_code == 403

    def test_M4_026_refund_nonexistent_404(self, client, fake_redis, fake_db):
        tok, uid = _tok(client, fake_redis, fake_db, phone="9600000027")
        r = client.post(f"/v1/payments/{uuid.uuid4()}/refund", headers=tok)
        assert r.status_code == 404


class TestInvoice:
    def _paid_booking(self, client, fake_redis, fake_db, phone):
        from app.db.models import PaymentTransactionStatus
        tok, bid, pid, order_id = _book_and_pay(client, fake_redis, fake_db, phone)
        rp_pay_id = "pay_" + uuid.uuid4().hex[:16]
        sig = _sig(order_id, rp_pay_id)
        client.post("/v1/payments/verify", json={
            "payment_id": pid, "razorpay_order_id": order_id,
            "razorpay_payment_id": rp_pay_id, "razorpay_signature": sig,
        }, headers=tok)
        return tok, bid, pid

    def test_M4_027_invoice_200(self, client, fake_redis, fake_db):
        tok, bid, pid = self._paid_booking(client, fake_redis, fake_db, "9600000027a")
        r = client.get(f"/v1/invoices/{bid}", headers=tok)
        assert r.status_code == 200

    def test_M4_028_invoice_has_all_fields(self, client, fake_redis, fake_db):
        tok, bid, pid = self._paid_booking(client, fake_redis, fake_db, "9600000028")
        r = client.get(f"/v1/invoices/{bid}", headers=tok)
        d = r.json()["data"]
        for f in ("invoice_number", "booking_ref", "hospital_name",
                  "patient_name", "price_breakdown", "payment_id", "issued_at"):
            assert f in d, f"Missing field: {f}"

    def test_M4_029_invoice_ref_format(self, client, fake_redis, fake_db):
        tok, bid, pid = self._paid_booking(client, fake_redis, fake_db, "9600000029")
        r = client.get(f"/v1/invoices/{bid}", headers=tok)
        inv = r.json()["data"]["invoice_number"]
        assert inv.startswith("INV-BK-")

    def test_M4_030_invoice_cgst_sgst_breakdown(self, client, fake_redis, fake_db):
        tok, bid, pid = self._paid_booking(client, fake_redis, fake_db, "9600000030")
        r = client.get(f"/v1/invoices/{bid}", headers=tok)
        pb = r.json()["data"]["price_breakdown"]
        for f in ("base_price", "convenience_fee", "cgst", "sgst", "total"):
            assert f in pb

    def test_M4_031_invoice_idor_403(self, client, fake_redis, fake_db):
        tok1, bid, pid = self._paid_booking(client, fake_redis, fake_db, "9600000031")
        tok2, uid2 = _tok(client, fake_redis, fake_db, phone="9600000032")
        r = client.get(f"/v1/invoices/{bid}", headers=tok2)
        assert r.status_code == 403

    def test_M4_032_invoice_nonexistent_404(self, client, fake_redis, fake_db):
        tok, uid = _tok(client, fake_redis, fake_db, phone="9600000033")
        r = client.get(f"/v1/invoices/{uuid.uuid4()}", headers=tok)
        assert r.status_code == 404
'''.lstrip()

pathlib.Path("tests/test_m4_payments.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

import pathlib

code = r'''
"""M13 Referral & Loyalty System — 24 test cases."""
import pytest
from conftest import seed_super_admin_tokens, login_flow


def _admin(client, fake_redis, fake_db, phone="9950000001"):
    t = seed_super_admin_tokens(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}

def _patient(client, fake_redis, fake_db, phone="9950000099"):
    t = login_flow(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}


# ═══════════════════════════════════
# Generate Referral Code
# ═══════════════════════════════════

class TestGenerateCode:
    def test_M13_001_generate_201(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000011")
        r = client.post("/v1/loyalty/referral/generate", headers=tok)
        assert r.status_code == 201

    def test_M13_002_generate_has_code(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000012")
        d = client.post("/v1/loyalty/referral/generate", headers=tok).json()["data"]
        assert "code" in d and len(d["code"]) >= 6

    def test_M13_003_generate_status_pending(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000013")
        d = client.post("/v1/loyalty/referral/generate", headers=tok).json()["data"]
        assert d["status"] == "pending"

    def test_M13_004_generate_unauthenticated_401(self, client):
        r = client.post("/v1/loyalty/referral/generate")
        assert r.status_code == 401

    def test_M13_005_generate_unique_codes(self, client, fake_redis, fake_db):
        tok1 = _patient(client, fake_redis, fake_db, "9950000015")
        tok2 = _patient(client, fake_redis, fake_db, "9950000016")
        c1 = client.post("/v1/loyalty/referral/generate", headers=tok1).json()["data"]["code"]
        c2 = client.post("/v1/loyalty/referral/generate", headers=tok2).json()["data"]["code"]
        assert c1 != c2


# ═══════════════════════════════════
# Use Referral Code
# ═══════════════════════════════════

class TestUseCode:
    def test_M13_006_use_code_200(self, client, fake_redis, fake_db):
        tok_ref = _patient(client, fake_redis, fake_db, "9950000021")
        code = client.post("/v1/loyalty/referral/generate", headers=tok_ref).json()["data"]["code"]
        tok_new = _patient(client, fake_redis, fake_db, "9950000022")
        r = client.post(f"/v1/loyalty/referral/use?code={code}", headers=tok_new)
        assert r.status_code == 200

    def test_M13_007_use_code_awards_referrer_points(self, client, fake_redis, fake_db):
        tok_ref = _patient(client, fake_redis, fake_db, "9950000023")
        code = client.post("/v1/loyalty/referral/generate", headers=tok_ref).json()["data"]["code"]
        tok_new = _patient(client, fake_redis, fake_db, "9950000024")
        d = client.post(f"/v1/loyalty/referral/use?code={code}", headers=tok_new).json()["data"]
        assert d["referrer_points_awarded"] > 0

    def test_M13_008_use_code_awards_referee_bonus(self, client, fake_redis, fake_db):
        tok_ref = _patient(client, fake_redis, fake_db, "9950000025")
        code = client.post("/v1/loyalty/referral/generate", headers=tok_ref).json()["data"]["code"]
        tok_new = _patient(client, fake_redis, fake_db, "9950000026")
        d = client.post(f"/v1/loyalty/referral/use?code={code}", headers=tok_new).json()["data"]
        assert d["referee_bonus_awarded"] > 0

    def test_M13_009_use_code_twice_409(self, client, fake_redis, fake_db):
        tok_ref = _patient(client, fake_redis, fake_db, "9950000027")
        code = client.post("/v1/loyalty/referral/generate", headers=tok_ref).json()["data"]["code"]
        tok_n1 = _patient(client, fake_redis, fake_db, "9950000028")
        tok_n2 = _patient(client, fake_redis, fake_db, "9950000029")
        client.post(f"/v1/loyalty/referral/use?code={code}", headers=tok_n1)
        r = client.post(f"/v1/loyalty/referral/use?code={code}", headers=tok_n2)
        assert r.status_code == 409

    def test_M13_010_self_referral_400(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000031")
        code = client.post("/v1/loyalty/referral/generate", headers=tok).json()["data"]["code"]
        r = client.post(f"/v1/loyalty/referral/use?code={code}", headers=tok)
        assert r.status_code == 400

    def test_M13_011_invalid_code_404(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000032")
        r = client.post("/v1/loyalty/referral/use?code=INVALID123", headers=tok)
        assert r.status_code == 404


# ═══════════════════════════════════
# Balance & History
# ═══════════════════════════════════

class TestBalance:
    def test_M13_012_balance_200(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000041")
        r = client.get("/v1/loyalty/balance", headers=tok)
        assert r.status_code == 200

    def test_M13_013_balance_has_fields(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000042")
        d = client.get("/v1/loyalty/balance", headers=tok).json()["data"]
        assert "balance" in d and "lifetime_earned" in d

    def test_M13_014_balance_reflects_earned_points(self, client, fake_redis, fake_db):
        tok_ref = _patient(client, fake_redis, fake_db, "9950000043")
        code = client.post("/v1/loyalty/referral/generate", headers=tok_ref).json()["data"]["code"]
        tok_new = _patient(client, fake_redis, fake_db, "9950000044")
        client.post(f"/v1/loyalty/referral/use?code={code}", headers=tok_new)
        d = client.get("/v1/loyalty/balance", headers=tok_ref).json()["data"]
        assert d["balance"] >= 100

    def test_M13_015_balance_unauthenticated_401(self, client):
        r = client.get("/v1/loyalty/balance")
        assert r.status_code == 401

    def test_M13_016_history_200(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000051")
        r = client.get("/v1/loyalty/history", headers=tok)
        assert r.status_code == 200

    def test_M13_017_history_has_transactions_list(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000052")
        d = client.get("/v1/loyalty/history", headers=tok).json()["data"]
        assert "transactions" in d and isinstance(d["transactions"], list)


# ═══════════════════════════════════
# Redeem Points
# ═══════════════════════════════════

class TestRedeemPoints:
    def test_M13_018_redeem_reduces_balance(self, client, fake_redis, fake_db):
        tok_ref = _patient(client, fake_redis, fake_db, "9950000061")
        code = client.post("/v1/loyalty/referral/generate", headers=tok_ref).json()["data"]["code"]
        tok_new = _patient(client, fake_redis, fake_db, "9950000062")
        client.post(f"/v1/loyalty/referral/use?code={code}", headers=tok_new)
        bal_before = client.get("/v1/loyalty/balance", headers=tok_ref).json()["data"]["balance"]
        client.post("/v1/loyalty/redeem?points=50", headers=tok_ref)
        bal_after = client.get("/v1/loyalty/balance", headers=tok_ref).json()["data"]["balance"]
        assert bal_after == bal_before - 50

    def test_M13_019_redeem_insufficient_402(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000063")
        r = client.post("/v1/loyalty/redeem?points=9999", headers=tok)
        assert r.status_code == 402

    def test_M13_020_redeem_unauthenticated_401(self, client):
        r = client.post("/v1/loyalty/redeem?points=10")
        assert r.status_code == 401


# ═══════════════════════════════════
# My Referrals
# ═══════════════════════════════════

class TestMyReferrals:
    def test_M13_021_my_referrals_200(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000071")
        r = client.get("/v1/loyalty/referral/mine", headers=tok)
        assert r.status_code == 200

    def test_M13_022_my_referrals_has_created(self, client, fake_redis, fake_db):
        tok = _patient(client, fake_redis, fake_db, "9950000072")
        client.post("/v1/loyalty/referral/generate", headers=tok)
        d = client.get("/v1/loyalty/referral/mine", headers=tok).json()["data"]
        assert "created" in d and len(d["created"]) >= 1

    def test_M13_023_my_referrals_used_by_me(self, client, fake_redis, fake_db):
        tok_ref = _patient(client, fake_redis, fake_db, "9950000073")
        code = client.post("/v1/loyalty/referral/generate", headers=tok_ref).json()["data"]["code"]
        tok_new = _patient(client, fake_redis, fake_db, "9950000074")
        client.post(f"/v1/loyalty/referral/use?code={code}", headers=tok_new)
        d = client.get("/v1/loyalty/referral/mine", headers=tok_new).json()["data"]
        assert "used" in d and len(d["used"]) >= 1

    def test_M13_024_my_referrals_unauthenticated_401(self, client):
        r = client.get("/v1/loyalty/referral/mine")
        assert r.status_code == 401
'''.lstrip()

pathlib.Path("tests/test_m13_loyalty.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

import pathlib

code = r'''
"""
M10 Search & Discovery — 24 test cases.
All endpoints are public (no auth required).
"""
import pytest
from conftest import seed_super_admin_tokens, login_flow


def _admin(client, fake_redis, fake_db, phone="9920000001"):
    t = seed_super_admin_tokens(client, fake_redis, fake_db, phone=phone)
    return {"Authorization": "Bearer " + t["access_token"]}


def _create_hospital(client, tok, name, city, phone_num=None):
    payload = {
        "name":    name,
        "city":    city,
        "address": "1 Main Street",
        "lat":     19.076,
        "lng":     72.877,
    }
    if phone_num:
        payload["phone"] = phone_num
    r = client.post("/v1/hospitals", json=payload, headers=tok)
    return r.json().get("data", {})


def _create_service(client, tok, name, slug=None):
    if slug is None:
        import re
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    r = client.post("/v1/services", json={
        "name":     name,
        "slug":     slug,
        "category": "consultation",
    }, headers=tok)
    return r.json().get("data", {})


# ═════════════════════════════════════════════════════════════════════════════
# Hospital Search
# ═════════════════════════════════════════════════════════════════════════════

class TestHospitalSearch:
    def test_M10_001_search_hospitals_200(self, client, fake_redis, fake_db):
        r = client.get("/v1/search/hospitals")
        assert r.status_code == 200

    def test_M10_002_empty_search_returns_list(self, client, fake_redis, fake_db):
        d = client.get("/v1/search/hospitals").json()["data"]
        assert "results" in d and isinstance(d["results"], list)

    def test_M10_003_search_finds_created_hospital(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9920000003")
        _create_hospital(client, tok, "Apollo Mumbai", "Mumbai")
        d = client.get("/v1/search/hospitals?q=Apollo").json()["data"]
        names = [r["name"] for r in d["results"]]
        assert any("Apollo" in n for n in names)

    def test_M10_004_city_filter(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9920000004")
        _create_hospital(client, tok, "Pune Hospital",  "Pune")
        _create_hospital(client, tok, "Mumbai Clinic",  "Mumbai")
        d = client.get("/v1/search/hospitals?city=Pune").json()["data"]
        for r in d["results"]:
            assert r.get("city") == "Pune"

    def test_M10_005_search_has_total_field(self, client, fake_redis, fake_db):
        d = client.get("/v1/search/hospitals").json()["data"]
        assert "total" in d

    def test_M10_006_search_limit_param(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9920000006")
        for i in range(5):
            _create_hospital(client, tok, f"Delhi Hosp {i}", "Delhi")
        d = client.get("/v1/search/hospitals?limit=2").json()["data"]
        assert len(d["results"]) <= 2

    def test_M10_007_no_auth_required(self, client, fake_redis, fake_db):
        r = client.get("/v1/search/hospitals")
        assert r.status_code == 200

    def test_M10_008_source_field_present(self, client, fake_redis, fake_db):
        d = client.get("/v1/search/hospitals").json()["data"]
        assert "source" in d


# ═════════════════════════════════════════════════════════════════════════════
# Service Search
# ═════════════════════════════════════════════════════════════════════════════

class TestServiceSearch:
    def test_M10_009_search_services_200(self, client, fake_redis, fake_db):
        r = client.get("/v1/search/services")
        assert r.status_code == 200

    def test_M10_010_empty_search_returns_list(self, client, fake_redis, fake_db):
        d = client.get("/v1/search/services").json()["data"]
        assert "results" in d and isinstance(d["results"], list)

    def test_M10_011_search_finds_created_service(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9920000011")
        _create_service(client, tok, "Cardiology Consult", slug="cardiology-consult")
        d = client.get("/v1/search/services?q=Cardiology").json()["data"]
        names = [r["name"] for r in d["results"]]
        assert any("Cardiology" in n for n in names)

    def test_M10_012_category_filter(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9920000012")
        _create_service(client, tok, "Dental Checkup", slug="dental-checkup")
        d = client.get("/v1/search/services?category=consultation").json()["data"]
        assert d["total"] >= 1

    def test_M10_013_services_has_total(self, client, fake_redis, fake_db):
        d = client.get("/v1/search/services").json()["data"]
        assert "total" in d

    def test_M10_014_no_auth_required(self, client, fake_redis, fake_db):
        r = client.get("/v1/search/services")
        assert r.status_code == 200

    def test_M10_015_services_limit_param(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9920000015")
        for i in range(4):
            _create_service(client, tok, f"Service X{i}", slug=f"service-x{i}")
        d = client.get("/v1/search/services?limit=2").json()["data"]
        assert len(d["results"]) <= 2

    def test_M10_016_services_has_source_field(self, client, fake_redis, fake_db):
        d = client.get("/v1/search/services").json()["data"]
        assert "source" in d


# ═════════════════════════════════════════════════════════════════════════════
# Autocomplete
# ═════════════════════════════════════════════════════════════════════════════

class TestAutocomplete:
    def test_M10_017_autocomplete_200(self, client, fake_redis, fake_db):
        r = client.get("/v1/search/autocomplete?prefix=a")
        assert r.status_code == 200

    def test_M10_018_autocomplete_has_suggestions(self, client, fake_redis, fake_db):
        d = client.get("/v1/search/autocomplete?prefix=a").json()["data"]
        assert "suggestions" in d and isinstance(d["suggestions"], list)

    def test_M10_019_autocomplete_finds_hospital(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9920000019")
        _create_hospital(client, tok, "Apollo Spectra", "Mumbai")
        d = client.get("/v1/search/autocomplete?prefix=Apo").json()["data"]
        labels = [s["label"] for s in d["suggestions"]]
        assert any("Apollo" in l for l in labels)

    def test_M10_020_autocomplete_finds_service(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9920000020")
        _create_service(client, tok, "Radiology Scan", slug="radiology-scan")
        d = client.get("/v1/search/autocomplete?prefix=Rad").json()["data"]
        labels = [s["label"] for s in d["suggestions"]]
        assert any("Radiology" in l for l in labels)

    def test_M10_021_autocomplete_limit_respected(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9920000021")
        for i in range(5):
            _create_hospital(client, tok, f"Apollo Clinic {i}", "Mumbai")
        d = client.get("/v1/search/autocomplete?prefix=Apollo&limit=2").json()["data"]
        assert len(d["suggestions"]) <= 2

    def test_M10_022_autocomplete_no_auth_required(self, client):
        r = client.get("/v1/search/autocomplete?prefix=test")
        assert r.status_code == 200

    def test_M10_023_autocomplete_missing_prefix_422(self, client):
        r = client.get("/v1/search/autocomplete")
        assert r.status_code == 422

    def test_M10_024_autocomplete_has_type_field(self, client, fake_redis, fake_db):
        tok = _admin(client, fake_redis, fake_db, "9920000024")
        _create_hospital(client, tok, "Zephyr Hospital", "Pune")
        d = client.get("/v1/search/autocomplete?prefix=Zep").json()["data"]
        if d["suggestions"]:
            assert "type" in d["suggestions"][0]
'''.lstrip()

pathlib.Path("tests/test_m10_search.py").write_text(code, encoding="utf-8")
print("written", len(code), "bytes")

"""
M10 Search & Discovery — service layer.

Architecture
------------
- Primary:  Elasticsearch (when configured via ELASTICSEARCH_URL).
- Fallback: DB scan via SQLAlchemy _Result (used automatically in tests
            and when ES is unavailable in dev).

Functions
---------
- search_hospitals()   — full-text + filter search for hospitals
- search_services()    — search services / specialties
- autocomplete()       — prefix-match suggestions for the search bar
- index_hospital()     — write a hospital doc to ES (prod only)
- index_service()      — write a service doc to ES (prod only)
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Hospital, Service, HospitalService
from app.db.session import get_session_factory


# ── ES client (lazy, optional) ────────────────────────────────────────────────

_es_client: Any = None


def get_es():
    """Return a cached Elasticsearch client, or None if ES is not configured."""
    global _es_client
    if _es_client is not None:
        return _es_client
    try:
        from app.core.settings import get_settings
        url = get_settings().elasticsearch_url
        if not url:
            return None
        from elasticsearch import Elasticsearch  # type: ignore
        _es_client = Elasticsearch(url)
        return _es_client
    except Exception:
        return None


# ── helpers ───────────────────────────────────────────────────────────────────

def _hospital_doc(h: Hospital) -> dict:
    return {
        "id":    str(h.id),
        "name":  h.name,
        "slug":  h.slug,
        "city":  getattr(h, "city", None),
        "area":  getattr(h, "area", None),
        "phone": getattr(h, "phone", None),
        "type":  str(getattr(h, "hospital_type", "")),
        "is_verified": getattr(h, "is_verified", False),
        "is_active":   getattr(h, "is_active", True),
    }


def _service_doc(s: Service) -> dict:
    return {
        "id":       str(s.id),
        "name":     s.name,
        "slug":     s.slug,
        "category": str(getattr(s, "category", "")),
        "is_active": getattr(s, "is_active", True),
    }


def _match(text: str | None, q: str) -> bool:
    if not text or not q:
        return True
    return q.lower() in text.lower()


# ── hospital search ───────────────────────────────────────────────────────────

def _db_search_hospitals(
    db: Session,
    q: str | None,
    city: str | None,
    limit: int,
    offset: int,
) -> dict:
    hospitals = db.execute(select(Hospital)).scalars().all()
    # Apply filters
    if q:
        hospitals = [h for h in hospitals if _match(h.name, q) or _match(getattr(h, "city", ""), q)]
    if city:
        hospitals = [h for h in hospitals if _match(getattr(h, "city", ""), city)]
    # Active only
    hospitals = [h for h in hospitals if getattr(h, "is_active", True)]
    total = len(hospitals)
    page = hospitals[offset: offset + limit]
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "results": [_hospital_doc(h) for h in page],
        "source": "db",
    }


def search_hospitals(
    db: Session,
    q: str | None = None,
    city: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> dict:
    es = get_es()
    if es is not None:
        try:
            must = []
            if q:
                must.append({"multi_match": {"query": q, "fields": ["name^3", "city", "area"]}})
            if city:
                must.append({"term": {"city.keyword": city}})
            body = {
                "from": offset,
                "size": limit,
                "query": {"bool": {"must": must or [{"match_all": {}}]}},
            }
            res = es.search(index="hospitals", body=body)
            hits = res["hits"]
            return {
                "total":   hits["total"]["value"],
                "limit":   limit,
                "offset":  offset,
                "results": [h["_source"] for h in hits["hits"]],
                "source":  "elasticsearch",
            }
        except Exception:
            pass  # fall through to DB
    return _db_search_hospitals(db, q=q, city=city, limit=limit, offset=offset)


# ── service search ────────────────────────────────────────────────────────────

def _db_search_services(
    db: Session,
    q: str | None,
    category: str | None,
    limit: int,
    offset: int,
) -> dict:
    services = db.execute(select(Service)).scalars().all()
    if q:
        services = [s for s in services if _match(s.name, q) or _match(getattr(s, "category", ""), q)]
    if category:
        services = [s for s in services if str(getattr(s, "category", "")).lower() == category.lower()]
    services = [s for s in services if getattr(s, "is_active", True)]
    total = len(services)
    page = services[offset: offset + limit]
    return {
        "total":   total,
        "limit":   limit,
        "offset":  offset,
        "results": [_service_doc(s) for s in page],
        "source":  "db",
    }


def search_services(
    db: Session,
    q: str | None = None,
    category: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> dict:
    es = get_es()
    if es is not None:
        try:
            must = []
            if q:
                must.append({"multi_match": {"query": q, "fields": ["name^3", "category"]}})
            if category:
                must.append({"term": {"category.keyword": category}})
            body = {
                "from": offset,
                "size": limit,
                "query": {"bool": {"must": must or [{"match_all": {}}]}},
            }
            res = es.search(index="services", body=body)
            hits = res["hits"]
            return {
                "total":   hits["total"]["value"],
                "limit":   limit,
                "offset":  offset,
                "results": [h["_source"] for h in hits["hits"]],
                "source":  "elasticsearch",
            }
        except Exception:
            pass
    return _db_search_services(db, q=q, category=category, limit=limit, offset=offset)


# ── autocomplete ──────────────────────────────────────────────────────────────

def autocomplete(db: Session, prefix: str, limit: int = 10) -> dict:
    """Prefix-match suggestions across hospital names and service names."""
    hospitals = db.execute(select(Hospital)).scalars().all()
    services  = db.execute(select(Service)).scalars().all()

    suggestions: list[dict] = []
    p = prefix.lower()

    for h in hospitals:
        if getattr(h, "is_active", True) and h.name.lower().startswith(p):
            suggestions.append({"type": "hospital", "id": str(h.id), "label": h.name, "slug": h.slug})

    for s in services:
        if getattr(s, "is_active", True) and s.name.lower().startswith(p):
            suggestions.append({"type": "service", "id": str(s.id), "label": s.name, "slug": s.slug})

    return {
        "prefix":      prefix,
        "suggestions": suggestions[:limit],
        "total":       len(suggestions),
    }


# ── indexing helpers (production) ─────────────────────────────────────────────

def index_hospital(hospital: Hospital) -> bool:
    """Push a hospital document to Elasticsearch. No-op in dev/test."""
    es = get_es()
    if es is None:
        return False
    try:
        es.index(index="hospitals", id=str(hospital.id), document=_hospital_doc(hospital))
        return True
    except Exception:
        return False


def index_service(service: Service) -> bool:
    es = get_es()
    if es is None:
        return False
    try:
        es.index(index="services", id=str(service.id), document=_service_doc(service))
        return True
    except Exception:
        return False

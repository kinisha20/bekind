"""M10 Search & Discovery — FastAPI route handlers."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.core.response import success as success_resp
from app.db.session import get_session_factory
from app.modules.m10_search import service as svc

router = APIRouter(prefix="/search", tags=["search", "discovery"])


def _get_db():
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


@router.get("/hospitals")
def search_hospitals(
    q: str | None = Query(None, description="Free-text query"),
    city: str | None = Query(None, description="Filter by city"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db=Depends(_get_db),
) -> JSONResponse:
    result = svc.search_hospitals(db, q=q, city=city, limit=limit, offset=offset)
    return JSONResponse(success_resp(data=result))


@router.get("/services")
def search_services(
    q: str | None = Query(None, description="Free-text query"),
    category: str | None = Query(None, description="Filter by category"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db=Depends(_get_db),
) -> JSONResponse:
    result = svc.search_services(db, q=q, category=category, limit=limit, offset=offset)
    return JSONResponse(success_resp(data=result))


@router.get("/autocomplete")
def autocomplete(
    prefix: str = Query(..., min_length=1, description="Prefix to autocomplete"),
    limit: int = Query(10, ge=1, le=30),
    db=Depends(_get_db),
) -> JSONResponse:
    result = svc.autocomplete(db, prefix=prefix, limit=limit)
    return JSONResponse(success_resp(data=result))

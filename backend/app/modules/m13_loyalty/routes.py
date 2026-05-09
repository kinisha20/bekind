"""M13 Referral & Loyalty System — FastAPI route handlers."""
from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User, UserRole
from app.db.session import get_session_factory
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m13_loyalty import service as svc

router = APIRouter(prefix="/loyalty", tags=["loyalty", "referral"])

def _get_db():
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()

# ── Referral ──────────────────────────────────────────────────────────────────

@router.post("/referral/generate", status_code=201)
def generate_code(actor: User = Depends(get_current_user), db=Depends(_get_db)):
    return JSONResponse(success_resp(data=svc.generate_code(db, user_id=actor.id)), status_code=201)

@router.post("/referral/use")
def use_code(code: str = Query(...), actor: User = Depends(get_current_user), db=Depends(_get_db)):
    return JSONResponse(success_resp(data=svc.use_code(db, referee_id=actor.id, code=code)))

@router.get("/referral/mine")
def get_my_referrals(actor: User = Depends(get_current_user), db=Depends(_get_db)):
    return JSONResponse(success_resp(data=svc.get_my_referrals(db, user_id=actor.id)))

# ── Points ────────────────────────────────────────────────────────────────────

@router.get("/balance")
def get_balance(actor: User = Depends(get_current_user), db=Depends(_get_db)):
    return JSONResponse(success_resp(data=svc.get_balance(db, user_id=actor.id)))

@router.get("/history")
def get_history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.get_history(db, user_id=actor.id, limit=limit, offset=offset)))

@router.post("/earn")
def earn_points(
    points: int = Query(..., ge=1),
    reason: str = Query("manual"),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    if actor.role != UserRole.SUPER_ADMIN:
        raise ApiException(status_code=403, error=ApiError(code="forbidden", message="admin only"))
    return JSONResponse(success_resp(data=svc.earn_points(db, user_id=actor.id, points=points, reason=reason)))

@router.post("/redeem")
def redeem_points(
    points: int = Query(..., ge=1),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.redeem_points(db, user_id=actor.id, points=points)))

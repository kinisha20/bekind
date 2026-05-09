"""
M13 Referral & Loyalty System — service layer.

Features
--------
- generate_code()      — create a unique referral code for a user
- use_code()           — redeem a referral code (awards points to referrer)
- get_balance()        — fetch/create a user's loyalty account
- earn_points()        — internal: credit points + write transaction
- redeem_points()      — deduct points for a reward
- get_history()        — paginated transaction log
- get_my_referrals()   — list referrals created/used by user
"""
from __future__ import annotations

import datetime
import random
import string
import uuid
from datetime import timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import LoyaltyAccount, LoyaltyTransaction, Referral, User
from app.db.session import get_session_factory

REFERRAL_POINTS = 100          # points awarded to referrer on use
SIGNUP_BONUS_POINTS = 50       # points given to new referee
CODE_TTL_DAYS = 30


def _now() -> datetime.datetime:
    return datetime.datetime.now(timezone.utc)


def _gen_code(length: int = 8) -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=length))


# ── account helpers ───────────────────────────────────────────────────────────

def _get_or_create_account(db: Session, user_id: uuid.UUID) -> LoyaltyAccount:
    accts = db.execute(select(LoyaltyAccount)).scalars().all()
    acct = next((a for a in accts if a.user_id == user_id), None)
    if acct is None:
        acct = LoyaltyAccount(
            id=uuid.uuid4(),
            user_id=user_id,
            balance=0,
            lifetime_earned=0,
            lifetime_redeemed=0,
            updated_at=_now(),
        )
        db.add(acct)
        db.commit()
    return acct


def _write_txn(db: Session, user_id: uuid.UUID, delta: int, reason: str,
               ref_id: str | None, balance_after: int) -> LoyaltyTransaction:
    txn = LoyaltyTransaction(
        id=uuid.uuid4(),
        user_id=user_id,
        delta=delta,
        reason=reason,
        reference_id=ref_id,
        balance_after=balance_after,
        created_at=_now(),
    )
    db.add(txn)
    return txn


def _acct_doc(a: LoyaltyAccount) -> dict:
    return {
        "user_id":          str(a.user_id),
        "balance":          a.balance,
        "lifetime_earned":  a.lifetime_earned,
        "lifetime_redeemed": a.lifetime_redeemed,
    }


def _txn_doc(t: LoyaltyTransaction) -> dict:
    return {
        "id":            str(t.id),
        "delta":         t.delta,
        "reason":        t.reason,
        "reference_id":  t.reference_id,
        "balance_after": t.balance_after,
        "created_at":    t.created_at.isoformat() if t.created_at else None,
    }


def _ref_doc(r: Referral) -> dict:
    return {
        "id":            str(r.id),
        "code":          r.code,
        "status":        r.status,
        "reward_points": r.reward_points,
        "referee_id":    str(r.referee_id) if r.referee_id else None,
        "used_at":       r.used_at.isoformat() if r.used_at else None,
        "expires_at":    r.expires_at.isoformat() if r.expires_at else None,
        "created_at":    r.created_at.isoformat() if r.created_at else None,
    }


# ── public API ────────────────────────────────────────────────────────────────

def generate_code(db: Session, user_id: uuid.UUID) -> dict:
    """Generate a fresh referral code for this user (dedup-safe)."""
    all_refs = db.execute(select(Referral)).scalars().all()
    existing_codes = {r.code for r in all_refs}
    code = _gen_code()
    while code in existing_codes:
        code = _gen_code()
    ref = Referral(
        id=uuid.uuid4(),
        referrer_id=user_id,
        code=code,
        status="pending",
        reward_points=REFERRAL_POINTS,
        expires_at=_now() + datetime.timedelta(days=CODE_TTL_DAYS),
        created_at=_now(),
    )
    db.add(ref)
    db.commit()
    return _ref_doc(ref)


def use_code(db: Session, referee_id: uuid.UUID, code: str) -> dict:
    """Redeem a referral code — awards points to referrer and bonus to referee."""
    all_refs = db.execute(select(Referral)).scalars().all()
    ref = next((r for r in all_refs if r.code == code), None)
    if not ref:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=404, error=ApiError(code="code_not_found", message="Invalid referral code"))
    if ref.status != "pending":
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=409, error=ApiError(code="code_used", message="Referral code already used or expired"))
    if ref.referrer_id == referee_id:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=400, error=ApiError(code="self_referral", message="Cannot use your own referral code"))

    now = _now()
    if ref.expires_at and ref.expires_at < now:
        ref.status = "expired"
        db.commit()
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=410, error=ApiError(code="code_expired", message="Referral code has expired"))

    # Mark referral as used
    ref.status = "used"
    ref.referee_id = referee_id
    ref.used_at = now

    # Award referrer
    referrer_acct = _get_or_create_account(db, ref.referrer_id)
    referrer_acct.balance += REFERRAL_POINTS
    referrer_acct.lifetime_earned += REFERRAL_POINTS
    _write_txn(db, ref.referrer_id, REFERRAL_POINTS, "referral", code, referrer_acct.balance)

    # Award referee signup bonus
    referee_acct = _get_or_create_account(db, referee_id)
    referee_acct.balance += SIGNUP_BONUS_POINTS
    referee_acct.lifetime_earned += SIGNUP_BONUS_POINTS
    _write_txn(db, referee_id, SIGNUP_BONUS_POINTS, "referral_signup", code, referee_acct.balance)

    db.commit()
    return {
        "referral": _ref_doc(ref),
        "referrer_points_awarded": REFERRAL_POINTS,
        "referee_bonus_awarded":   SIGNUP_BONUS_POINTS,
    }


def get_balance(db: Session, user_id: uuid.UUID) -> dict:
    acct = _get_or_create_account(db, user_id)
    return _acct_doc(acct)


def earn_points(db: Session, user_id: uuid.UUID, points: int, reason: str, ref_id: str | None = None) -> dict:
    if points <= 0:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=400, error=ApiError(code="invalid_points", message="Points must be > 0"))
    acct = _get_or_create_account(db, user_id)
    acct.balance += points
    acct.lifetime_earned += points
    _write_txn(db, user_id, points, reason, ref_id, acct.balance)
    db.commit()
    return _acct_doc(acct)


def redeem_points(db: Session, user_id: uuid.UUID, points: int, reason: str = "redemption") -> dict:
    if points <= 0:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=400, error=ApiError(code="invalid_points", message="Points must be > 0"))
    acct = _get_or_create_account(db, user_id)
    if acct.balance < points:
        from app.core.errors import ApiError, ApiException
        raise ApiException(status_code=402, error=ApiError(code="insufficient_points", message=f"Balance {acct.balance} < {points}"))
    acct.balance -= points
    acct.lifetime_redeemed += points
    _write_txn(db, user_id, -points, reason, None, acct.balance)
    db.commit()
    return _acct_doc(acct)


def get_history(db: Session, user_id: uuid.UUID, limit: int = 20, offset: int = 0) -> dict:
    all_txns = db.execute(select(LoyaltyTransaction)).scalars().all()
    user_txns = sorted([t for t in all_txns if t.user_id == user_id],
                       key=lambda t: t.created_at or _now(), reverse=True)
    return {
        "total":        len(user_txns),
        "limit":        limit,
        "offset":       offset,
        "transactions": [_txn_doc(t) for t in user_txns[offset: offset + limit]],
    }


def get_my_referrals(db: Session, user_id: uuid.UUID) -> dict:
    all_refs = db.execute(select(Referral)).scalars().all()
    created = [r for r in all_refs if r.referrer_id == user_id]
    used_by_me = [r for r in all_refs if r.referee_id == user_id]
    return {
        "created": [_ref_doc(r) for r in created],
        "used":    [_ref_doc(r) for r in used_by_me],
    }

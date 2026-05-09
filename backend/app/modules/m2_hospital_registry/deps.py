"""M2 — Hospital Registry: dependency helpers (role guards)."""
from __future__ import annotations

import uuid

from fastapi import Depends, HTTPException, status

from app.db.models import User, UserRole, HospitalAdmin
from app.modules.m1_identity_auth.deps import get_current_user
from app.db.session import get_session_factory
from sqlalchemy import select


def require_super_admin(current: User = Depends(get_current_user)) -> User:
    if current.role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="super_admin role required.",
        )
    return current


def require_hospital_admin_or_super(current: User = Depends(get_current_user)) -> User:
    if current.role not in (UserRole.HOSPITAL_ADMIN, UserRole.SUPER_ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="hospital_admin or super_admin role required.",
        )
    return current


def require_own_hospital_admin(
    hospital_id: uuid.UUID,
    current: User = Depends(get_current_user),
) -> User:
    """Allow super_admin unconditionally; hospital_admin only for their own hospital."""
    if current.role == UserRole.SUPER_ADMIN:
        return current
    if current.role != UserRole.HOSPITAL_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden.")

    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        link = db.execute(
            select(HospitalAdmin).where(
                HospitalAdmin.user_id == current.id,
                HospitalAdmin.hospital_id == hospital_id,
            )
        ).scalar_one_or_none()
        if link is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not an admin of this hospital.",
            )
    return current

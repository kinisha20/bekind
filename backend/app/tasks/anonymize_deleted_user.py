from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from celery import shared_task
from sqlalchemy import select

from app.db.session import get_session_factory
from app.db.models import User


@shared_task(name="anonymize_deleted_user")
def anonymize_deleted_user(user_id: str) -> dict:
    """
    DPDP right-to-erasure handler.

    Phase 0 only anonymizes user PII fields in `users`.
    Booking metadata is retained for audit purposes in later phases.
    """
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
        if user is None:
            return {"success": True, "skipped": True}

        # Replace phone with a stable numeric hash suffix to preserve unique constraint.
        phone_hash = hashlib.sha256(f"{user_id}".encode("utf-8")).hexdigest()
        anonymized_phone = phone_hash[:10]  # numeric digits are required by schema

        user.name = None
        user.email = None
        user.phone = anonymized_phone
        user.is_active = False

        db.add(user)
        db.commit()
        return {"success": True}


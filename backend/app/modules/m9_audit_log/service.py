"""
M9 Audit Log & Compliance Reporting — service layer.

Provides
--------
- emit()        — write a structured audit event (actor, action, resource)
- query()       — paginated, filtered retrieval of audit events
- summary()     — aggregate counts by action (for compliance dashboard)
- purge_old()   — admin: delete events older than N days (GDPR retention)

Design note: The AuditLog model stores events in the audit_log table.
In tests, the InMemoryDB routes these through the audit_logs list.
"""
from __future__ import annotations

import datetime
import uuid
from collections import defaultdict
from datetime import timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AuditLog
from app.db.session import get_session_factory


def _now() -> datetime.datetime:
    return datetime.datetime.now(timezone.utc)


# ── emit ──────────────────────────────────────────────────────────────────────

def emit(
    db: Session,
    action: str,
    actor_id: uuid.UUID | None = None,
    resource_id: str | None = None,
) -> dict:
    """Write a single audit event and return its serialised form."""
    entry = AuditLog(
        id=uuid.uuid4(),
        actor_id=actor_id,
        action=action,
        resource_id=resource_id,
        created_at=_now(),
    )
    db.add(entry)
    db.commit()
    return _serialise(entry)


def _serialise(e: AuditLog) -> dict:
    return {
        "id":          str(e.id),
        "actor_id":    str(e.actor_id) if e.actor_id else None,
        "action":      e.action,
        "resource_id": e.resource_id,
        "created_at":  e.created_at.isoformat() if e.created_at else None,
    }


# ── query ─────────────────────────────────────────────────────────────────────

def query(
    db: Session,
    action: str | None = None,
    actor_id: uuid.UUID | None = None,
    since: datetime.datetime | None = None,
    until: datetime.datetime | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """Return paginated, filtered audit events."""
    rows = db.execute(select(AuditLog)).scalars().all()

    # Filter
    if action:
        rows = [r for r in rows if r.action == action]
    if actor_id:
        rows = [r for r in rows if r.actor_id == actor_id]
    if since:
        rows = [r for r in rows if r.created_at and r.created_at >= since]
    if until:
        rows = [r for r in rows if r.created_at and r.created_at <= until]

    rows = sorted(rows, key=lambda x: x.created_at or _now(), reverse=True)
    total = len(rows)
    page = rows[offset: offset + limit]

    return {
        "total":  total,
        "limit":  limit,
        "offset": offset,
        "items":  [_serialise(r) for r in page],
    }


# ── summary ───────────────────────────────────────────────────────────────────

def summary(db: Session) -> dict[str, Any]:
    """Return aggregate counts per action for the compliance dashboard."""
    rows = db.execute(select(AuditLog)).scalars().all()

    counts: dict[str, int] = defaultdict(int)
    for r in rows:
        counts[r.action] += 1

    actor_set: set = {r.actor_id for r in rows if r.actor_id}
    return {
        "total_events":    len(rows),
        "unique_actors":   len(actor_set),
        "by_action":       dict(counts),
    }


# ── purge ─────────────────────────────────────────────────────────────────────

def purge_old(db: Session, days: int = 365) -> dict[str, int]:
    """Delete audit events older than `days` days (GDPR retention policy)."""
    cutoff = _now() - datetime.timedelta(days=days)
    rows = db.execute(select(AuditLog)).scalars().all()
    old = [r for r in rows if r.created_at and r.created_at < cutoff]
    for r in old:
        db.delete(r)
    db.commit()
    return {"deleted": len(old), "cutoff_days": days}

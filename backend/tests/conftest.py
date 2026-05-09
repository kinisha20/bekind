"""
conftest.py – BeKind API test suite shared fixtures (168 test cases).

Architecture
------------
* No live Postgres, Redis, or Celery required.
* InMemoryRedis   → replaces RedisClient
* InMemoryDB      → replaces SQLAlchemy session factory
* _FakeCelery     → runs anonymize_deleted_user synchronously in-process
* TestClient      → FastAPI ASGI (no network)
"""
from __future__ import annotations

import datetime
import time
import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient


# ─────────────────────────────────────────────────────────────
# 1.  In-memory Redis stub
# ─────────────────────────────────────────────────────────────

class InMemoryRedis:
    def __init__(self) -> None:
        self._store: dict[str, tuple[str, float | None]] = {}

    def _now(self) -> float:
        return time.time()

    def _live(self, key: str) -> bool:
        entry = self._store.get(key)
        if entry is None:
            return False
        _, exp = entry
        if exp is not None and exp <= self._now():
            self._store.pop(key, None)
            return False
        return True

    def get(self, key: str) -> str | None:
        return self._store[key][0] if self._live(key) else None

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        exp = self._now() + ttl_seconds if ttl_seconds else None
        self._store[key] = (str(value), exp)

    def delete(self, key: str) -> None:
        self._store.pop(key, None)

    def setnx(self, key: str, value: str, ttl_seconds: int = 30) -> bool:
        """Set key only if not exists. Returns True if set, False if already exists."""
        if self._live(key):
            return False
        self.set(key, value, ttl_seconds=ttl_seconds)
        return True

    def incr(self, key: str, amount: int = 1, ttl_seconds: int | None = None) -> int:
        cur = self.get(key)
        new_val = (int(cur) if cur else 0) + amount
        self.set(key, str(new_val), ttl_seconds=ttl_seconds or 3600)
        return new_val

    def flush(self) -> None:
        self._store.clear()


# ─────────────────────────────────────────────────────────────
# 2.  In-memory DB stub
# ─────────────────────────────────────────────────────────────

class InMemoryDB:
    """Callable session factory: InMemoryDB()() → _Session context manager."""

    def __init__(self) -> None:
        # M1 stores
        self.users_by_phone: dict[str, Any] = {}
        self.users_by_id: dict[uuid.UUID, Any] = {}
        self.refresh_tokens: dict[str, Any] = {}   # token_hash → RefreshToken
        # M2 stores
        self.hospitals_by_id: dict[uuid.UUID, Any] = {}
        self.hospitals_by_slug: dict[str, Any] = {}
        self.hospital_admins: list[Any] = []
        self.doctors_by_id: dict[uuid.UUID, Any] = {}
        # M3 pricing stores
        self.services_by_id: dict[uuid.UUID, Any] = {}
        self.services_by_slug: dict[str, Any] = {}
        self.hospital_services: dict[tuple, Any] = {}  # (hospital_id, service_id) → obj
        self.price_history: list[Any] = []
        self.price_alerts_by_id: dict[uuid.UUID, Any] = {}
        self.price_flags: list[Any] = []
        # M3 slot/appointment stores
        self.slots_by_id: dict[uuid.UUID, Any] = {}
        self.bookings_by_id: dict[uuid.UUID, Any] = {}
        self.bookings_by_ref: dict[str, Any] = {}
        # M4 payment store
        self.payments_by_id: dict[uuid.UUID, Any] = {}
        # M5 reviews store
        self.reviews_by_id: dict[uuid.UUID, Any] = {}
        # M8 consent store
        self.consent_logs: list[Any] = []
        # M9 audit log store
        self.audit_logs: list[Any] = []
        # M12 waitlist store
        self.waitlist_entries: list[Any] = []
        # M13 loyalty stores
        self.referrals: list[Any] = []
        self.loyalty_accounts: list[Any] = []
        self.loyalty_transactions: list[Any] = []
        # M14 telemedicine stores
        self.virtual_sessions: list[Any] = []
        self.session_messages: list[Any] = []
        # M15 prescription stores
        self.prescriptions: list[Any] = []
        self.clinical_notes: list[Any] = []

    def __call__(self):
        return _Session(self)

    def flush(self) -> None:
        self.users_by_phone.clear()
        self.users_by_id.clear()
        self.refresh_tokens.clear()
        self.hospitals_by_id.clear()
        self.hospitals_by_slug.clear()
        self.hospital_admins.clear()
        self.doctors_by_id.clear()
        self.services_by_id.clear()
        self.services_by_slug.clear()
        self.hospital_services.clear()
        self.price_history.clear()
        self.price_alerts_by_id.clear()
        self.price_flags.clear()
        self.slots_by_id.clear()
        self.bookings_by_id.clear()
        self.bookings_by_ref.clear()
        self.payments_by_id.clear()
        self.reviews_by_id.clear()
        self.consent_logs.clear()
        self.audit_logs.clear()
        self.waitlist_entries.clear()
        self.referrals.clear()
        self.loyalty_accounts.clear()
        self.loyalty_transactions.clear()
        self.virtual_sessions.clear()
        self.session_messages.clear()
        self.prescriptions.clear()
        self.clinical_notes.clear()

    def delete_user(self, user_id: uuid.UUID) -> None:
        """Synchronously remove user (called by FakeCelery on anonymize task)."""
        user = self.users_by_id.pop(user_id, None)
        if user:
            self.users_by_phone.pop(getattr(user, "phone", None), None)


class _Session:
    def __init__(self, db: InMemoryDB) -> None:
        self._db = db
        self._pending: list[Any] = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def add(self, obj: Any) -> None:
        self._pending.append(obj)

    def commit(self) -> None:
        from app.db.models import (
            User, RefreshToken, Hospital, HospitalAdmin,
            Service, HospitalService, PriceHistory, PriceAlert, PriceFlag,
            Doctor, Slot, Booking, Payment, Review, ConsentLog, AuditLog, WaitlistEntry,
            Referral, LoyaltyAccount, LoyaltyTransaction,
            VirtualSession, SessionMessage,
            Prescription, ClinicalNote,
        )
        now = datetime.datetime.now(datetime.timezone.utc)
        for obj in self._pending:
            if isinstance(obj, User):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                self._db.users_by_phone[obj.phone] = obj
                self._db.users_by_id[obj.id] = obj
            elif isinstance(obj, RefreshToken):
                self._db.refresh_tokens[obj.token_hash] = obj
            elif isinstance(obj, Hospital):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                if obj.updated_at is None:
                    obj.updated_at = now
                self._db.hospitals_by_id[obj.id] = obj
                self._db.hospitals_by_slug[obj.slug] = obj
            elif isinstance(obj, HospitalAdmin):
                self._db.hospital_admins.append(obj)
            elif isinstance(obj, Doctor):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                self._db.doctors_by_id[obj.id] = obj
            elif isinstance(obj, Service):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                self._db.services_by_id[obj.id] = obj
                self._db.services_by_slug[obj.slug] = obj
            elif isinstance(obj, HospitalService):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.last_verified_at is None:
                    obj.last_verified_at = now
                key = (obj.hospital_id, obj.service_id)
                self._db.hospital_services[key] = obj
            elif isinstance(obj, PriceHistory):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.recorded_at is None:
                    obj.recorded_at = now
                self._db.price_history.append(obj)
            elif isinstance(obj, PriceAlert):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                self._db.price_alerts_by_id[obj.id] = obj
            elif isinstance(obj, PriceFlag):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                self._db.price_flags.append(obj)
            elif isinstance(obj, Slot):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                self._db.slots_by_id[obj.id] = obj
            elif isinstance(obj, Booking):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.booked_at is None:
                    obj.booked_at = now
                if obj.updated_at is None:
                    obj.updated_at = now
                self._db.bookings_by_id[obj.id] = obj
                self._db.bookings_by_ref[obj.booking_ref] = obj
            elif isinstance(obj, Payment):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                if obj.updated_at is None:
                    obj.updated_at = now
                self._db.payments_by_id[obj.id] = obj
            elif isinstance(obj, Review):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                if obj.updated_at is None:
                    obj.updated_at = now
                self._db.reviews_by_id[obj.id] = obj
            elif isinstance(obj, ConsentLog):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.consented_at is None:
                    obj.consented_at = now
                self._db.consent_logs.append(obj)
            elif isinstance(obj, AuditLog):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                self._db.audit_logs.append(obj)
            elif isinstance(obj, WaitlistEntry):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                if obj.updated_at is None:
                    obj.updated_at = now
                self._db.waitlist_entries.append(obj)
            elif isinstance(obj, Referral):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                self._db.referrals.append(obj)
            elif isinstance(obj, LoyaltyAccount):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.updated_at is None:
                    obj.updated_at = now
                # upsert by user_id
                self._db.loyalty_accounts = [a for a in self._db.loyalty_accounts if a.user_id != obj.user_id]
                self._db.loyalty_accounts.append(obj)
            elif isinstance(obj, LoyaltyTransaction):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                self._db.loyalty_transactions.append(obj)
            elif isinstance(obj, VirtualSession):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                if obj.updated_at is None:
                    obj.updated_at = now
                # upsert by id (handles status mutations)
                self._db.virtual_sessions = [s for s in self._db.virtual_sessions if s.id != obj.id]
                self._db.virtual_sessions.append(obj)
            elif isinstance(obj, SessionMessage):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                self._db.session_messages.append(obj)
            elif isinstance(obj, Prescription):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                if obj.updated_at is None:
                    obj.updated_at = now
                self._db.prescriptions = [p for p in self._db.prescriptions if p.id != obj.id]
                self._db.prescriptions.append(obj)
            elif isinstance(obj, ClinicalNote):
                if obj.id is None:
                    obj.id = uuid.uuid4()
                if obj.created_at is None:
                    obj.created_at = now
                if obj.updated_at is None:
                    obj.updated_at = now
                self._db.clinical_notes = [n for n in self._db.clinical_notes if n.id != obj.id]
                self._db.clinical_notes.append(obj)
            elif isinstance(obj, tuple) and len(obj) == 2 and obj[0] == "__delete__":
                # Handle delete() requests
                target = obj[1]
                if isinstance(target, AuditLog):
                    self._db.audit_logs = [x for x in self._db.audit_logs if x.id != target.id]
                elif isinstance(target, Doctor):
                    self._db.doctors_by_id.pop(getattr(target, "id", None), None)
                elif isinstance(target, WaitlistEntry):
                    self._db.waitlist_entries = [x for x in self._db.waitlist_entries if x.id != target.id]
        self._pending.clear()


    def refresh(self, obj: Any) -> None:
        if getattr(obj, "id", None) is None:
            obj.id = uuid.uuid4()
        if getattr(obj, "created_at", None) is None:
            obj.created_at = datetime.datetime.now(datetime.timezone.utc)
        if getattr(obj, "updated_at", None) is None:
            obj.updated_at = datetime.datetime.now(datetime.timezone.utc)

    def close(self) -> None:
        """No-op close — InMemoryDB persists independently of the session."""
        pass

    def delete(self, obj: Any) -> None:
        """Mark obj for deletion; committed by commit()."""
        self._pending.append(("__delete__", obj))

    def execute(self, stmt: Any) -> "_Result":
        return _Result(self._db, stmt)

    def scalars(self) -> "_ScalarsResult":
        return _ScalarsResult([])


def _extract_where(stmt: Any) -> tuple[str | None, Any]:
    """
    Extract (column_name, value) from a simple binary WHERE clause.
    Works with SQLAlchemy 1.4 and 2.x.
    """
    try:
        wc = stmt.whereclause
        if wc is None:
            return None, None
        left = wc.left
        right = wc.right
        col = left.key if hasattr(left, "key") else str(left)
        val = getattr(right, "value", None)
        if val is None:
            val = getattr(right, "effective_value", None)
        return col, val
    except Exception:
        return None, None


class _ScalarsResult:
    def __init__(self, items: list) -> None:
        self._items = items

    def all(self) -> list:
        return self._items

    def first(self) -> Any:
        return self._items[0] if self._items else None

    def one_or_none(self) -> Any:
        return self._items[0] if len(self._items) == 1 else None


class _Result:
    def __init__(self, db: InMemoryDB, stmt: Any) -> None:
        self._db = db
        self._stmt = stmt

    def _resolve_entity(self):
        """Determine which entity type the statement targets."""
        try:
            # SQLAlchemy 2.x: froms list gives us the mapped table
            froms = list(self._stmt.froms)
            if froms:
                table_name = froms[0].name
                return table_name
        except Exception:
            pass
        return None

    def scalars(self) -> "_ScalarsResult":
        """Return all matching rows from the correct store."""
        table = self._resolve_entity()
        col, val = _extract_where(self._stmt)

        if table == "users":
            items = list(self._db.users_by_id.values())
            if col == "id" and val is not None:
                items = [u for u in items if u.id == val]
            elif col == "phone" and val is not None:
                items = [u for u in items if u.phone == val]
            return _ScalarsResult(items)

        if table == "hospitals":
            items = list(self._db.hospitals_by_id.values())
            if col == "id" and val is not None:
                items = [h for h in items if h.id == val]
            elif col == "slug" and val is not None:
                items = [h for h in items if h.slug == val]
            elif col == "is_active":
                items = [h for h in items if h.is_active == val]
            elif col == "is_verified":
                items = [h for h in items if h.is_verified == val]
            return _ScalarsResult(items)

        if table == "services":
            items = list(self._db.services_by_id.values())
            if col == "id" and val is not None:
                items = [s for s in items if s.id == val]
            elif col == "slug" and val is not None:
                items = [s for s in items if s.slug == val]
            return _ScalarsResult(items)

        if table == "hospital_services":
            items = list(self._db.hospital_services.values())
            return _ScalarsResult(items)

        if table == "price_history":
            return _ScalarsResult(list(self._db.price_history))

        if table == "price_alerts":
            items = list(self._db.price_alerts_by_id.values())
            if col == "user_id" and val is not None:
                items = [a for a in items if a.user_id == val]
            elif col == "id" and val is not None:
                items = [a for a in items if a.id == val]
            return _ScalarsResult(items)

        if table == "price_flags":
            items = list(self._db.price_flags)
            if col == "hospital_id" and val is not None:
                items = [f for f in items if f.hospital_id == val]
            elif col == "service_id" and val is not None:
                items = [f for f in items if f.service_id == val]
            elif col == "user_id" and val is not None:
                items = [f for f in items if f.user_id == val]
            return _ScalarsResult(items)

        if table == "hospital_admins":
            items = list(self._db.hospital_admins)
            return _ScalarsResult(items)

        if table == "doctors":
            items = list(self._db.doctors_by_id.values())
            if col == "id" and val is not None:
                items = [d for d in items if d.id == val]
            return _ScalarsResult(items)

        if table == "slots":
            items = list(self._db.slots_by_id.values())
            if col == "id" and val is not None:
                items = [s for s in items if s.id == val]
            return _ScalarsResult(items)

        if table == "bookings":
            items = list(self._db.bookings_by_id.values())
            if col == "id" and val is not None:
                items = [b for b in items if b.id == val]
            elif col == "user_id" and val is not None:
                items = [b for b in items if b.user_id == val]
            elif col == "booking_ref" and val is not None:
                items = [b for b in items if b.booking_ref == val]
            return _ScalarsResult(items)

        if table == "payments":
            items = list(self._db.payments_by_id.values())
            if col == "id" and val is not None:
                items = [p for p in items if p.id == val]
            elif col == "booking_id" and val is not None:
                items = [p for p in items if p.booking_id == val]
            elif col == "user_id" and val is not None:
                items = [p for p in items if p.user_id == val]
            return _ScalarsResult(items)

        if table == "reviews":
            items = list(self._db.reviews_by_id.values())
            if col == "id" and val is not None:
                items = [r for r in items if r.id == val]
            elif col == "user_id" and val is not None:
                items = [r for r in items if r.user_id == val]
            elif col == "hospital_id" and val is not None:
                items = [r for r in items if r.hospital_id == val]
            return _ScalarsResult(items)

        if table == "consent_logs":
            items = list(self._db.consent_logs)
            if col == "user_id" and val is not None:
                items = [c for c in items if c.user_id == val]
            elif col == "id" and val is not None:
                items = [c for c in items if c.id == val]
            return _ScalarsResult(items)

        if table == "audit_log":
            items = list(self._db.audit_logs)
            if col == "actor_id" and val is not None:
                items = [a for a in items if a.actor_id == val]
            elif col == "action" and val is not None:
                items = [a for a in items if a.action == val]
            elif col == "id" and val is not None:
                items = [a for a in items if a.id == val]
            return _ScalarsResult(items)

        if table == "waitlist_entries":
            items = list(self._db.waitlist_entries)
            if col == "user_id" and val is not None:
                items = [w for w in items if w.user_id == val]
            elif col == "slot_id" and val is not None:
                items = [w for w in items if w.slot_id == val]
            elif col == "id" and val is not None:
                items = [w for w in items if w.id == val]
            return _ScalarsResult(items)

        if table == "referrals":
            items = list(self._db.referrals)
            if col == "referrer_id" and val is not None:
                items = [r for r in items if r.referrer_id == val]
            elif col == "referee_id" and val is not None:
                items = [r for r in items if r.referee_id == val]
            elif col == "id" and val is not None:
                items = [r for r in items if r.id == val]
            elif col == "code" and val is not None:
                items = [r for r in items if r.code == val]
            return _ScalarsResult(items)

        if table == "loyalty_accounts":
            items = list(self._db.loyalty_accounts)
            if col == "user_id" and val is not None:
                items = [a for a in items if a.user_id == val]
            elif col == "id" and val is not None:
                items = [a for a in items if a.id == val]
            return _ScalarsResult(items)

        if table == "loyalty_transactions":
            items = list(self._db.loyalty_transactions)
            if col == "user_id" and val is not None:
                items = [t for t in items if t.user_id == val]
            elif col == "id" and val is not None:
                items = [t for t in items if t.id == val]
            return _ScalarsResult(items)

        if table == "virtual_sessions":
            items = list(self._db.virtual_sessions)
            if col == "id" and val is not None:
                items = [s for s in items if s.id == val]
            elif col == "patient_id" and val is not None:
                items = [s for s in items if s.patient_id == val]
            elif col == "doctor_id" and val is not None:
                items = [s for s in items if s.doctor_id == val]
            elif col == "booking_id" and val is not None:
                items = [s for s in items if s.booking_id == val]
            return _ScalarsResult(items)

        if table == "session_messages":
            items = list(self._db.session_messages)
            if col == "session_id" and val is not None:
                items = [m for m in items if m.session_id == val]
            elif col == "id" and val is not None:
                items = [m for m in items if m.id == val]
            return _ScalarsResult(items)

        if table == "prescriptions":
            items = list(self._db.prescriptions)
            if col == "id" and val is not None:
                items = [p for p in items if p.id == val]
            elif col == "patient_id" and val is not None:
                items = [p for p in items if p.patient_id == val]
            elif col == "doctor_id" and val is not None:
                items = [p for p in items if p.doctor_id == val]
            elif col == "booking_id" and val is not None:
                items = [p for p in items if p.booking_id == val]
            return _ScalarsResult(items)

        if table == "clinical_notes":
            items = list(self._db.clinical_notes)
            if col == "id" and val is not None:
                items = [n for n in items if n.id == val]
            elif col == "doctor_id" and val is not None:
                items = [n for n in items if n.doctor_id == val]
            elif col == "booking_id" and val is not None:
                items = [n for n in items if n.booking_id == val]
            return _ScalarsResult(items)

        # Fallback
        return _ScalarsResult([])

    def scalar_one_or_none(self) -> Any:
        col, val = _extract_where(self._stmt)
        if col is None:
            # Try scalars fallback
            result = self.scalars().all()
            return result[0] if result else None
        if col == "phone":
            return self._db.users_by_phone.get(val)
        if col == "id":
            # Check all id-indexed stores
            result = self._db.users_by_id.get(val)
            if result is not None:
                return result
            result = self._db.hospitals_by_id.get(val)
            if result is not None:
                return result
            result = self._db.services_by_id.get(val)
            if result is not None:
                return result
            result = self._db.price_alerts_by_id.get(val)
            if result is not None:
                return result
            result = self._db.doctors_by_id.get(val)
            if result is not None:
                return result
            result = self._db.slots_by_id.get(val)
            if result is not None:
                return result
            result = self._db.bookings_by_id.get(val)
            if result is not None:
                return result
            result = self._db.payments_by_id.get(val)
            if result is not None:
                return result
            result = self._db.reviews_by_id.get(val)
            if result is not None:
                return result
            return None
        if col == "token_hash":
            return self._db.refresh_tokens.get(val)
        if col == "slug":
            result = self._db.hospitals_by_slug.get(val)
            if result is not None:
                return result
            result = self._db.services_by_slug.get(val)
            if result is not None:
                return result
            return None
        # Fallback: try scalars
        result = self.scalars().all()
        return result[0] if result else None

    def scalar_one(self) -> Any:
        r = self.scalar_one_or_none()
        if r is None:
            raise Exception("Expected one row, got none")
        return r

    def scalar(self) -> Any:
        """For aggregate queries (COUNT, etc.) return 0."""
        return 0

    def all(self) -> list:
        return self.scalars().all()


# ─────────────────────────────────────────────────────────────
# 3.  Celery stub — runs anonymize task synchronously
# ─────────────────────────────────────────────────────────────

class _FakeCelery:
    """No-op Celery. For anonymize_deleted_user it removes user from InMemoryDB."""

    def __init__(self, db: InMemoryDB | None = None) -> None:
        self._db = db
        self.calls: list[dict] = []   # records .delay() invocations for test assertions

    def send_task(self, name: str, args: list | None = None, **kwargs) -> None:
        if name == "anonymize_deleted_user" and args and self._db is not None:
            try:
                uid = uuid.UUID(args[0])
                self._db.delete_user(uid)
            except Exception:
                pass

    def task(self, *dargs, **dkwargs):
        """Decorator factory: @celery_app.task(name=..., bind=True, ...)"""
        def decorator(fn):
            class _FakeTask:
                name = dkwargs.get("name", fn.__name__)

                def delay(self_inner, *args, **kwargs):
                    return None   # no-op in tests

                def apply_async(self_inner, *args, **kwargs):
                    return None

                def __call__(self_inner, *args, **kwargs):
                    return fn(*args, **kwargs)

            task_obj = _FakeTask()
            # Store on the fake celery for discovery
            return task_obj

        # Support both @celery_app.task and @celery_app.task(name=...)
        if len(dargs) == 1 and callable(dargs[0]):
            return decorator(dargs[0])
        return decorator


# ─────────────────────────────────────────────────────────────
# 4.  Environment + settings fixtures
# ─────────────────────────────────────────────────────────────

ENV_OVERRIDES = {
    "DATABASE_URL":                "postgresql+psycopg://user:pass@localhost:5432/db",
    "REDIS_URL":                   "redis://localhost:6379/0",
    "ELASTICSEARCH_URL":           "http://localhost:9200",
    "JWT_SECRET":                  "test_access_secret_minimum_32_chars_ok",
    "JWT_REFRESH_SECRET":          "test_refresh_secret_minimum_32_chars_ok",
    "ACCESS_TOKEN_EXPIRE_MINUTES": "15",
    "REFRESH_TOKEN_EXPIRE_DAYS":   "30",
    "OTP_TTL_SECONDS":             "60",
    "OTP_LOCKOUT_AFTER":           "3",
    "OTP_LOCKOUT_SECONDS":         "600",
    "OTP_DELIVERY_MODE":           "console",
    "TWILIO_ENABLED":              "false",
    "CORS_ORIGINS":                "http://localhost:3000",
    "LOG_LEVEL":                   "INFO",
}


@pytest.fixture(autouse=True)
def _patch_env(monkeypatch):
    for k, v in ENV_OVERRIDES.items():
        monkeypatch.setenv(k, v)
    from app.core import settings as s
    s.get_settings.cache_clear()
    yield
    s.get_settings.cache_clear()


# ─────────────────────────────────────────────────────────────
# 5.  Core fixtures
# ─────────────────────────────────────────────────────────────

@pytest.fixture()
def fake_redis() -> InMemoryRedis:
    return InMemoryRedis()


@pytest.fixture()
def fake_db() -> InMemoryDB:
    return InMemoryDB()


@pytest.fixture()
def client(monkeypatch, fake_redis, fake_db):
    """
    FastAPI TestClient wired to in-memory stubs.

    Patching strategy
    -----------------
    * Redis: patch `rc._singleton` (the global singleton) so that the
      ORIGINAL `get_redis()` function (used by rate_limit.py etc.) also
      returns `fake_redis`.  Also patch `svc.get_redis` for belt-and-braces.
    * DB: patch at SOURCE module (app.db.session) + every importing module.
    * Celery: _FakeCelery(fake_db) runs anonymize task synchronously.
    * Rate limiter dep: patch the module attribute; note this does NOT affect
      already-compiled Depends() objects, but the REAL rate_limit dependency
      will use `fake_redis` because we patched `rc._singleton`.
    """
    import app.core.redis_client as rc
    import app.db.session as db_session
    import app.modules.m1_identity_auth.service as svc
    import app.modules.m1_identity_auth.routes as routes
    import app.core.celery_app as celery_mod

    # ── Redis ────────────────────────────────────────────────────
    monkeypatch.setattr(rc, "_singleton", fake_redis)
    monkeypatch.setattr(rc, "get_redis", lambda: fake_redis)
    monkeypatch.setattr(svc, "get_redis", lambda: fake_redis)

    # ── DB: patch at source + importing aliases ───────────────────
    monkeypatch.setattr(db_session, "_engine", True)          # non-None → skips connect
    monkeypatch.setattr(db_session, "_SessionLocal", fake_db)
    monkeypatch.setattr(db_session, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(svc, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(routes, "get_session_factory", lambda: fake_db)

    # ── M2 / M3 service modules ───────────────────────────────────
    import app.modules.m2_hospital_registry.service as m2_svc
    import app.modules.m2_hospital_registry.deps as m2_deps
    import app.modules.m3_service_pricing.service as m3_svc
    import app.modules.m3_slot_appointment.service as m3b_svc
    import app.modules.m4_payments.service as m4_svc
    import app.modules.m5_reviews.service as m5_svc

    monkeypatch.setattr(m2_svc, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m2_deps, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m3_svc, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m3b_svc, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m4_svc, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m5_svc, "get_session_factory", lambda: fake_db)

    import app.modules.m7_admin_analytics.routes as m7_routes
    import app.modules.m7_admin_analytics.service as m7_svc
    monkeypatch.setattr(m7_routes, "get_session_factory", lambda: fake_db)

    import app.modules.m6_notifications.service as m6_svc
    fake_celery = _FakeCelery(fake_db)
    monkeypatch.setattr(m6_svc, "_log", [])         # reset log between tests
    monkeypatch.setattr(m6_svc, "celery_app", fake_celery)  # intercept send_task

    import app.modules.m8_consent_gdpr.routes as m8_routes
    import app.modules.m8_consent_gdpr.service as m8_svc
    monkeypatch.setattr(m8_routes, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m8_svc, "get_session_factory", lambda: fake_db)

    import app.modules.m9_audit_log.routes as m9_routes
    import app.modules.m9_audit_log.service as m9_svc
    monkeypatch.setattr(m9_routes, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m9_svc, "get_session_factory", lambda: fake_db)

    import app.modules.m10_search.routes as m10_routes
    import app.modules.m10_search.service as m10_svc
    monkeypatch.setattr(m10_routes, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m10_svc, "get_es", lambda: None)  # force DB fallback

    import app.modules.m11_doctors.routes as m11_routes
    import app.modules.m11_doctors.service as m11_svc
    monkeypatch.setattr(m11_routes, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m11_svc, "get_session_factory", lambda: fake_db)

    import app.modules.m12_waitlist.routes as m12_routes
    import app.modules.m12_waitlist.service as m12_svc
    monkeypatch.setattr(m12_routes, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m12_svc, "get_session_factory", lambda: fake_db)

    import app.modules.m13_loyalty.routes as m13_routes
    import app.modules.m13_loyalty.service as m13_svc
    monkeypatch.setattr(m13_routes, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m13_svc, "get_session_factory", lambda: fake_db)

    import app.modules.m14_telemedicine.routes as m14_routes
    import app.modules.m14_telemedicine.service as m14_svc
    monkeypatch.setattr(m14_routes, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m14_svc, "get_session_factory", lambda: fake_db)

    import app.modules.m15_prescriptions.routes as m15_routes
    import app.modules.m15_prescriptions.service as m15_svc
    monkeypatch.setattr(m15_routes, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m15_svc, "get_session_factory", lambda: fake_db)

    import app.modules.m17_emergency.routes as m17_routes
    import app.modules.m17_emergency.service as m17_svc
    monkeypatch.setattr(m17_routes, "get_session_factory", lambda: fake_db)
    monkeypatch.setattr(m17_svc, "get_session_factory", lambda: fake_db)


    # ── Celery (aware of fake_db so delete works) ─────────────────
    monkeypatch.setattr(celery_mod, "celery_app", _FakeCelery(fake_db))

    # ── Rate limiter dep attribute (doesn't affect compiled Depends) ─
    monkeypatch.setattr(routes, "auth_rate_limit_dep", lambda: None)

    from app.main import create_app
    application = create_app()
    with TestClient(application, raise_server_exceptions=False) as c:
        yield c


# ─────────────────────────────────────────────────────────────
# 6.  Reusable login helper
# ─────────────────────────────────────────────────────────────

def login_flow(
    client: TestClient,
    fake_redis: InMemoryRedis,
    fake_db: InMemoryDB | None = None,
    phone: str = "9876543210",
) -> dict:
    """
    Complete OTP login: send → read OTP from fake_redis → verify.
    Returns the ``data`` dict: {access_token, refresh_token, user}.
    """
    r = client.post("/v1/auth/otp/send", json={"phone": phone})
    assert r.status_code == 200, f"OTP send failed ({r.status_code}): {r.text}"

    otp = fake_redis.get(f"otp:{phone}")
    assert otp, f"OTP not in fake_redis for phone={phone}"

    r2 = client.post("/v1/auth/otp/verify", json={"phone": phone, "otp": otp})
    assert r2.status_code == 200, f"OTP verify failed ({r2.status_code}): {r2.text}"

    return r2.json()["data"]


# ─────────────────────────────────────────────────────────────
# 7.  Domain-level seeder helpers (used by M2/M3 tests)
# ─────────────────────────────────────────────────────────────

def seed_super_admin_tokens(
    client: TestClient,
    fake_redis: InMemoryRedis,
    fake_db: InMemoryDB,
    phone: str = "9000000001",
) -> dict:
    """
    Login and promote the resulting user to super_admin in fake_db.
    Returns the token data dict including access_token.
    """
    from app.db.models import UserRole
    tokens = login_flow(client, fake_redis, fake_db, phone=phone)
    uid = uuid.UUID(tokens["user"]["id"])
    user = fake_db.users_by_id.get(uid)
    if user:
        user.role = UserRole.SUPER_ADMIN
    return tokens


def seed_hospital(fake_db: InMemoryDB, **kwargs) -> Any:
    """
    Insert a Hospital object directly into the fake_db (bypasses API).
    Returns the Hospital instance.
    """
    from app.db.models import Hospital, HospitalType
    import uuid as _uuid
    defaults = dict(
        id=_uuid.uuid4(),
        name="Test Hospital",
        slug="test-hospital",
        lat=28.6,
        lng=77.2,
        area="Connaught Place",
        city="Delhi",
        address="123, Test Road, Delhi",
        phone="9999999999",
        is_verified=True,
        is_active=True,
        emergency_available=False,
        verification_status="verified",
        overall_rating=4.2,
        total_reviews=15,
        hospital_type=HospitalType.PRIVATE,
    )
    defaults.update(kwargs)
    # Derive verification_status from is_verified/is_active if not explicitly set
    if "verification_status" not in kwargs:
        if not defaults["is_active"]:
            defaults["verification_status"] = "suspended"
        elif defaults["is_verified"]:
            defaults["verification_status"] = "verified"
        else:
            defaults["verification_status"] = "unverified"
    h = Hospital(**defaults)
    import datetime as _dt
    h.created_at = _dt.datetime.now(_dt.timezone.utc)
    h.updated_at = _dt.datetime.now(_dt.timezone.utc)
    fake_db.hospitals_by_id[h.id] = h
    fake_db.hospitals_by_slug[h.slug] = h
    return h


def seed_service(fake_db: InMemoryDB, **kwargs) -> Any:
    """
    Insert a Service object directly into the fake_db.
    Returns the Service instance.
    """
    from app.db.models import Service
    import uuid as _uuid
    defaults = dict(
        id=_uuid.uuid4(),
        name="MRI Brain",
        slug="mri-brain",
        category="imaging",
        description="Magnetic resonance imaging of the brain",
        icon_url=None,
    )
    defaults.update(kwargs)
    s = Service(**defaults)
    import datetime as _dt
    s.created_at = _dt.datetime.now(_dt.timezone.utc)
    s.updated_at = _dt.datetime.now(_dt.timezone.utc)
    fake_db.services_by_id[s.id] = s
    fake_db.services_by_slug[s.slug] = s
    return s


def seed_doctor(fake_db: InMemoryDB, hospital_id: Any, **kwargs) -> Any:
    """Insert a Doctor directly into the fake_db. Returns the Doctor instance."""
    from app.db.models import Doctor
    import uuid as _uuid
    defaults = dict(
        id=_uuid.uuid4(),
        hospital_id=hospital_id,
        name="Dr. Test",
        specialization="Radiology",
        qualification="MBBS, MD",
        experience_years=5,
        consultation_fee=500.0,
        rating=0.0,
        available_today=True,
    )
    defaults.update(kwargs)
    d = Doctor(**defaults)
    fake_db.doctors_by_id[d.id] = d
    return d


def seed_slot(fake_db: InMemoryDB, hospital_id: Any, **kwargs) -> Any:
    """Insert a Slot directly into the fake_db. Returns the Slot instance."""
    from app.db.models import Slot, SlotStatus, SlotType
    import uuid as _uuid
    import datetime as _dt
    tomorrow = (_dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(days=3)).date()
    defaults = dict(
        id=_uuid.uuid4(),
        hospital_id=hospital_id,
        doctor_id=None,
        date=tomorrow,
        start_time=_dt.time(10, 0),
        end_time=_dt.time(10, 30),
        status=SlotStatus.AVAILABLE,
        slot_type=SlotType.CONSULTATION,
    )
    defaults.update(kwargs)
    s = Slot(**defaults)
    fake_db.slots_by_id[s.id] = s
    return s


def seed_payment(fake_db: InMemoryDB, booking_id: Any, user_id: Any, **kwargs) -> Any:
    """Insert a Payment directly into the fake_db. Returns the Payment instance."""
    from app.db.models import Payment, PaymentTransactionStatus
    import uuid as _uuid
    import datetime as _dt
    now = _dt.datetime.now(_dt.timezone.utc)
    defaults = dict(
        id=_uuid.uuid4(),
        booking_id=booking_id,
        user_id=user_id,
        razorpay_order_id="order_" + _uuid.uuid4().hex[:16],
        razorpay_payment_id=None,
        razorpay_signature=None,
        amount=1927.0,
        currency="INR",
        base_price=1600.0,
        convenience_fee=150.0,
        cgst=157.5,
        sgst=157.5,
        status=PaymentTransactionStatus.INITIATED,
        refund_id=None,
        refund_amount=None,
        refunded_at=None,
        created_at=now,
        updated_at=now,
    )
    defaults.update(kwargs)
    p = Payment(**defaults)
    fake_db.payments_by_id[p.id] = p
    return p



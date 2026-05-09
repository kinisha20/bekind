"""
M7 Admin Analytics — service layer.

Produces aggregate metrics from InMemoryDB in tests; in production the
same queries run against PostgreSQL via SQLAlchemy.

Metrics provided
----------------
- Platform overview  (totals: users, hospitals, bookings, revenue)
- Booking trends     (daily counts + revenue for the last N days)
- Top hospitals      (by booking count or revenue)
- Revenue breakdown  (by payment status)
- Review sentiment   (average rating + moderation funnel)
- Notification volume (from M6 log)
"""
from __future__ import annotations

import datetime
from collections import defaultdict
from datetime import timezone
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import (
    User, Hospital, Booking, BookingStatus,
    Payment, PaymentStatus, Review,
)


def _now() -> datetime.datetime:
    return datetime.datetime.now(timezone.utc)


# ── helpers ───────────────────────────────────────────────────────────────────

def _all_of(db: Session, model) -> list:
    """Pull every row of a model via the InMemoryDB scalars shim."""
    from sqlalchemy import select
    return db.execute(select(model)).scalars().all()


# ── metrics ───────────────────────────────────────────────────────────────────

def platform_overview(db: Session) -> dict[str, Any]:
    """Return top-level counts and revenue totals."""
    users     = _all_of(db, User)
    hospitals = _all_of(db, Hospital)
    bookings  = _all_of(db, Booking)
    payments  = _all_of(db, Payment)
    reviews   = _all_of(db, Review)

    total_revenue = sum(
        p.amount for p in payments
        if getattr(p, "status", None) in (
            PaymentStatus.SUCCESS, PaymentStatus.COMPLETED, "success", "completed"
        )
    )
    confirmed_bookings = [
        b for b in bookings
        if b.status in (BookingStatus.CONFIRMED, BookingStatus.COMPLETED, "confirmed", "completed")
    ]

    return {
        "total_users":              len(users),
        "total_hospitals":          len(hospitals),
        "total_bookings":           len(bookings),
        "confirmed_bookings":       len(confirmed_bookings),
        "total_reviews":            len(reviews),
        "total_revenue_inr":        round(total_revenue, 2),
        "avg_review_rating":        (
            round(sum(r.rating for r in reviews) / len(reviews), 2)
            if reviews else None
        ),
    }


def booking_trends(db: Session, days: int = 7) -> list[dict]:
    """Daily booking count + revenue for the last `days` days."""
    cutoff = _now() - datetime.timedelta(days=days)
    bookings = _all_of(db, Booking)
    payments = _all_of(db, Payment)

    pay_by_booking: dict = {p.booking_id: p for p in payments}

    # bucket by date
    counts: dict[str, int]   = defaultdict(int)
    revenue: dict[str, float] = defaultdict(float)

    for b in bookings:
        booked_at = getattr(b, "booked_at", None)
        if booked_at and booked_at >= cutoff:
            day = booked_at.strftime("%Y-%m-%d")
            counts[day] += 1
            p = pay_by_booking.get(b.id)
            if p and getattr(p, "status", None) in (
                PaymentStatus.SUCCESS, PaymentStatus.COMPLETED, "success", "completed"
            ):
                revenue[day] += p.amount

    # fill gaps
    result = []
    for i in range(days - 1, -1, -1):
        day = (_now() - datetime.timedelta(days=i)).strftime("%Y-%m-%d")
        result.append({
            "date":     day,
            "bookings": counts.get(day, 0),
            "revenue":  round(revenue.get(day, 0.0), 2),
        })
    return result


def top_hospitals(db: Session, limit: int = 10, by: str = "bookings") -> list[dict]:
    """Rank hospitals by booking count or revenue."""
    hospitals = _all_of(db, Hospital)
    bookings  = _all_of(db, Booking)
    payments  = _all_of(db, Payment)

    pay_by_booking = {p.booking_id: p for p in payments}

    counts: dict  = defaultdict(int)
    revenues: dict = defaultdict(float)

    for b in bookings:
        hid = str(b.hospital_id)
        counts[hid] += 1
        p = pay_by_booking.get(b.id)
        if p and getattr(p, "status", None) in (
            PaymentStatus.SUCCESS, PaymentStatus.COMPLETED, "success", "completed"
        ):
            revenues[hid] += p.amount

    hosp_map = {str(h.id): h for h in hospitals}
    rows = []
    for hid, h in hosp_map.items():
        rows.append({
            "hospital_id":   hid,
            "name":          h.name,
            "bookings":      counts.get(hid, 0),
            "revenue_inr":   round(revenues.get(hid, 0.0), 2),
        })

    key = "revenue_inr" if by == "revenue" else "bookings"
    rows.sort(key=lambda x: x[key], reverse=True)
    return rows[:limit]


def revenue_breakdown(db: Session) -> dict[str, Any]:
    """Revenue split by payment status."""
    payments = _all_of(db, Payment)

    buckets: dict[str, float] = defaultdict(float)
    for p in payments:
        status = str(getattr(p, "status", "unknown"))
        buckets[status] += p.amount

    total = sum(buckets.values())
    return {
        "total_inr":  round(total, 2),
        "breakdown":  {k: round(v, 2) for k, v in buckets.items()},
    }


def review_sentiment(db: Session) -> dict[str, Any]:
    """Average rating + moderation status funnel."""
    reviews = _all_of(db, Review)

    funnel: dict[str, int] = defaultdict(int)
    ratings = []
    for r in reviews:
        status = str(getattr(r, "moderation_status", "unknown"))
        funnel[status] += 1
        ratings.append(r.rating)

    dist: dict[int, int] = defaultdict(int)
    for rating in ratings:
        dist[rating] += 1

    return {
        "total_reviews":     len(reviews),
        "average_rating":    round(sum(ratings) / len(ratings), 2) if ratings else None,
        "rating_distribution": {str(k): dist[k] for k in range(1, 6)},
        "moderation_funnel": dict(funnel),
    }


def user_growth(db: Session, days: int = 30) -> list[dict]:
    """Daily new-user signups for the last `days` days."""
    cutoff = _now() - datetime.timedelta(days=days)
    users = _all_of(db, User)

    counts: dict[str, int] = defaultdict(int)
    for u in users:
        created = getattr(u, "created_at", None)
        if created and created >= cutoff:
            day = created.strftime("%Y-%m-%d")
            counts[day] += 1

    result = []
    for i in range(days - 1, -1, -1):
        day = (_now() - datetime.timedelta(days=i)).strftime("%Y-%m-%d")
        result.append({"date": day, "new_users": counts.get(day, 0)})
    return result

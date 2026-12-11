"""Seed demo data.  Usage (from backend/):  python -m scripts.seed [--reset]

Class times are relative to the day you run it, so the classes are always upcoming.
"""
import argparse
import sys
from datetime import datetime, time, timedelta

from sqlalchemy import func, select, text

from app.core.database import SessionLocal
from app.core.timezone import IST, now_ist
from app.models import FitnessClass, Member

MEMBERS = [
    ("Aarav Sharma", "aarav@example.com"),
    ("Diya Patel", "diya@example.com"),
    ("Kabir Singh", "kabir@example.com"),
    ("Meera Iyer", "meera@example.com"),
]


def build_classes(now: datetime) -> list[FitnessClass]:
    def on(days: int, hour: int, minute: int = 0) -> datetime:
        return datetime.combine(now.date() + timedelta(days=days), time(hour, minute), tzinfo=IST)

    rows = [
        # Starts in under two hours: use it to see the late-cancellation rule.
        ("Express HIIT", "A short interval session starting soon.", now + timedelta(minutes=90), 2),
        ("Morning Yoga", "Slow-flow yoga for mobility and breathing.", on(1, 7), 10),
        ("Spin", "High-cadence indoor cycling. Only two bikes.", on(1, 18, 30), 2),
        ("HIIT", "Full-body intervals with minimal equipment.", on(2, 8), 8),
        ("Power Yoga", "A stronger, faster-paced yoga practice.", on(3, 19), 12),
    ]
    return [FitnessClass(name=n, description=d, starts_at=s, capacity=c) for n, d, s, c in rows]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="delete all data first")
    args = parser.parse_args()

    with SessionLocal.begin() as db:
        if args.reset:
            db.execute(text("TRUNCATE bookings, classes, members RESTART IDENTITY CASCADE"))
        elif db.scalar(select(func.count()).select_from(Member)):
            sys.exit("Database already has data. Run with --reset to replace it.")
        db.add_all(Member(name=n, email=e) for n, e in MEMBERS)
        db.add_all(build_classes(now_ist()))
    print(f"Seeded {len(MEMBERS)} members and 5 upcoming classes.")


if __name__ == "__main__":
    main()

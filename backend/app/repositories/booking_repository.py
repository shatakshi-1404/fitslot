"""All SQL lives here. Functions never commit: the service owns the transaction."""
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Row, func, select
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, FitnessClass, Member

ACTIVE = Booking.status != BookingStatus.CANCELLED


def get_member(db: Session, member_id: int) -> Member | None:
    return db.get(Member, member_id)


def list_members(db: Session) -> Sequence[Member]:
    return db.scalars(select(Member).order_by(Member.id)).all()


def lock_class(db: Session, class_id: int) -> FitnessClass | None:
    """SELECT ... FOR UPDATE: serialises every booking change for this one class."""
    return db.scalar(select(FitnessClass).where(FitnessClass.id == class_id).with_for_update())


def get_active_booking(db: Session, class_id: int, member_id: int) -> Booking | None:
    return db.scalar(select(Booking).where(Booking.class_id == class_id, Booking.member_id == member_id, ACTIVE))


def count_booked(db: Session, class_id: int) -> int:
    return db.scalar(
        select(func.count()).where(Booking.class_id == class_id, Booking.status == BookingStatus.BOOKED)
    )


def first_waitlisted(db: Session, class_id: int) -> Booking | None:
    return db.scalar(
        select(Booking)
        .where(Booking.class_id == class_id, Booking.status == BookingStatus.WAITLISTED)
        .order_by(Booking.id)
        .limit(1)
    )


def waitlist_position(db: Session, booking: Booking) -> int:
    """1-based position, derived at read time so it can never go stale."""
    return db.scalar(
        select(func.count()).where(
            Booking.class_id == booking.class_id,
            Booking.status == BookingStatus.WAITLISTED,
            Booking.id <= booking.id,
        )
    )


def list_upcoming_with_stats(db: Session, member_id: int, now: datetime) -> Sequence[Row]:
    """One statement, so counts, status and position all come from the same snapshot."""
    ranked = (
        select(
            Booking.class_id,
            Booking.member_id,
            Booking.status,
            func.row_number()
            .over(partition_by=(Booking.class_id, Booking.status), order_by=Booking.id)
            .label("position"),
        )
        .join(FitnessClass, FitnessClass.id == Booking.class_id)
        .where(ACTIVE, FitnessClass.starts_at > now)
        .subquery()
    )
    mine = ranked.c.member_id == member_id
    stats = (
        select(
            ranked.c.class_id,
            func.count().filter(ranked.c.status == BookingStatus.BOOKED).label("booked_count"),
            func.count().filter(ranked.c.status == BookingStatus.WAITLISTED).label("waitlist_count"),
            func.max(ranked.c.status).filter(mine).label("my_status"),
            func.max(ranked.c.position)
            .filter(mine, ranked.c.status == BookingStatus.WAITLISTED)
            .label("my_position"),
        )
        .group_by(ranked.c.class_id)
        .subquery()
    )
    return db.execute(
        select(
            FitnessClass,
            func.coalesce(stats.c.booked_count, 0).label("booked_count"),
            func.coalesce(stats.c.waitlist_count, 0).label("waitlist_count"),
            stats.c.my_status,
            stats.c.my_position,
        )
        .outerjoin(stats, stats.c.class_id == FitnessClass.id)
        .where(FitnessClass.starts_at > now)
        .order_by(FitnessClass.starts_at, FitnessClass.id)
    ).all()

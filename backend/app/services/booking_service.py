from datetime import datetime

from sqlalchemy.orm import Session

from app.core.errors import AlreadyBooked, AlreadyWaitlisted
from app.core.timezone import to_ist
from app.models import Booking, BookingStatus
from app.repositories import booking_repository as repo
from app.schemas.booking import BookingOut
from app.schemas.fitness_class import ClassOut
from app.services.common import lock_open_class, require_member


def list_classes(db: Session, member_id: int, now: datetime) -> list[ClassOut]:
    with db.begin():
        require_member(db, member_id)
        return [
            ClassOut(
                id=c.id,
                name=c.name,
                description=c.description,
                start_time=to_ist(c.starts_at),
                capacity=c.capacity,
                booked_count=booked,
                available_spots=max(c.capacity - booked, 0),
                waitlist_count=waiting,
                my_status=my_status or "NOT_BOOKED",
                waitlist_position=position,
            )
            for c, booked, waiting, my_status, position in repo.list_upcoming_with_stats(db, member_id, now)
        ]


def book_class(db: Session, class_id: int, member_id: int, now: datetime) -> BookingOut:
    with db.begin():  # commits on success, rolls back on any exception
        require_member(db, member_id)
        fitness_class = lock_open_class(db, class_id, now)

        # Everything below runs while we hold the class lock.
        existing = repo.get_active_booking(db, class_id, member_id)
        if existing:
            raise AlreadyBooked() if existing.status == BookingStatus.BOOKED else AlreadyWaitlisted()

        has_spot = repo.count_booked(db, class_id) < fitness_class.capacity
        booking = Booking(
            class_id=class_id,
            member_id=member_id,
            status=BookingStatus.BOOKED if has_spot else BookingStatus.WAITLISTED,
        )
        db.add(booking)
        db.flush()  # assigns booking.id, which fixes the queue order

        if has_spot:
            return BookingOut(message="Successfully booked class", status="BOOKED", class_id=class_id)
        return BookingOut(
            message="Added to waitlist",
            status="WAITLISTED",
            class_id=class_id,
            position=repo.waitlist_position(db, booking),
        )

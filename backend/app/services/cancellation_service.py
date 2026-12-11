from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.errors import BookingNotFound
from app.models import BookingStatus, FitnessClass
from app.repositories import booking_repository as repo
from app.schemas.booking import CancelOut
from app.services.common import lock_open_class, require_member

PROMOTION_CUTOFF = timedelta(hours=2)


def qualifies_for_promotion(starts_at: datetime, now: datetime) -> bool:
    """True when cancelling at `now` is at least two hours before the start (inclusive)."""
    return starts_at - now >= PROMOTION_CUTOFF


def _promote_next(db: Session, fitness_class: FitnessClass) -> int | None:
    if repo.count_booked(db, fitness_class.id) >= fitness_class.capacity:
        return None
    next_in_line = repo.first_waitlisted(db, fitness_class.id)
    if next_in_line is None:
        return None
    next_in_line.status = BookingStatus.BOOKED
    return next_in_line.member_id


def cancel_booking(db: Session, class_id: int, member_id: int, now: datetime) -> CancelOut:
    """Cancel and (maybe) promote in ONE transaction, under the class lock."""
    with db.begin():
        require_member(db, member_id)
        fitness_class = lock_open_class(db, class_id, now)

        booking = repo.get_active_booking(db, class_id, member_id)
        if booking is None:
            raise BookingNotFound()

        previous = BookingStatus(booking.status)
        booking.status = BookingStatus.CANCELLED
        db.flush()

        promoted = None
        if previous == BookingStatus.BOOKED and qualifies_for_promotion(fitness_class.starts_at, now):
            promoted = _promote_next(db, fitness_class)

        return CancelOut(
            message="Booking cancelled" if previous == BookingStatus.BOOKED else "Removed from waitlist",
            class_id=class_id,
            previous_status=previous.value,
            promoted_member_id=promoted,
        )

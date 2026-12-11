from fastapi import APIRouter

from app.api.deps import ClassId, DbSession, MemberId, Now
from app.schemas.booking import BookingOut, CancelOut
from app.services import booking_service, cancellation_service

router = APIRouter(prefix="/classes", tags=["bookings"])


# Plain `def` on purpose: the DB driver is synchronous, so FastAPI runs these in a threadpool.
@router.post("/{class_id}/book", response_model=BookingOut, status_code=201)
def book(class_id: ClassId, db: DbSession, member_id: MemberId, now: Now):
    return booking_service.book_class(db, class_id, member_id, now)


@router.post("/{class_id}/cancel", response_model=CancelOut)
def cancel(class_id: ClassId, db: DbSession, member_id: MemberId, now: Now):
    return cancellation_service.cancel_booking(db, class_id, member_id, now)

from fastapi import APIRouter

from app.api.deps import DbSession, MemberId, Now
from app.schemas.fitness_class import ClassOut
from app.services import booking_service

router = APIRouter(prefix="/classes", tags=["classes"])


@router.get("", response_model=list[ClassOut])
def get_classes(db: DbSession, member_id: MemberId, now: Now):
    return booking_service.list_classes(db, member_id, now)

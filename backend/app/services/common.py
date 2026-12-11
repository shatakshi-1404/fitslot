from sqlalchemy.orm import Session

from app.core.errors import ClassAlreadyStarted, ClassNotFound, MemberNotFound
from app.models import FitnessClass, Member
from app.repositories import booking_repository as repo


def require_member(db: Session, member_id: int) -> Member:
    member = repo.get_member(db, member_id)
    if member is None:
        raise MemberNotFound()
    return member


def lock_open_class(db: Session, class_id: int, now) -> FitnessClass:
    """Lock the class row (held until commit/rollback) and check it can still change."""
    fitness_class = repo.lock_class(db, class_id)
    if fitness_class is None:
        raise ClassNotFound()
    if fitness_class.starts_at <= now:
        raise ClassAlreadyStarted()
    return fitness_class

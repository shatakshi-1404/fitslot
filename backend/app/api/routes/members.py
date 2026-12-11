from fastapi import APIRouter

from app.api.deps import DbSession
from app.repositories import booking_repository as repo
from app.schemas.member import MemberOut

router = APIRouter(tags=["members"])


@router.get("/members", response_model=list[MemberOut])
def get_members(db: DbSession):
    return repo.list_members(db)

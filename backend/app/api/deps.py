from datetime import datetime
from typing import Annotated

from fastapi import Depends, Header, Path
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import InvalidMemberHeader
from app.core.timezone import now_ist

MAX_ID = 2_147_483_647  # PostgreSQL INTEGER


def current_member_id(x_member_id: Annotated[str | None, Header()] = None) -> int:
    """Identity comes from the header only. Existence is checked inside the service transaction."""
    if x_member_id and x_member_id.isascii() and x_member_id.isdigit() and 0 < int(x_member_id) <= MAX_ID:
        return int(x_member_id)
    raise InvalidMemberHeader()


# `now` is taken when the request arrives, so waiting for a lock never costs a member the cutoff.
DbSession = Annotated[Session, Depends(get_db)]
MemberId = Annotated[int, Depends(current_member_id)]
Now = Annotated[datetime, Depends(now_ist)]
ClassId = Annotated[int, Path(ge=1, le=MAX_ID)]

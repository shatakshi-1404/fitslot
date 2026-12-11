from datetime import datetime
from typing import Literal

from pydantic import BaseModel

MemberStatus = Literal["NOT_BOOKED", "BOOKED", "WAITLISTED"]


class ClassOut(BaseModel):
    id: int
    name: str
    description: str
    start_time: datetime  # always serialised with the +05:30 offset
    capacity: int
    booked_count: int
    available_spots: int
    waitlist_count: int
    my_status: MemberStatus
    waitlist_position: int | None

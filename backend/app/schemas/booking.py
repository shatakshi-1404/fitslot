from typing import Literal

from pydantic import BaseModel


class BookingOut(BaseModel):
    message: str
    status: Literal["BOOKED", "WAITLISTED"]
    class_id: int
    position: int | None = None


class CancelOut(BaseModel):
    message: str
    status: Literal["CANCELLED"] = "CANCELLED"
    class_id: int
    previous_status: Literal["BOOKED", "WAITLISTED"]
    promoted_member_id: int | None = None

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class BookingStatus(StrEnum):
    BOOKED = "BOOKED"
    WAITLISTED = "WAITLISTED"
    CANCELLED = "CANCELLED"


class Booking(Base):
    """One row per booking attempt. `id` order is the waitlist (FIFO) order."""

    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("status IN ('BOOKED', 'WAITLISTED', 'CANCELLED')", name="ck_bookings_status"),
        # At most one ACTIVE row per member per class; cancelled rows are history.
        Index(
            "uq_bookings_active_member_class",
            "class_id",
            "member_id",
            unique=True,
            postgresql_where=text("status <> 'CANCELLED'"),
        ),
        Index("ix_bookings_class_status_id", "class_id", "status", "id"),
        Index("ix_bookings_member_id", "member_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"))
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

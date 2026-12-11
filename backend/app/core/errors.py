"""Domain errors and their HTTP mapping. Services raise these; they know nothing about FastAPI."""


class AppError(Exception):
    status_code = 400
    code = "BAD_REQUEST"
    message = "Bad request"

    def __init__(self, message: str | None = None):
        self.message = message or self.message
        super().__init__(self.message)


class InvalidMemberHeader(AppError):
    code = "INVALID_MEMBER_HEADER"
    message = "X-Member-Id header is required and must be a positive integer"


class MemberNotFound(AppError):
    status_code = 404
    code = "MEMBER_NOT_FOUND"
    message = "Member not found"


class ClassNotFound(AppError):
    status_code = 404
    code = "CLASS_NOT_FOUND"
    message = "Class not found"


class BookingNotFound(AppError):
    status_code = 404
    code = "BOOKING_NOT_FOUND"
    message = "You have no booking or waitlist entry for this class"


class AlreadyBooked(AppError):
    status_code = 409
    code = "ALREADY_BOOKED"
    message = "You have already booked this class"


class AlreadyWaitlisted(AppError):
    status_code = 409
    code = "ALREADY_WAITLISTED"
    message = "You are already on the waitlist for this class"


class ClassAlreadyStarted(AppError):
    status_code = 409
    code = "CLASS_ALREADY_STARTED"
    message = "This class has already started"

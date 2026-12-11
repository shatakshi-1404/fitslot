from datetime import timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Booking
from tests.conftest import headers


def book(client, class_id, member_id):
    return client.post(f"/classes/{class_id}/book", headers=headers(member_id))


def test_books_then_waitlists_when_full(client, make_members, make_class):
    a, b, c, d = make_members(4)
    class_id = make_class(capacity=2)

    first = book(client, class_id, a)
    assert first.status_code == 201
    assert first.json()["status"] == "BOOKED"
    book(client, class_id, b)

    assert book(client, class_id, c).json() == {
        "message": "Added to waitlist",
        "status": "WAITLISTED",
        "class_id": class_id,
        "position": 1,
    }
    assert book(client, class_id, d).json()["position"] == 2


def test_duplicate_booking_and_waitlist_rejected(client, make_members, make_class, statuses):
    a, b = make_members(2)
    class_id = make_class(capacity=1)
    book(client, class_id, a)
    book(client, class_id, b)

    booked_again = book(client, class_id, a)
    waitlisted_again = book(client, class_id, b)

    assert (booked_again.status_code, booked_again.json()["error"]["code"]) == (409, "ALREADY_BOOKED")
    assert (waitlisted_again.status_code, waitlisted_again.json()["error"]["code"]) == (409, "ALREADY_WAITLISTED")
    assert statuses(class_id) == {a: "BOOKED", b: "WAITLISTED"}


def test_database_itself_rejects_a_second_active_row(session_factory, make_members, make_class):
    (a,) = make_members(1)
    class_id = make_class()
    with pytest.raises(IntegrityError):
        with session_factory.begin() as db:
            db.add_all([Booking(class_id=class_id, member_id=a, status=s) for s in ("BOOKED", "WAITLISTED")])


def test_invalid_member_and_class(client, make_members, make_class):
    (a,) = make_members(1)
    class_id = make_class()

    assert book(client, class_id, 999).json()["error"]["code"] == "MEMBER_NOT_FOUND"
    assert book(client, 999, a).json()["error"]["code"] == "CLASS_NOT_FOUND"
    assert book(client, 0, a).status_code == 422


def test_started_class_cannot_be_booked(client, make_members, make_class):
    (a,) = make_members(1)
    class_id = make_class(starts_in=timedelta(minutes=-1))
    response = book(client, class_id, a)
    assert (response.status_code, response.json()["error"]["code"]) == (409, "CLASS_ALREADY_STARTED")

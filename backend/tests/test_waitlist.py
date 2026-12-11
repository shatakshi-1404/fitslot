"""The two-hour rule, against real PostgreSQL, on both sides of the cutoff.

Exact boundaries call the service with an explicit `now` (no clock mocking needed).
HTTP tests use the real clock with a one-minute margin.
"""
from datetime import datetime, timedelta

import pytest

from app.core.timezone import IST
from app.services import booking_service, cancellation_service
from app.services.cancellation_service import qualifies_for_promotion
from tests.conftest import headers

START = datetime(2030, 1, 15, 18, 0, tzinfo=IST)


@pytest.mark.parametrize(
    ("notice", "expected"),
    [
        (timedelta(hours=2, minutes=1), True),
        (timedelta(hours=2), True),
        (timedelta(hours=2, microseconds=-1), False),
        (timedelta(hours=1, minutes=59), False),
    ],
)
def test_cutoff_function(notice, expected):
    assert qualifies_for_promotion(START, START - notice) is expected


def _full_class_with_two_waiting(session_factory, make_members, make_class):
    a, b, c = make_members(3)
    class_id = make_class(capacity=1, starts_at=START)
    for member in (a, b, c):
        with session_factory() as db:
            booking_service.book_class(db, class_id, member, START - timedelta(days=1))
    return class_id, a, b, c


@pytest.mark.parametrize("notice", [timedelta(hours=2), timedelta(hours=2, minutes=1)])
def test_early_cancel_promotes_only_the_earliest(session_factory, make_members, make_class, statuses, notice):
    class_id, a, b, c = _full_class_with_two_waiting(session_factory, make_members, make_class)

    with session_factory() as db:
        result = cancellation_service.cancel_booking(db, class_id, a, START - notice)

    assert result.promoted_member_id == b
    assert statuses(class_id) == {b: "BOOKED", c: "WAITLISTED"}


def test_late_cancel_leaves_spot_empty_and_keeps_waitlist(session_factory, make_members, make_class, statuses):
    class_id, a, b, c = _full_class_with_two_waiting(session_factory, make_members, make_class)

    with session_factory() as db:
        result = cancellation_service.cancel_booking(db, class_id, a, START - timedelta(hours=1, minutes=59))

    assert result.promoted_member_id is None
    assert statuses(class_id) == {b: "WAITLISTED", c: "WAITLISTED"}


@pytest.mark.parametrize(
    ("starts_in", "promoted"),
    [(timedelta(hours=2, minutes=1), True), (timedelta(hours=1, minutes=59), False)],
)
def test_cutoff_over_http(client, make_members, make_class, statuses, starts_in, promoted):
    a, b, c = make_members(3)
    class_id = make_class(capacity=1, starts_in=starts_in)
    for member in (a, b, c):
        client.post(f"/classes/{class_id}/book", headers=headers(member))

    response = client.post(f"/classes/{class_id}/cancel", headers=headers(a)).json()

    assert response["promoted_member_id"] == (b if promoted else None)
    expected = {b: "BOOKED", c: "WAITLISTED"} if promoted else {b: "WAITLISTED", c: "WAITLISTED"}
    assert statuses(class_id) == expected


def test_new_member_can_take_a_spot_left_empty_by_a_late_cancel(client, make_members, make_class, statuses):
    """Documented decision (DECISIONS.md): a free spot is bookable, even with a waitlist."""
    a, b, c = make_members(3)
    class_id = make_class(capacity=1, starts_in=timedelta(hours=1))
    for member in (a, b):
        client.post(f"/classes/{class_id}/book", headers=headers(member))
    client.post(f"/classes/{class_id}/cancel", headers=headers(a))

    response = client.post(f"/classes/{class_id}/book", headers=headers(c))

    assert response.json()["status"] == "BOOKED"
    assert statuses(class_id) == {b: "WAITLISTED", c: "BOOKED"}

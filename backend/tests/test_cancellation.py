from datetime import timedelta

from tests.conftest import headers


def book(client, class_id, member_id):
    return client.post(f"/classes/{class_id}/book", headers=headers(member_id))


def cancel(client, class_id, member_id):
    return client.post(f"/classes/{class_id}/cancel", headers=headers(member_id))


def test_cancel_own_booking_and_rebook(client, make_members, make_class, statuses):
    (a,) = make_members(1)
    class_id = make_class()
    book(client, class_id, a)

    response = cancel(client, class_id, a)

    assert response.status_code == 200
    assert response.json() == {
        "message": "Booking cancelled",
        "status": "CANCELLED",
        "class_id": class_id,
        "previous_status": "BOOKED",
        "promoted_member_id": None,
    }
    assert statuses(class_id) == {}
    assert book(client, class_id, a).status_code == 201


def test_cannot_cancel_someone_elses_booking(client, make_members, make_class, statuses):
    a, b = make_members(2)
    class_id = make_class()
    book(client, class_id, a)

    response = cancel(client, class_id, b)

    assert (response.status_code, response.json()["error"]["code"]) == (404, "BOOKING_NOT_FOUND")
    assert statuses(class_id) == {a: "BOOKED"}


def test_leaving_the_waitlist_moves_others_up(client, make_members, make_class, statuses):
    a, b, c = make_members(3)
    class_id = make_class(capacity=1)
    for member in (a, b, c):
        book(client, class_id, member)

    response = cancel(client, class_id, b).json()

    assert (response["previous_status"], response["promoted_member_id"]) == ("WAITLISTED", None)
    assert statuses(class_id) == {a: "BOOKED", c: "WAITLISTED"}
    assert client.get("/classes", headers=headers(c)).json()[0]["waitlist_position"] == 1


def test_cancel_without_entry_missing_class_and_started_class(client, make_members, make_class):
    (a,) = make_members(1)
    assert cancel(client, make_class(), a).json()["error"]["code"] == "BOOKING_NOT_FOUND"
    assert cancel(client, 999, a).json()["error"]["code"] == "CLASS_NOT_FOUND"
    started = make_class(starts_in=timedelta(minutes=-1))
    assert cancel(client, started, a).json()["error"]["code"] == "CLASS_ALREADY_STARTED"

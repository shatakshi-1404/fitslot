from datetime import datetime, timedelta

from tests.conftest import headers


def test_lists_only_upcoming_classes_in_start_order(client, make_members, make_class):
    (me,) = make_members(1)
    make_class(starts_in=timedelta(hours=-1), name="Past")
    make_class(starts_in=timedelta(days=2), name="Later")
    make_class(starts_in=timedelta(days=1), name="Sooner")

    body = client.get("/classes", headers=headers(me)).json()

    assert [c["name"] for c in body] == ["Sooner", "Later"]
    assert datetime.fromisoformat(body[0]["start_time"]).utcoffset() == timedelta(hours=5, minutes=30)


def test_counts_status_and_waitlist_position(client, make_members, make_class):
    a, b, c, d, e = make_members(5)
    class_id = make_class(capacity=2)
    for member in (a, b, c, d):
        client.post(f"/classes/{class_id}/book", headers=headers(member))

    def view(member):
        return client.get("/classes", headers=headers(member)).json()[0]

    assert (view(a)["capacity"], view(a)["booked_count"], view(a)["available_spots"]) == (2, 2, 0)
    assert view(a)["waitlist_count"] == 2
    assert (view(a)["my_status"], view(a)["waitlist_position"]) == ("BOOKED", None)
    assert (view(c)["my_status"], view(c)["waitlist_position"]) == ("WAITLISTED", 1)
    assert (view(d)["my_status"], view(d)["waitlist_position"]) == ("WAITLISTED", 2)
    assert (view(e)["my_status"], view(e)["waitlist_position"]) == ("NOT_BOOKED", None)


def test_empty_list(client, make_members):
    (me,) = make_members(1)
    assert client.get("/classes", headers=headers(me)).json() == []


def test_members_endpoint(client, make_members):
    ids = make_members(3)
    assert [m["id"] for m in client.get("/members").json()] == ids


def test_member_header_is_validated(client):
    for bad in ({}, {"X-Member-Id": "abc"}, {"X-Member-Id": "-1"}, {"X-Member-Id": "99999999999"}):
        response = client.get("/classes", headers=bad)
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "INVALID_MEMBER_HEADER"
    assert client.get("/classes", headers=headers(999)).json()["error"]["code"] == "MEMBER_NOT_FOUND"

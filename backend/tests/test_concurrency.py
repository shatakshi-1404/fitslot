"""Real threads, real sessions, real PostgreSQL row locks."""
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from sqlalchemy import select, text

from app.core.errors import AppError
from app.core.timezone import now_ist
from app.models import FitnessClass
from app.services import booking_service, cancellation_service


def run_together(session_factory, calls):
    """Release all calls at the same moment, each in its own session."""
    barrier = Barrier(len(calls))

    def run(call):
        with session_factory() as db:
            barrier.wait(timeout=10)
            try:
                return call(db)
            except AppError as error:
                return error.code

    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        return list(pool.map(run, calls))


def booker(class_id, member):
    return lambda db: booking_service.book_class(db, class_id, member, now_ist())


def canceller(class_id, member):
    return lambda db: cancellation_service.cancel_booking(db, class_id, member, now_ist())


def test_many_simultaneous_bookings_never_overbook(session_factory, make_members, make_class):
    members = make_members(12)
    class_id = make_class(capacity=3)

    results = run_together(session_factory, [booker(class_id, m) for m in members])

    assert sum(r.status == "BOOKED" for r in results) == 3
    assert sorted(r.position for r in results if r.status == "WAITLISTED") == list(range(1, 10))


def test_same_member_double_click_creates_one_row(session_factory, make_members, make_class, statuses):
    (a,) = make_members(1)
    class_id = make_class(capacity=2)

    results = run_together(session_factory, [booker(class_id, a), booker(class_id, a)])

    assert sum(r == "ALREADY_BOOKED" for r in results) == 1
    assert statuses(class_id) == {a: "BOOKED"}


def test_two_cancellations_promote_two_different_members(session_factory, make_members, make_class, statuses):
    a, b, c, d = make_members(4)
    class_id = make_class(capacity=2)
    for member in (a, b, c, d):
        run_together(session_factory, [booker(class_id, member)])

    results = run_together(session_factory, [canceller(class_id, a), canceller(class_id, b)])

    assert sorted(r.promoted_member_id for r in results) == [c, d]
    assert statuses(class_id) == {c: "BOOKED", d: "BOOKED"}


def test_last_spot_goes_to_exactly_one(engine, session_factory, make_members, make_class, statuses):
    """Deterministic: both requests are forced to queue on the class lock before either may proceed.

    The holder takes FOR NO KEY UPDATE on purpose. A booking INSERT's foreign-key check
    (FOR KEY SHARE) does not conflict with it, so only the app's own FOR UPDATE can block.
    With FOR UPDATE here the test would pass even if the app took no lock at all.
    """
    a, b, c = make_members(3)
    class_id = make_class(capacity=2)
    run_together(session_factory, [booker(class_id, a)])
    waiting = text(
        "SELECT count(*) FROM pg_stat_activity "
        "WHERE datname = current_database() AND wait_event_type = 'Lock'"
    )

    with ThreadPoolExecutor(max_workers=1) as pool, session_factory() as holder:
        holder.execute(
            select(FitnessClass).where(FitnessClass.id == class_id).with_for_update(key_share=True)
        )
        future = pool.submit(run_together, session_factory, [booker(class_id, b), booker(class_id, c)])

        blocked, deadline = 0, time.monotonic() + 5
        while blocked < 2 and time.monotonic() < deadline:
            with engine.connect() as observer:
                blocked = observer.scalar(waiting)
            time.sleep(0.05)
        finished_early = future.done()
        holder.commit()  # releases the lock
        results = future.result(timeout=10)

    assert (blocked, finished_early) == (2, False)
    assert sorted(r.status for r in results) == ["BOOKED", "WAITLISTED"]
    assert sorted(statuses(class_id).values()) == ["BOOKED", "BOOKED", "WAITLISTED"]

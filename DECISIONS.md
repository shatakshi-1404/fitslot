# Decisions where the assignment was silent

## 1. Booking and waitlist representation
- **Problem:** two tables, or one?
- **Options:** (a) separate `bookings` and `waitlist` tables; (b) one table with a `status`.
- **Chosen:** (b): `BOOKED`, `WAITLISTED`, `CANCELLED`.
- **Why / trade-off:** promotion is a single status update and one index covers duplicates across
  both states. Queries must remember to filter by status.

## 2. Waitlist ordering
- **Problem:** what defines "earliest"?
- **Options:** stored `position` column; `created_at`; the serial primary key.
- **Chosen:** primary key order; position is computed when read.
- **Why / trade-off:** all inserts for a class happen under its row lock, so ids within a class
  follow queue order and cannot tie. Nothing needs renumbering when someone leaves. Ids have gaps,
  and a manual re-ordering feature would need a new column.

## 3. Two-hour cutoff
- **Problem:** is exactly two hours in or out, and which instant counts?
- **Chosen:** `starts_at - now >= 2h` promotes. `now` is the server time at which the request
  arrived, not when it obtained the lock.
- **Why / trade-off:** the assignment says "at least". A member is not penalised for lock queueing.
  The client clock is never trusted. In production, clock accuracy of the app server matters.

## 4. A free spot left by a late cancellation
- **Problem:** after a late cancel the spot is empty and people are still waiting. Who may take it?
- **Options:** (a) anyone not already on the list can book it; (b) new people join the queue and the
  spot stays unused; (c) let waitlisted members claim it.
- **Chosen:** (a).
- **Why / trade-off:** "If a spot is available, book the member" is an explicit rule, and the class
  is not full. The cost is that a newcomer can get ahead of waitlisted members, who would have to
  leave the list and book. (b) is a one-line change if the gym prefers fairness over filling spots.

## 5. Timezone strategy
- **Chosen:** `TIMESTAMPTZ` columns, aware datetimes only, API output in `+05:30`, UI formatted with
  `timeZone: "Asia/Kolkata"`. `tzdata` is a dependency because Windows has no system tz database.
- **Why:** PostgreSQL stores an instant, so comparisons are correct wherever the server runs.

## 6. Concurrency
- **Options:** application lock; `SERIALIZABLE` with retries; optimistic version column; atomic
  counter on the class; `SELECT ... FOR UPDATE`.
- **Chosen:** lock the class row with `FOR UPDATE` at `READ COMMITTED`, for both book and cancel.
- **Why / trade-off:** capacity is a property of many rows, so we lock their common parent. It works
  across several app processes and needs no retry loop. Each transaction takes one explicit lock, so
  there is no lock-order deadlock. Writes to one class are serialised; different classes do not block
  each other.

## 7. Duplicate prevention
- **Chosen:** a service check (clear error) plus a partial unique index on `(class_id, member_id)`
  where `status <> 'CANCELLED'` (guarantee).

## 8. Cancellation behaviour
- **Chosen:** soft cancel. Rows are marked `CANCELLED`, so history survives and rebooking creates a
  new row at the back of the queue. Leaving a waitlist never promotes anyone.

## 9. Classes that have started
- **Chosen:** hidden from `GET /classes` (`starts_at > now`); book and cancel return 409. Starting
  exactly now counts as started.

## 10. API errors
- **Chosen:** one envelope with a stable `code`. 400 bad header, 404 unknown member/class/booking,
  409 state conflict. A missing header is 400 and not 401, because there is no authentication.

## 11. Migrations
- **Chosen:** hand-written Alembic revision; the app never calls `create_all`. Tests run the same
  migration. `alembic check` reports no difference from the models.

## 12. Synchronous database access
- **Options:** async SQLAlchemy; sync with FastAPI's threadpool.
- **Chosen:** sync. Transactions and locks are easier to read and test, and the load is small.
  Throughput is bounded by the threadpool and connection pool.

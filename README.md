# FitSlot – Class Booking & Waitlist Management

Booking app for a neighbourhood gym. Members book classes, join a FIFO waitlist when a class is
full, and cancel. A cancelled spot goes to the first person waiting **only if the cancellation is
made at least two hours before the class starts**.

## Features
- Upcoming classes with capacity, booked, available and waiting counts, and your own status
- Booking with automatic waitlisting; cancel a booking or leave a waitlist
- Automatic promotion with an inclusive two-hour cutoff, in the same transaction as the cancel
- No overbooking under concurrent requests (PostgreSQL row locks)
- Responsive single page with loading, empty, error and success states; all times in IST

## Architecture
```
React (Vite) ── HTTP + X-Member-Id ──> FastAPI routes ─> services ─> repository ─> PostgreSQL
```
- `backend/app/api` HTTP only: header parsing, status codes
- `backend/app/services` business rules and transaction boundaries
- `backend/app/repositories` all queries and the row lock
- `backend/app/models`, `schemas` SQLAlchemy tables and Pydantic contracts
- `frontend/src` API client, one data hook, two components

## Stack
Python 3.11+, FastAPI, SQLAlchemy 2.0, psycopg 3, Alembic, Pydantic v2, pytest, HTTPX, PostgreSQL,
React 19, TypeScript, Vite 8, Tailwind CSS 4, Lucide icons.

## Prerequisites
- Python 3.11 or newer, Node.js 20.19+ or 22.12+, PostgreSQL 14+ running locally, Git

## Setup on Windows 11 (PowerShell)

### 1. Create the databases
Adjust `16` to your PostgreSQL version. You will be asked for the `postgres` password.
```powershell
$psql = "C:\Program Files\PostgreSQL\16\bin\psql.exe"
& $psql -U postgres -h localhost -c "CREATE DATABASE fitslot;"
& $psql -U postgres -h localhost -c "CREATE DATABASE fitslot_test;"
```

### 2. Configure and install the backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```
Set your password in both URLs. URL-encode special characters (`@` becomes `%40`, `#` becomes `%23`).

| Variable | Meaning |
|---|---|
| `DATABASE_URL` | App database |
| `TEST_DATABASE_URL` | Separate database; its name must contain `test`. **Tests wipe it.** |
| `CORS_ORIGINS` | Comma-separated frontend origins |

### 3. Migrate, seed, run
```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
Seeding creates 4 members and 5 classes dated relative to today, including **Spin** (capacity 2) and
**Express HIIT** (starts 90 minutes after seeding, to demonstrate the late-cancel rule).
`python -m scripts.seed --reset` deletes all data and seeds again.
API docs: http://localhost:8000/docs

### 4. Run the frontend (second terminal)
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. To use another API address, copy `.env.example` to `.env` and set
`VITE_API_URL`. If PowerShell blocks `npm`, use `npm.cmd`.

## Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
Every database test runs against real PostgreSQL; nothing is mocked. The test run applies the
Alembic migration itself and truncates the tables between tests. The only FastAPI dependency
override points `get_db` at the test database. `tests/test_waitlist.py` covers both sides of the
cutoff; `tests/test_concurrency.py` covers races.

Frontend type-check and production build: `npm run build`.

## API
Errors always look like `{"error": {"code": "...", "message": "..."}}`.

| Method | Path | Header | Success |
|---|---|---|---|
| GET | `/members` | – | 200 list of `{id, name}` |
| GET | `/classes` | `X-Member-Id` | 200 list of upcoming classes |
| POST | `/classes/{id}/book` | `X-Member-Id` | 201 booked or waitlisted |
| POST | `/classes/{id}/cancel` | `X-Member-Id` | 200 cancelled |
| GET | `/health` | – | 200 |

| Status | Codes |
|---|---|
| 400 | `INVALID_MEMBER_HEADER` |
| 404 | `MEMBER_NOT_FOUND`, `CLASS_NOT_FOUND`, `BOOKING_NOT_FOUND` |
| 409 | `ALREADY_BOOKED`, `ALREADY_WAITLISTED`, `CLASS_ALREADY_STARTED` |
| 422 | `VALIDATION_ERROR` |

### Examples (PowerShell)
```powershell
curl.exe http://localhost:8000/classes -H "X-Member-Id: 1"
curl.exe -X POST http://localhost:8000/classes/3/book -H "X-Member-Id: 1"
curl.exe -X POST http://localhost:8000/classes/3/cancel -H "X-Member-Id: 1"
```
```json
{"message": "Added to waitlist", "status": "WAITLISTED", "class_id": 3, "position": 2}
{"message": "Booking cancelled", "status": "CANCELLED", "class_id": 3,
 "previous_status": "BOOKED", "promoted_member_id": 3}
```
A `GET /classes` item:
```json
{"id": 3, "name": "Spin", "description": "High-cadence indoor cycling. Only two bikes.",
 "start_time": "2026-12-12T18:30:00+05:30", "capacity": 2, "booked_count": 2,
 "available_spots": 0, "waitlist_count": 1, "my_status": "WAITLISTED", "waitlist_position": 1}
```

## Docker Compose (optional)
```powershell
docker compose up --build
```
Frontend on http://localhost:5173, API on http://localhost:8000.

## Deployment (optional)
1. **Database (Neon or any PostgreSQL):** copy the connection string. `postgresql://` is accepted.
2. **Backend (Render web service):** root directory `backend`; build `pip install -r requirements.txt`;
   start `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`; set
   `DATABASE_URL`, `CORS_ORIGINS` (your Vercel URL) and `PYTHON_VERSION=3.12.8`. To seed once, run
   `python -m scripts.seed` from your PC with `DATABASE_URL` pointed at the hosted database.
3. **Frontend (Vercel):** root directory `frontend`, preset Vite, set `VITE_API_URL` to the Render URL,
   then deploy. Redeploy after changing it, because Vite reads it at build time.

## Screenshots
![Desktop view](docs/screenshots/desktop.png)

<img src="docs/screenshots/mobile.png" alt="Mobile view" width="280">

## Known limitations
- No authentication: `X-Member-Id` is trusted, as the assignment specifies. Not safe for real users.
- Seeded dates are relative to the seed day; reseed with `--reset` once classes have passed.
- A promoted member is not notified; they see it when the page refreshes (on focus or every 30 s).
- No admin screens, pagination or rate limiting.
- No automated frontend tests.

"""Tests run against a REAL PostgreSQL database (TEST_DATABASE_URL). Nothing is mocked.

The only dependency override is get_db, which points the app at the test database.
"""
from datetime import timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, select, text
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import get_db
from app.core.timezone import now_ist
from app.main import app
from app.models import Booking, FitnessClass, Member

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _test_url() -> str:
    url = settings.test_database_url
    if not url:
        pytest.exit("TEST_DATABASE_URL is not set (see .env.example)", returncode=1)
    name = make_url(url).database or ""
    if "test" not in name or name == make_url(settings.database_url).database:
        pytest.exit("Refusing to wipe a database that is not a dedicated *test* database", returncode=1)
    return url


@pytest.fixture(scope="session")
def engine():
    url = _test_url()
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.attributes["database_url"] = url
    command.upgrade(config, "head")  # the tests also exercise the real migration
    engine = create_engine(url, pool_size=20, isolation_level="READ COMMITTED")
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(engine):
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE bookings, classes, members RESTART IDENTITY CASCADE"))
    return sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture
def client(session_factory):
    def test_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def make_members(session_factory):
    def make(count: int) -> list[int]:
        with session_factory.begin() as db:
            members = [Member(name=f"Member {i}", email=f"m{i}@test.local") for i in range(1, count + 1)]
            db.add_all(members)
            db.flush()
            return [m.id for m in members]

    return make


@pytest.fixture
def make_class(session_factory):
    def make(capacity: int = 2, starts_in: timedelta = timedelta(days=1), starts_at=None, name="Spin") -> int:
        with session_factory.begin() as db:
            row = FitnessClass(
                name=name, description="test class", capacity=capacity, starts_at=starts_at or now_ist() + starts_in
            )
            db.add(row)
            db.flush()
            return row.id

    return make


@pytest.fixture
def statuses(session_factory):
    """{member_id: status} of active rows, read straight from the database."""

    def read(class_id: int) -> dict[int, str]:
        with session_factory() as db:
            rows = db.scalars(
                select(Booking).where(Booking.class_id == class_id, Booking.status != "CANCELLED").order_by(Booking.id)
            )
            return {b.member_id: b.status for b in rows}

    return read


def headers(member_id: int) -> dict[str, str]:
    return {"X-Member-Id": str(member_id)}

import os
import time
from collections.abc import AsyncIterator, Iterator

os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-with-at-least-32-bytes")

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

from app.core.dependencies import get_connection
from app.infras.db.tables import metadata
from app.main import app

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5433/toeic_test",
)


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


def _ensure_database_exists(url: str, attempts: int = 5, delay: float = 1.0) -> None:
    parsed = make_url(url)
    db_name = parsed.database
    admin_url = parsed.set(database="postgres")

    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        last_error: OperationalError | None = None
        for attempt in range(attempts):
            try:
                with admin_engine.connect() as conn:
                    exists = conn.execute(
                        text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": db_name}
                    ).first()
                    if exists is None:
                        conn.execute(text(f'CREATE DATABASE "{db_name}"'))
                    return
            except OperationalError as exc:
                last_error = exc
                if attempt < attempts - 1:
                    time.sleep(delay)
        assert last_error is not None
        raise last_error
    finally:
        admin_engine.dispose()


@pytest.fixture(scope="session")
def _prepared_schema() -> Iterator[None]:
    _ensure_database_exists(TEST_DATABASE_URL)

    sync_engine = create_engine(TEST_DATABASE_URL)
    try:
        with sync_engine.begin() as conn:
            metadata.drop_all(conn)
            metadata.create_all(conn)
    finally:
        sync_engine.dispose()

    yield


@pytest.fixture(scope="session")
def test_engine(_prepared_schema: None):
    engine = create_async_engine(TEST_DATABASE_URL)
    yield engine


@pytest.fixture
async def conn(test_engine) -> AsyncIterator[AsyncConnection]:
    """A connection in a transaction rolled back after each test — no cross-test state."""
    async with test_engine.connect() as connection:
        trans = await connection.begin()
        try:
            yield connection
        finally:
            await trans.rollback()


@pytest.fixture
async def client(conn: AsyncConnection) -> AsyncIterator[AsyncClient]:
    async def _override_get_connection() -> AsyncIterator[AsyncConnection]:
        yield conn

    app.dependency_overrides[get_connection] = _override_get_connection
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
    finally:
        app.dependency_overrides.pop(get_connection, None)

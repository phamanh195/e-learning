import pytest

from app.repositories.user_repository import UserRepository
from tests.integrations.factories import seed_user

pytestmark = pytest.mark.anyio


async def test_create_returns_user(conn):
    repository = UserRepository(conn)

    user = await repository.create("bob", "hashed-value")

    assert user.id is not None
    assert user.username == "bob"
    assert user.hashed_password == "hashed-value"


async def test_find_by_username_returns_user(conn):
    seeded = await seed_user(conn, username="carol")
    repository = UserRepository(conn)

    user = await repository.find_by_username("carol")

    assert user is not None
    assert user.id == seeded["id"]


async def test_find_by_id_returns_user(conn):
    seeded = await seed_user(conn, username="dave")
    repository = UserRepository(conn)

    user = await repository.find_by_id(seeded["id"])

    assert user is not None
    assert user.username == "dave"

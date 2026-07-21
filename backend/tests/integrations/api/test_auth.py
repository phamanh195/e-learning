import pytest

from app.core.config import settings
from app.core.security import create_refresh_token
from tests.integrations.factories import seed_user

pytestmark = pytest.mark.anyio


async def test_login_returns_access_token_and_sets_refresh_cookie(client, conn):
    await seed_user(conn, username="alice", password="hunter2")

    resp = await client.post("/api/auth/login", json={"username": "alice", "password": "hunter2"})

    assert resp.status_code == 200
    assert resp.json()["data"]["access_token"]
    assert settings.refresh_token_cookie_name in resp.cookies


async def test_refresh_returns_new_access_token(client, conn):
    user = await seed_user(conn, username="alice", password="hunter2")
    refresh_token = create_refresh_token(user["id"])
    client.cookies.set(settings.refresh_token_cookie_name, refresh_token)

    resp = await client.post("/api/auth/refresh")

    assert resp.status_code == 200
    assert resp.json()["data"]["access_token"]


async def test_logout_clears_refresh_cookie(client):
    resp = await client.post("/api/auth/logout")

    assert resp.status_code == 204
    set_cookie = resp.headers.get("set-cookie", "")
    assert settings.refresh_token_cookie_name in set_cookie

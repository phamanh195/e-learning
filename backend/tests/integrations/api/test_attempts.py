import pytest

from tests.integrations.api.conftest import auth_headers
from tests.integrations.factories import seed_attempt, seed_book, seed_exam, seed_user

pytestmark = pytest.mark.anyio


async def _seed_catalog(
    conn, *, book_code: str = "TOEIC-RC-01", exam_code: str = "TOEIC-RC-01-T01"
):
    user = await seed_user(conn)
    await seed_book(conn, book_code=book_code, name="TOEIC RC Practice 1")
    await seed_exam(conn, exam_code=exam_code, book_code=book_code)
    return user


async def test_submit_attempt_returns_created_result(client, conn):
    user = await _seed_catalog(conn)

    resp = await client.post(
        "/api/attempts",
        headers=auth_headers(user["id"]),
        json={
            "exam_code": "TOEIC-RC-01-T01",
            "attempted_at": "2026-07-20T09:00:00Z",
            "completed_at": "2026-07-20T09:30:00Z",
            "answers": {"1": "C"},
        },
    )

    assert resp.status_code == 201
    body = resp.json()["data"]
    assert body["total_corrections"] == 1
    assert body["score"] == 990.0


async def test_list_filter_books_returns_attempted_books(client, conn):
    user = await _seed_catalog(conn)
    await seed_attempt(conn, user_id=user["id"])

    resp = await client.get("/api/attempts/filters/books", headers=auth_headers(user["id"]))

    assert resp.status_code == 200
    assert resp.json()["data"] == [{"book_code": "TOEIC-RC-01", "name": "TOEIC RC Practice 1"}]


async def test_list_filter_exams_returns_attempted_exams(client, conn):
    user = await _seed_catalog(conn)
    await seed_attempt(conn, user_id=user["id"])

    resp = await client.get(
        "/api/attempts/filters/exams",
        params={"book_code": "TOEIC-RC-01"},
        headers=auth_headers(user["id"]),
    )

    assert resp.status_code == 200
    assert resp.json()["data"] == [{"exam_code": "TOEIC-RC-01-T01", "name": "Test 1"}]


async def test_browse_attempts_returns_history(client, conn):
    user = await _seed_catalog(conn)
    await seed_attempt(conn, user_id=user["id"])

    resp = await client.get("/api/attempts", headers=auth_headers(user["id"]))

    assert resp.status_code == 200
    body = resp.json()
    assert body["metadata"]["total_items"] == 1
    assert body["data"][0]["exam_code"] == "TOEIC-RC-01-T01"


async def test_get_attempt_detail_returns_full_attempt(client, conn):
    user = await _seed_catalog(conn)
    seeded = await seed_attempt(conn, user_id=user["id"])

    resp = await client.get(
        f"/api/attempts/{seeded['id']}", headers=auth_headers(user["id"])
    )

    assert resp.status_code == 200
    body = resp.json()["data"]
    assert body["attempt_id"] == seeded["id"]
    assert body["questions"][0]["correct_answer"] == "C"

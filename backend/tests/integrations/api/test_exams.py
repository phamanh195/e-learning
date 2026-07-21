import pytest

from tests.integrations.api.conftest import auth_headers
from tests.integrations.factories import seed_book, seed_exam, seed_user

pytestmark = pytest.mark.anyio


async def test_browse_books_returns_books_with_exams(client, conn):
    user = await seed_user(conn)
    await seed_book(conn, book_code="TOEIC-RC-01", name="TOEIC RC Practice 1")
    await seed_exam(conn, exam_code="TOEIC-RC-01-T01", book_code="TOEIC-RC-01")

    resp = await client.get("/api/books", headers=auth_headers(user["id"]))

    assert resp.status_code == 200
    body = resp.json()
    assert body["metadata"]["total_items"] == 1
    assert body["data"][0]["book_code"] == "TOEIC-RC-01"
    assert body["data"][0]["exams"][0]["exam_code"] == "TOEIC-RC-01-T01"


async def test_get_exam_returns_exam_detail(client, conn):
    user = await seed_user(conn)
    await seed_book(conn, book_code="TOEIC-RC-01", name="TOEIC RC Practice 1")
    await seed_exam(conn, exam_code="TOEIC-RC-01-T01", book_code="TOEIC-RC-01")

    resp = await client.get("/api/exams/TOEIC-RC-01-T01", headers=auth_headers(user["id"]))

    assert resp.status_code == 200
    body = resp.json()["data"]
    assert body["exam_code"] == "TOEIC-RC-01-T01"
    assert body["book_name"] == "TOEIC RC Practice 1"
    assert body["questions"][0]["preview_url"]

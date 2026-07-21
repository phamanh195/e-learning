from datetime import datetime

import pytest

from app.repositories.attempt_repository import AttemptRepository
from tests.integrations.factories import seed_attempt, seed_book, seed_exam, seed_user

pytestmark = pytest.mark.anyio


async def _seed_catalog(
    conn, *, book_code: str = "TOEIC-RC-01", exam_code: str = "TOEIC-RC-01-T01"
):
    user = await seed_user(conn)
    await seed_book(conn, book_code=book_code)
    await seed_exam(conn, exam_code=exam_code, book_code=book_code)
    return user


async def test_create_returns_attempt(conn):
    user = await _seed_catalog(conn)
    repository = AttemptRepository(conn)

    attempt = await repository.create(
        user_id=user["id"],
        exam_code="TOEIC-RC-01-T01",
        book_code="TOEIC-RC-01",
        attempted_at=datetime.now(),
        completed_at=datetime.now(),
        answers={"1": "C"},
        total_corrections=1,
        score=990.0,
    )

    assert attempt.id is not None
    assert attempt.user_id == user["id"]
    assert attempt.score == 990.0


async def test_find_by_id_and_user_returns_attempt(conn):
    user = await _seed_catalog(conn)
    seeded = await seed_attempt(conn, user_id=user["id"])
    repository = AttemptRepository(conn)

    attempt = await repository.find_by_id_and_user(seeded["id"], user["id"])

    assert attempt is not None
    assert attempt.id == seeded["id"]


async def test_count_by_user_returns_count(conn):
    user = await _seed_catalog(conn)
    await seed_attempt(conn, user_id=user["id"])
    repository = AttemptRepository(conn)

    total = await repository.count_by_user(user["id"], None, None)

    assert total == 1


async def test_list_by_user_returns_history_entries(conn):
    user = await _seed_catalog(conn)
    await seed_attempt(conn, user_id=user["id"])
    repository = AttemptRepository(conn)

    entries = await repository.list_by_user(user["id"], None, None, 10, 0)

    assert len(entries) == 1
    assert entries[0].exam_code == "TOEIC-RC-01-T01"
    assert entries[0].book_name == "TOEIC RC Practice 1"


async def test_list_latest_completed_by_exam_codes_returns_latest(conn):
    user = await _seed_catalog(conn)
    seeded = await seed_attempt(conn, user_id=user["id"])
    repository = AttemptRepository(conn)

    latest = await repository.list_latest_completed_by_exam_codes(
        user["id"], ["TOEIC-RC-01-T01"]
    )

    assert latest["TOEIC-RC-01-T01"].score == seeded["score"]


async def test_list_distinct_books_for_user_returns_books(conn):
    user = await _seed_catalog(conn)
    await seed_attempt(conn, user_id=user["id"])
    repository = AttemptRepository(conn)

    books = await repository.list_distinct_books_for_user(user["id"])

    assert [book.book_code for book in books] == ["TOEIC-RC-01"]


async def test_list_distinct_exams_for_user_book_returns_exams(conn):
    user = await _seed_catalog(conn)
    await seed_attempt(conn, user_id=user["id"])
    repository = AttemptRepository(conn)

    exams = await repository.list_distinct_exams_for_user_book(user["id"], "TOEIC-RC-01")

    assert [exam.exam_code for exam in exams] == ["TOEIC-RC-01-T01"]

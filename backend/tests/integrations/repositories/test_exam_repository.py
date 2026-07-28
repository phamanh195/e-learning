import pytest

from app.domain.models.exam import Question
from app.repositories.exam_repository import ExamRepository
from tests.integrations.factories import DEFAULT_QUESTION, seed_book, seed_exam

pytestmark = pytest.mark.anyio


async def test_find_by_code_returns_exam(conn):
    await seed_book(conn)
    await seed_exam(conn, exam_code="TOEIC-RC-01-T01")
    repository = ExamRepository(conn)

    exam = await repository.find_by_code("TOEIC-RC-01-T01")

    assert exam is not None
    assert exam.exam_code == "TOEIC-RC-01-T01"
    assert exam.book_code == "TOEIC-RC-01"
    assert len(exam.questions) == 1


async def test_find_book_by_code_returns_book(conn):
    await seed_book(conn, book_code="TOEIC-RC-02", name="TOEIC RC Practice 2")
    repository = ExamRepository(conn)

    book = await repository.find_book_by_code("TOEIC-RC-02")

    assert book is not None
    assert book.name == "TOEIC RC Practice 2"


async def test_count_books_returns_count(conn):
    await seed_book(conn, book_code="TOEIC-RC-01", name="Practice 1")
    await seed_book(conn, book_code="TOEIC-RC-02", name="Practice 2")
    repository = ExamRepository(conn)

    total = await repository.count_books(None)

    assert total == 2


async def test_list_books_returns_books(conn):
    await seed_book(conn, book_code="TOEIC-RC-01", name="Practice 1")
    repository = ExamRepository(conn)

    books = await repository.list_books(None, 10, 0)

    assert [book.book_code for book in books] == ["TOEIC-RC-01"]


async def test_list_exams_for_books_returns_exams(conn):
    await seed_book(conn, book_code="TOEIC-RC-01")
    await seed_exam(conn, exam_code="TOEIC-RC-01-T01", book_code="TOEIC-RC-01")
    repository = ExamRepository(conn)

    exams = await repository.list_exams_for_books(["TOEIC-RC-01"])

    assert [exam.exam_code for exam in exams] == ["TOEIC-RC-01-T01"]


async def test_upsert_book_creates_book(conn):
    repository = ExamRepository(conn)

    book = await repository.upsert_book("TOEIC-RC-01", "TOEIC RC Practice 1")

    assert book.book_code == "TOEIC-RC-01"
    assert book.name == "TOEIC RC Practice 1"


async def test_upsert_exam_creates_exam(conn):
    await seed_book(conn)
    repository = ExamRepository(conn)
    questions = [Question(**DEFAULT_QUESTION)]

    exam = await repository.upsert_exam(
        exam_code="TOEIC-RC-01-T01",
        book_code="TOEIC-RC-01",
        name="Test 1",
        duration_seconds=7200,
        questions=questions,
        paragraphs=[],
        total_score=990.0,
    )

    assert exam.exam_code == "TOEIC-RC-01-T01"
    assert exam.book_code == "TOEIC-RC-01"
    assert exam.total_questions == 1

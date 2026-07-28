"""Seed helpers shared by integrations/api and integrations/repositories tests.

Each helper inserts directly via `infras.db.tables` (bypassing services/repositories under
test) and returns the identifiers the caller needs to seed further rows or make assertions.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.security import hash_password
from app.infras.db.tables import book_table, exam_attempt_table, exam_table, user_table

DEFAULT_QUESTION: dict[str, Any] = {
    "id": 1,
    "part": 5,
    "question": "The report ___ by the manager yesterday.",
    "options": {"A": "wrote", "B": "written", "C": "was written", "D": "writes"},
    "correct_answer": "C",
    "page": 12,
    "explaination": "Passive voice is required here.",
    "paragraph_id": None,
}


async def seed_user(
    conn: AsyncConnection, *, username: str = "alice", password: str = "hunter2"
) -> dict[str, Any]:
    row = (
        await conn.execute(
            insert(user_table)
            .values(username=username, hashed_password=hash_password(password))
            .returning(*user_table.c)
        )
    ).one()
    return dict(row._mapping)


async def seed_book(
    conn: AsyncConnection, *, book_code: str = "TOEIC-RC-01", name: str = "TOEIC RC Practice 1"
) -> dict[str, Any]:
    row = (
        await conn.execute(
            insert(book_table).values(book_code=book_code, name=name).returning(*book_table.c)
        )
    ).one()
    return dict(row._mapping)


async def seed_exam(
    conn: AsyncConnection,
    *,
    exam_code: str = "TOEIC-RC-01-T01",
    book_code: str = "TOEIC-RC-01",
    name: str = "Test 1",
    duration_seconds: int = 7200,
    questions: list[dict[str, Any]] | None = None,
    paragraphs: list[dict[str, Any]] | None = None,
    total_score: float = 990.0,
) -> dict[str, Any]:
    questions = questions if questions is not None else [DEFAULT_QUESTION]
    paragraphs = paragraphs if paragraphs is not None else []
    row = (
        await conn.execute(
            insert(exam_table)
            .values(
                exam_code=exam_code,
                book_code=book_code,
                name=name,
                duration_seconds=duration_seconds,
                questions=questions,
                paragraphs=paragraphs,
                total_questions=len(questions),
                total_score=total_score,
            )
            .returning(*exam_table.c)
        )
    ).one()
    return dict(row._mapping)


async def seed_attempt(
    conn: AsyncConnection,
    *,
    user_id: int,
    book_code: str = "TOEIC-RC-01",
    exam_code: str = "TOEIC-RC-01-T01",
    attempted_at: datetime | None = None,
    completed_at: datetime | None = None,
    answers: dict[str, str] | None = None,
    total_corrections: int = 1,
    score: float = 990.0,
) -> dict[str, Any]:
    now = datetime.now()
    row = (
        await conn.execute(
            insert(exam_attempt_table)
            .values(
                user_id=user_id,
                book_code=book_code,
                exam_code=exam_code,
                attempted_at=attempted_at or now,
                completed_at=completed_at if completed_at is not None else now,
                answers=answers if answers is not None else {"1": "C"},
                total_corrections=total_corrections,
                score=score,
            )
            .returning(*exam_attempt_table.c)
        )
    ).one()
    return dict(row._mapping)

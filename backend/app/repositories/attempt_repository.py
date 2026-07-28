from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import Row, delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncConnection

from app.domain.models.attempt import Attempt, AttemptHistoryEntry, AttemptSummary
from app.domain.models.book import Book
from app.domain.models.exam import ExamCatalogEntry
from app.infras.db.tables import book_table, exam_attempt_table, exam_table


def _to_attempt(row: Row[Any]) -> Attempt:
    return Attempt(
        id=row.id,
        book_code=row.book_code,
        exam_code=row.exam_code,
        user_id=row.user_id,
        attempted_at=row.attempted_at,
        completed_at=row.completed_at,
        answers=row.answers,
        total_corrections=row.total_corrections,
        score=row.score,
    )


def _history_filters(user_id: int, book_code: str | None, exam_code: str | None) -> list[Any]:
    filters: list[Any] = [
        exam_attempt_table.c.user_id == user_id,
        exam_attempt_table.c.completed_at.is_not(None),
    ]
    if book_code:
        filters.append(exam_attempt_table.c.book_code == book_code)
    if exam_code:
        filters.append(exam_attempt_table.c.exam_code == exam_code)
    return filters


class AttemptRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def create(
        self,
        *,
        user_id: int,
        exam_code: str,
        book_code: str,
        attempted_at: datetime,
        completed_at: datetime,
        answers: dict[str, str],
        total_corrections: int,
        score: float,
    ) -> Attempt:
        row = (
            await self._conn.execute(
                insert(exam_attempt_table)
                .values(
                    user_id=user_id,
                    exam_code=exam_code,
                    book_code=book_code,
                    attempted_at=attempted_at,
                    completed_at=completed_at,
                    answers=answers,
                    total_corrections=total_corrections,
                    score=score,
                )
                .returning(*exam_attempt_table.c)
            )
        ).one()
        return _to_attempt(row)

    async def delete_all(self) -> int:
        result = await self._conn.execute(delete(exam_attempt_table))
        return result.rowcount

    async def find_by_id_and_user(self, attempt_id: int, user_id: int) -> Attempt | None:
        row = (
            await self._conn.execute(
                select(exam_attempt_table).where(
                    exam_attempt_table.c.id == attempt_id,
                    exam_attempt_table.c.user_id == user_id,
                )
            )
        ).first()
        return _to_attempt(row) if row else None

    async def count_by_user(
        self, user_id: int, book_code: str | None, exam_code: str | None
    ) -> int:
        stmt = (
            select(func.count())
            .select_from(exam_attempt_table)
            .where(*_history_filters(user_id, book_code, exam_code))
        )
        return (await self._conn.execute(stmt)).scalar_one()

    async def list_by_user(
        self,
        user_id: int,
        book_code: str | None,
        exam_code: str | None,
        limit: int,
        offset: int,
    ) -> list[AttemptHistoryEntry]:
        stmt = (
            select(
                exam_attempt_table.c.id,
                exam_attempt_table.c.book_code,
                book_table.c.name.label("book_name"),
                exam_attempt_table.c.exam_code,
                exam_table.c.name.label("exam_name"),
                exam_attempt_table.c.attempted_at,
                exam_attempt_table.c.total_corrections,
                exam_table.c.total_questions,
                exam_attempt_table.c.score,
            )
            .join(book_table, book_table.c.book_code == exam_attempt_table.c.book_code)
            .join(exam_table, exam_table.c.exam_code == exam_attempt_table.c.exam_code)
            .where(*_history_filters(user_id, book_code, exam_code))
            .order_by(exam_attempt_table.c.attempted_at.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = (await self._conn.execute(stmt)).all()
        return [
            AttemptHistoryEntry(
                id=row.id,
                book_code=row.book_code,
                book_name=row.book_name,
                exam_code=row.exam_code,
                exam_name=row.exam_name,
                attempted_at=row.attempted_at,
                total_corrections=row.total_corrections,
                total_questions=row.total_questions,
                score=row.score,
            )
            for row in rows
        ]

    async def list_latest_completed_by_exam_codes(
        self, user_id: int, exam_codes: Sequence[str]
    ) -> dict[str, AttemptSummary]:
        if not exam_codes:
            return {}
        stmt = (
            select(
                exam_attempt_table.c.exam_code,
                exam_attempt_table.c.attempted_at,
                exam_attempt_table.c.total_corrections,
                exam_attempt_table.c.score,
            )
            .where(
                exam_attempt_table.c.user_id == user_id,
                exam_attempt_table.c.completed_at.is_not(None),
                exam_attempt_table.c.exam_code.in_(exam_codes),
            )
            .order_by(exam_attempt_table.c.exam_code, exam_attempt_table.c.attempted_at.desc())
        )
        rows = (await self._conn.execute(stmt)).all()

        latest: dict[str, AttemptSummary] = {}
        for row in rows:
            if row.exam_code in latest:
                continue
            latest[row.exam_code] = AttemptSummary(
                exam_code=row.exam_code,
                attempted_at=row.attempted_at,
                total_corrections=row.total_corrections,
                score=row.score,
            )
        return latest

    async def list_distinct_books_for_user(self, user_id: int) -> list[Book]:
        stmt = (
            select(book_table)
            .join(
                exam_attempt_table,
                exam_attempt_table.c.book_code == book_table.c.book_code,
            )
            .where(
                exam_attempt_table.c.user_id == user_id,
                exam_attempt_table.c.completed_at.is_not(None),
            )
            .distinct()
            .order_by(book_table.c.name)
        )
        rows = (await self._conn.execute(stmt)).all()
        return [
            Book(book_code=row.book_code, name=row.name, created_at=row.created_at) for row in rows
        ]

    async def list_distinct_exams_for_user_book(
        self, user_id: int, book_code: str
    ) -> list[ExamCatalogEntry]:
        stmt = (
            select(
                exam_table.c.exam_code,
                exam_table.c.book_code,
                exam_table.c.name,
                exam_table.c.duration_seconds,
                exam_table.c.total_questions,
            )
            .join(exam_attempt_table, exam_attempt_table.c.exam_code == exam_table.c.exam_code)
            .where(
                exam_attempt_table.c.user_id == user_id,
                exam_attempt_table.c.book_code == book_code,
                exam_attempt_table.c.completed_at.is_not(None),
            )
            .distinct()
            .order_by(exam_table.c.name)
        )
        rows = (await self._conn.execute(stmt)).all()
        return [
            ExamCatalogEntry(
                exam_code=row.exam_code,
                book_code=row.book_code,
                name=row.name,
                duration_seconds=row.duration_seconds,
                total_questions=row.total_questions,
            )
            for row in rows
        ]

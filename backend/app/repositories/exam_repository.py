from collections.abc import Sequence
from dataclasses import asdict
from typing import Any

from sqlalchemy import Row, delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncConnection

from app.domain.models.book import Book
from app.domain.models.exam import Exam, ExamCatalogEntry, Paragraph, Question
from app.infras.db.tables import book_table, exam_table


def _to_book(row: Row[Any]) -> Book:
    return Book(book_code=row.book_code, name=row.name, created_at=row.created_at)


def _to_exam(row: Row[Any]) -> Exam:
    questions = [Question(**question) for question in row.questions]
    paragraphs = [Paragraph(**paragraph) for paragraph in row.paragraphs]
    return Exam(
        exam_code=row.exam_code,
        book_code=row.book_code,
        name=row.name,
        duration_seconds=row.duration_seconds,
        questions=questions,
        paragraphs=paragraphs,
        total_questions=row.total_questions,
        total_score=row.total_score,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class ExamRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def find_by_code(self, exam_code: str) -> Exam | None:
        row = (
            await self._conn.execute(select(exam_table).where(exam_table.c.exam_code == exam_code))
        ).first()
        return _to_exam(row) if row else None

    async def find_book_by_code(self, book_code: str) -> Book | None:
        row = (
            await self._conn.execute(select(book_table).where(book_table.c.book_code == book_code))
        ).first()
        return _to_book(row) if row else None

    async def count_books(self, search: str | None) -> int:
        stmt = select(func.count()).select_from(book_table)
        if search:
            stmt = stmt.where(book_table.c.name.ilike(f"%{search}%"))
        return (await self._conn.execute(stmt)).scalar_one()

    async def list_books(self, search: str | None, limit: int, offset: int) -> list[Book]:
        stmt = select(book_table)
        if search:
            stmt = stmt.where(book_table.c.name.ilike(f"%{search}%"))
        stmt = stmt.order_by(book_table.c.created_at.desc()).limit(limit).offset(offset)
        rows = (await self._conn.execute(stmt)).all()
        return [_to_book(row) for row in rows]

    async def list_exams_for_books(self, book_codes: Sequence[str]) -> list[ExamCatalogEntry]:
        if not book_codes:
            return []
        stmt = (
            select(
                exam_table.c.exam_code,
                exam_table.c.book_code,
                exam_table.c.name,
                exam_table.c.duration_seconds,
                exam_table.c.total_questions,
            )
            .where(exam_table.c.book_code.in_(book_codes))
            .order_by(exam_table.c.book_code, exam_table.c.exam_code)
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

    async def upsert_book(self, book_code: str, name: str) -> Book:
        stmt = (
            pg_insert(book_table)
            .values(book_code=book_code, name=name)
            .on_conflict_do_update(index_elements=[book_table.c.book_code], set_={"name": name})
            .returning(*book_table.c)
        )
        row = (await self._conn.execute(stmt)).one()
        return _to_book(row)

    async def upsert_exam(
        self,
        exam_code: str,
        book_code: str,
        name: str,
        duration_seconds: int,
        questions: list[Question],
        paragraphs: list[Paragraph],
        total_score: float,
    ) -> Exam:
        values = {
            "book_code": book_code,
            "name": name,
            "duration_seconds": duration_seconds,
            "questions": [asdict(question) for question in questions],
            "paragraphs": [asdict(paragraph) for paragraph in paragraphs],
            "total_questions": len(questions),
            "total_score": total_score,
        }
        stmt = (
            pg_insert(exam_table)
            .values(exam_code=exam_code, **values)
            .on_conflict_do_update(index_elements=[exam_table.c.exam_code], set_=values)
            .returning(*exam_table.c)
        )
        row = (await self._conn.execute(stmt)).one()
        return _to_exam(row)

    async def delete_all_exams(self) -> int:
        result = await self._conn.execute(delete(exam_table))
        return result.rowcount

    async def delete_all_books(self) -> int:
        result = await self._conn.execute(delete(book_table))
        return result.rowcount

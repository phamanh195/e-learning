from app.domain.constants.pagination import DEFAULT_BOOK_PAGE_SIZE, MAX_BOOK_PAGE_SIZE
from app.domain.rules.preview import question_page_path
from app.domain.rules.scoring import correct_percent
from app.exceptions import NotFoundError
from app.infras.storage.file_storage import FileStorage
from app.repositories.attempt_repository import AttemptRepository
from app.repositories.exam_repository import ExamRepository
from app.shared.messages import Messages
from app.shared.schemas.exam import (
    BookWithExams,
    ExamDetail,
    ExamSummary,
    ParagraphPublic,
    QuestionPublic,
)
from app.shared.utils.pagination import clamp_page_size
from app.shared.utils.pagination import offset as page_offset


class ExamService:
    def __init__(
        self,
        exam_repository: ExamRepository,
        attempt_repository: AttemptRepository,
        file_storage: FileStorage,
    ) -> None:
        self._exam_repository = exam_repository
        self._attempt_repository = attempt_repository
        self._file_storage = file_storage

    async def get_exam(self, exam_code: str) -> ExamDetail:
        exam = await self._exam_repository.find_by_code(exam_code)
        if exam is None:
            raise NotFoundError(Messages.EXAM_NOT_FOUND.format(exam_code=exam_code))
        book = await self._exam_repository.find_book_by_code(exam.book_code)
        if book is None:
            raise NotFoundError(Messages.EXAM_NOT_FOUND.format(exam_code=exam.book_code))

        questions = [
            QuestionPublic(
                id=question.id,
                part=question.part,
                question=question.question,
                options=question.options,
                page=question.page,
                preview_url=self._file_storage.get_static_url(
                    question_page_path(book.book_code, question.page)
                ),
                paragraph_id=question.paragraph_id,
            )
            for question in exam.questions
        ]
        paragraphs = [
            ParagraphPublic(
                paragraph_id=paragraph.paragraph_id,
                part=paragraph.part,
                paragraph=paragraph.paragraph,
                related_question_ids=paragraph.related_question_ids,
            )
            for paragraph in exam.paragraphs
        ]
        return ExamDetail(
            exam_code=exam.exam_code,
            book_code=exam.book_code,
            book_name=book.name,
            name=exam.name,
            duration_seconds=exam.duration_seconds,
            total_questions=exam.total_questions,
            total_score=exam.total_score,
            questions=questions,
            paragraphs=paragraphs,
        )

    async def browse_books(
        self,
        user_id: int,
        search: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[BookWithExams], int, int]:
        """Returns (books with their exam summaries, total_items, page_size)."""
        limit = clamp_page_size(
            page_size, default=DEFAULT_BOOK_PAGE_SIZE, max_size=MAX_BOOK_PAGE_SIZE
        )
        total_items = await self._exam_repository.count_books(search)
        books = await self._exam_repository.list_books(search, limit, page_offset(page, limit))

        exams = await self._exam_repository.list_exams_for_books([book.book_code for book in books])
        latest_by_exam = await self._attempt_repository.list_latest_completed_by_exam_codes(
            user_id, [exam.exam_code for exam in exams]
        )

        exams_by_book: dict[str, list[ExamSummary]] = {}
        for exam in exams:
            latest = latest_by_exam.get(exam.exam_code)
            exams_by_book.setdefault(exam.book_code, []).append(
                ExamSummary(
                    exam_code=exam.exam_code,
                    name=exam.name,
                    duration_seconds=exam.duration_seconds,
                    total_questions=exam.total_questions,
                    taken=latest is not None,
                    latest_score=latest.score if latest else None,
                    latest_correct_percent=(
                        correct_percent(latest.total_corrections, exam.total_questions)
                        if latest
                        else None
                    ),
                    latest_attempted_at=latest.attempted_at if latest else None,
                )
            )

        data = [
            BookWithExams(
                book_code=book.book_code,
                name=book.name,
                created_at=book.created_at,
                exams=exams_by_book.get(book.book_code, []),
            )
            for book in books
        ]
        return data, total_items, limit

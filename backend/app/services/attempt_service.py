from app.domain.constants.pagination import DEFAULT_ATTEMPT_PAGE_SIZE, MAX_ATTEMPT_PAGE_SIZE
from app.domain.rules.preview import question_page_path
from app.domain.rules.scoring import calculate_score, correct_percent, count_corrections
from app.exceptions import NotFoundError
from app.infras.storage.file_storage import FileStorage
from app.repositories.attempt_repository import AttemptRepository
from app.repositories.exam_repository import ExamRepository
from app.shared.messages import Messages
from app.shared.schemas.attempt import (
    AttemptDetail,
    AttemptListItem,
    SubmitAttemptRequest,
    SubmitAttemptResult,
)
from app.shared.schemas.exam import (
    BookFilterItem,
    ExamFilterItem,
    ParagraphPublic,
    QuestionWithAnswer,
)
from app.shared.utils.pagination import clamp_page_size
from app.shared.utils.pagination import offset as page_offset


class AttemptService:
    def __init__(
        self,
        attempt_repository: AttemptRepository,
        exam_repository: ExamRepository,
        file_storage: FileStorage,
    ) -> None:
        self._attempt_repository = attempt_repository
        self._exam_repository = exam_repository
        self._file_storage = file_storage

    async def submit_attempt(self, user_id: int, body: SubmitAttemptRequest) -> SubmitAttemptResult:
        exam = await self._exam_repository.find_by_code(body.exam_code)
        if exam is None:
            raise NotFoundError(Messages.EXAM_NOT_FOUND.format(exam_code=body.exam_code))

        total_corrections = count_corrections(exam, body.answers)
        score = calculate_score(exam, total_corrections)

        attempt = await self._attempt_repository.create(
            user_id=user_id,
            exam_code=exam.exam_code,
            book_code=exam.book_code,
            attempted_at=body.attempted_at,
            completed_at=body.completed_at,
            answers=body.answers,
            total_corrections=total_corrections,
            score=score,
        )
        return SubmitAttemptResult(
            attempt_id=attempt.id,
            total_corrections=attempt.total_corrections,
            total_questions=exam.total_questions,
            score=attempt.score,
            completed_at=attempt.completed_at,  # type: ignore[arg-type]  # always set right after create
        )

    async def get_attempt_detail(self, user_id: int, attempt_id: int) -> AttemptDetail:
        attempt = await self._attempt_repository.find_by_id_and_user(attempt_id, user_id)
        if attempt is None:
            raise NotFoundError(Messages.ATTEMPT_NOT_FOUND.format(attempt_id=attempt_id))

        exam = await self._exam_repository.find_by_code(attempt.exam_code)
        book = await self._exam_repository.find_book_by_code(attempt.book_code)
        assert exam is not None  # noqa: S101 — guaranteed by exam_attempt's FK to exam
        assert book is not None  # noqa: S101 — guaranteed by exam_attempt's FK to book

        questions = [
            QuestionWithAnswer(
                id=question.id,
                part=question.part,
                question=question.question,
                options=question.options,
                page=question.page,
                preview_url=self._file_storage.get_static_url(
                    question_page_path(book.book_code, question.page)
                ),
                paragraph_id=question.paragraph_id,
                correct_answer=question.correct_answer,
                explaination=question.explaination,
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
        return AttemptDetail(
            attempt_id=attempt.id,
            exam_code=attempt.exam_code,
            book_code=attempt.book_code,
            book_name=book.name,
            name=exam.name,
            total_questions=exam.total_questions,
            total_corrections=attempt.total_corrections,
            score=attempt.score,
            completed_at=attempt.completed_at,  # type: ignore[arg-type]  # only completed attempts are stored
            answers=attempt.answers,
            questions=questions,
            paragraphs=paragraphs,
        )

    async def browse_attempts(
        self,
        user_id: int,
        book_code: str | None,
        exam_code: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[AttemptListItem], int, int]:
        """Returns (entries, total_items, page_size)."""
        limit = clamp_page_size(
            page_size, default=DEFAULT_ATTEMPT_PAGE_SIZE, max_size=MAX_ATTEMPT_PAGE_SIZE
        )
        total_items = await self._attempt_repository.count_by_user(user_id, book_code, exam_code)
        entries = await self._attempt_repository.list_by_user(
            user_id, book_code, exam_code, limit, page_offset(page, limit)
        )
        data = [
            AttemptListItem(
                id=entry.id,
                book_code=entry.book_code,
                book_name=entry.book_name,
                exam_code=entry.exam_code,
                exam_name=entry.exam_name,
                attempted_at=entry.attempted_at,
                correct_percent=correct_percent(entry.total_corrections, entry.total_questions),
                score=entry.score,
            )
            for entry in entries
        ]
        return data, total_items, limit

    async def list_filter_books(self, user_id: int) -> list[BookFilterItem]:
        books = await self._attempt_repository.list_distinct_books_for_user(user_id)
        return [BookFilterItem(book_code=book.book_code, name=book.name) for book in books]

    async def list_filter_exams(self, user_id: int, book_code: str) -> list[ExamFilterItem]:
        exams = await self._attempt_repository.list_distinct_exams_for_user_book(user_id, book_code)
        return [ExamFilterItem(exam_code=exam.exam_code, name=exam.name) for exam in exams]

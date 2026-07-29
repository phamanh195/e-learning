from datetime import datetime

from pydantic import BaseModel


class ParagraphPublic(BaseModel):
    """Shared reading passage — questions reference it via `paragraph_id` (scoped to the exam)."""

    paragraph_id: int
    part: int
    paragraph: str
    related_question_ids: list[int]


class QuestionPublic(BaseModel):
    """Question shape returned before an attempt is graded — no answer key."""

    id: int
    part: int
    question: str
    options: dict[str, str]
    page: int
    preview_url: str
    paragraph_id: int | None


class QuestionWithAnswer(QuestionPublic):
    """Question shape returned once an attempt is graded — includes the answer key."""

    correct_answer: str
    explaination: str


class ExamDetail(BaseModel):
    exam_code: str
    book_code: str
    book_name: str
    name: str
    duration_seconds: int
    total_questions: int
    total_score: float
    questions: list[QuestionPublic]
    paragraphs: list[ParagraphPublic]


class ExamSummary(BaseModel):
    exam_code: str
    name: str
    duration_seconds: int
    total_questions: int
    taken: bool
    latest_score: float | None
    latest_correct_percent: int | None
    latest_attempted_at: datetime | None


class BookWithExams(BaseModel):
    book_code: str
    name: str
    created_at: datetime
    exams: list[ExamSummary]


class BookFilterItem(BaseModel):
    book_code: str
    name: str


class ExamFilterItem(BaseModel):
    exam_code: str
    name: str

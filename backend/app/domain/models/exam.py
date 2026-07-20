from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Question:
    id: int
    part: int
    passage: str
    question: str
    options: dict[str, str]
    correct_answer: str
    page: int
    explaination: str


@dataclass(frozen=True, slots=True)
class ExamCatalogEntry:
    """Lightweight exam row for catalog/browsing views — no `questions` payload."""

    exam_code: str
    book_code: str
    name: str
    duration_seconds: int
    total_questions: int


@dataclass(frozen=True, slots=True)
class Exam:
    id: int
    exam_code: str
    book_code: str
    name: str
    duration_seconds: int
    questions: list[Question]
    total_questions: int
    total_score: float
    created_at: datetime
    updated_at: datetime

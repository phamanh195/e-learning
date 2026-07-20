from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Attempt:
    id: int
    book_code: str
    exam_code: str
    user_id: int
    attempted_at: datetime
    completed_at: datetime | None
    answers: dict[str, str]
    total_corrections: int
    score: float


@dataclass(frozen=True, slots=True)
class AttemptSummary:
    """Latest-completed-attempt view for a given exam, used by the exam/book catalog."""

    exam_code: str
    attempted_at: datetime
    total_corrections: int
    score: float


@dataclass(frozen=True, slots=True)
class AttemptHistoryEntry:
    id: int
    book_code: str
    book_name: str
    exam_code: str
    exam_name: str
    attempted_at: datetime
    total_corrections: int
    total_questions: int
    score: float

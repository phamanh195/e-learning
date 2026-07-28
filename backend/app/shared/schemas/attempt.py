from datetime import datetime

from pydantic import BaseModel

from app.shared.schemas.exam import ParagraphPublic, QuestionWithAnswer


class SubmitAttemptRequest(BaseModel):
    exam_code: str
    attempted_at: datetime
    completed_at: datetime
    answers: dict[str, str]


class SubmitAttemptResult(BaseModel):
    attempt_id: int
    total_corrections: int
    total_questions: int
    score: float
    completed_at: datetime


class AttemptDetail(BaseModel):
    attempt_id: int
    exam_code: str
    book_code: str
    book_name: str
    name: str
    total_questions: int
    total_corrections: int
    score: float
    completed_at: datetime
    answers: dict[str, str]
    questions: list[QuestionWithAnswer]
    paragraphs: list[ParagraphPublic]


class AttemptListItem(BaseModel):
    id: int
    book_code: str
    book_name: str
    exam_code: str
    exam_name: str
    attempted_at: datetime
    correct_percent: int
    score: float

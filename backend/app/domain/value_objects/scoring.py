from typing import Protocol

from app.domain.models.exam import Question


class ScorableExam(Protocol):
    questions: list[Question]
    total_questions: int
    total_score: float

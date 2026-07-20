from app.domain.value_objects.scoring import ScorableExam


def count_corrections(exam: ScorableExam, answers: dict[str, str]) -> int:
    return sum(
        1 for question in exam.questions if answers.get(str(question.id)) == question.correct_answer
    )


def calculate_score(exam: ScorableExam, total_corrections: int) -> float:
    """Raw-score -> scaled-score conversion.

    `database_definitions.md` doesn't ship the official TOEIC scaled-score table, so this
    approximates it as a straight proportion of `exam.total_score`. Replace with the real
    conversion table once it's available.
    """
    if exam.total_questions == 0:
        return 0.0
    return round(total_corrections / exam.total_questions * exam.total_score, 2)


def correct_percent(total_corrections: int, total_questions: int) -> int:
    if total_questions == 0:
        return 0
    return round(total_corrections / total_questions * 100)

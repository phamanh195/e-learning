from pathlib import Path

import pytest

from app.agents.ets_readning_extractor.nodes.aggregate_node import AggregateNode
from app.agents.ets_readning_extractor.schemas import (
    AggregatedExamMeta,
    AggregatedPartMeta,
    BatchExtraction,
    ExamMarker,
    ExtractedAnswerKey,
    ExtractedExamMetadata,
    ExtractedParagraph,
    ExtractedQuestion,
    PartMarker,
)
from app.agents.ets_readning_extractor.state import Batch, BatchResult, ExtractorState

pytestmark = pytest.mark.anyio


def _batch(index: int, start: int, end: int) -> Batch:
    return {"index": index, "abs_start_page": start, "abs_end_page": end}


def _batch_result(
    batch: Batch,
    exams: list[ExamMarker] | None = None,
    parts: list[PartMarker] | None = None,
    questions: list[ExtractedQuestion] | None = None,
    paragraphs: list[ExtractedParagraph] | None = None,
    answers: list[ExtractedAnswerKey] | None = None,
) -> BatchResult:
    return {
        "batch": batch,
        "extraction": BatchExtraction(
            metadata=ExtractedExamMetadata(exams=exams or [], parts=parts or []),
            questions=questions or [],
            paragraphs=paragraphs or [],
            answers=answers or [],
        ),
    }


def _state(batch_results: list[BatchResult], total_pages: int = 10) -> ExtractorState:
    return {
        "book_name": "ETS Test Book",
        "book_slug": "ets_test_book",
        "pdf_path": Path("reading.pdf"),
        "total_pages": total_pages,
        "batch_results": batch_results,
    }


async def test_single_batch_groups_questions_paragraphs_and_answers() -> None:
    batch = _batch(0, 1, 10)
    batch_result = _batch_result(
        batch,
        exams=[ExamMarker(name="Test 1", exam_id="test1", rel_start_page=1)],
        parts=[PartMarker(part_id=7, rel_start_page=1)],
        questions=[
            ExtractedQuestion(
                question_id=147, question="What is X?", options={"A": "a", "B": "b"}, rel_page=2
            ),
            ExtractedQuestion(
                question_id=148, question="What is Y?", options={"A": "a", "B": "b"}, rel_page=2
            ),
        ],
        paragraphs=[
            ExtractedParagraph(
                paragraph="Some passage.", rel_page=2, related_question_ids=[147, 148]
            )
        ],
        answers=[ExtractedAnswerKey(exam_id="test1", answers={"147": "A", "148": "B"})],
    )

    result = await AggregateNode()(_state([batch_result]))

    assert result["metadata"].exams == [
        AggregatedExamMeta(
            exam_id="test1",
            name="Test 1",
            page=1,
            parts=[AggregatedPartMeta(part_id=7, page=1)],
        )
    ]
    (exam,) = result["exams"]
    assert exam.exam_id == "test1"
    assert [q.question_id for q in exam.questions] == [147, 148]
    assert exam.questions[0].answer == "A"
    assert exam.questions[1].answer == "B"
    assert exam.questions[0].part_id == 7
    (paragraph,) = exam.paragraphs
    assert paragraph.paragraph_id == 1
    assert exam.questions[0].paragraph_id == paragraph.paragraph_id
    assert exam.questions[1].paragraph_id == paragraph.paragraph_id


async def test_overlapping_batches_dedupe_paragraph_on_shared_page() -> None:
    exam = [ExamMarker(name="Test 1", exam_id="test1", rel_start_page=1)]
    part = [PartMarker(part_id=7, rel_start_page=1)]
    paragraph = ExtractedParagraph(
        paragraph="Shared passage.", rel_page=10, related_question_ids=[]
    )
    paragraph_on_next_batch = paragraph.model_copy(update={"rel_page": 1})

    batch0 = _batch(0, 1, 10)
    batch1 = _batch(1, 10, 19)
    batch_results = [
        _batch_result(batch0, exams=exam, parts=part, paragraphs=[paragraph]),
        _batch_result(batch1, paragraphs=[paragraph_on_next_batch]),
    ]

    result = await AggregateNode()(_state(batch_results, total_pages=19))

    (aggregated_exam,) = result["exams"]
    assert len(aggregated_exam.paragraphs) == 1


async def test_parts_and_content_assigned_to_nearest_preceding_exam() -> None:
    exams = [
        ExamMarker(name="Test 1", exam_id="test1", rel_start_page=1),
        ExamMarker(name="Test 2", exam_id="test2", rel_start_page=6),
    ]
    parts = [
        PartMarker(part_id=7, rel_start_page=1),
        PartMarker(part_id=7, rel_start_page=6),
    ]
    batch = _batch(0, 1, 10)
    batch_result = _batch_result(
        batch,
        exams=exams,
        parts=parts,
        questions=[
            ExtractedQuestion(question_id=1, question="Q in test1", options={}, rel_page=2),
            ExtractedQuestion(question_id=1, question="Q in test2", options={}, rel_page=7),
        ],
    )

    result = await AggregateNode()(_state([batch_result]))

    by_exam = {exam.exam_id: exam for exam in result["exams"]}
    assert by_exam["test1"].questions[0].question == "Q in test1"
    assert by_exam["test2"].questions[0].question == "Q in test2"


async def test_content_before_any_exam_marker_is_dropped() -> None:
    batch = _batch(0, 1, 10)
    batch_result = _batch_result(
        batch,
        exams=[ExamMarker(name="Test 1", exam_id="test1", rel_start_page=5)],
        parts=[PartMarker(part_id=7, rel_start_page=5)],
        questions=[
            ExtractedQuestion(question_id=1, question="Before exam starts", options={}, rel_page=1)
        ],
    )

    result = await AggregateNode()(_state([batch_result]))

    (exam,) = result["exams"]
    assert exam.questions == []


async def test_duplicate_question_across_batches_keeps_longer_text() -> None:
    exam = [ExamMarker(name="Test 1", exam_id="test1", rel_start_page=1)]
    part = [PartMarker(part_id=7, rel_start_page=1)]
    batch0 = _batch(0, 1, 10)
    batch1 = _batch(1, 10, 19)
    batch_results = [
        _batch_result(
            batch0,
            exams=exam,
            parts=part,
            questions=[
                ExtractedQuestion(question_id=1, question="Truncated q", options={}, rel_page=10)
            ],
        ),
        _batch_result(
            batch1,
            questions=[
                ExtractedQuestion(
                    question_id=1, question="Full untruncated question text", options={}, rel_page=1
                )
            ],
        ),
    ]

    result = await AggregateNode()(_state(batch_results, total_pages=19))

    (exam_out,) = result["exams"]
    (question,) = exam_out.questions
    assert question.question == "Full untruncated question text"

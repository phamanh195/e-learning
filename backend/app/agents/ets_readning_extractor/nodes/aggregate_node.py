from app.agents.ets_readning_extractor.schemas import (
    AggregatedExam,
    AggregatedExamMeta,
    AggregatedParagraph,
    AggregatedPartMeta,
    AggregatedQuestion,
    BookMetadata,
)
from app.agents.ets_readning_extractor.state import BatchResult, ExtractorState
from app.shared.agents.base_node import BaseNode


class AggregateNode(BaseNode[ExtractorState]):
    """Resolve batch-relative extraction results into absolute-page exam/part groupings, join
    answers, and link paragraphs to questions — pure code, no LLM calls."""

    async def __call__(self, state: ExtractorState) -> dict:
        batch_results = state["batch_results"]

        exams_sorted, parts_sorted, answers = self._resolve_metadata(batch_results)
        exams = self._group_content(batch_results, exams_sorted, parts_sorted, answers)

        metadata = BookMetadata(
            book=state["book_name"],
            slug=state["book_slug"],
            source_pdf=state["pdf_path"].name,
            total_pages=state["total_pages"],
            exams=exams_sorted,
            parts=parts_sorted,
        )
        return {"metadata": metadata, "exams": exams}

    def _resolve_metadata(
        self, batch_results: list[BatchResult]
    ) -> tuple[list[AggregatedExamMeta], list[AggregatedPartMeta], dict[str, dict[str, str]]]:
        exams_by_key: dict[tuple[str, int], AggregatedExamMeta] = {}
        parts_by_key: dict[tuple[int, int], AggregatedPartMeta] = {}
        answers: dict[str, dict[str, str]] = {}

        for br in batch_results:
            batch, extraction = br["batch"], br["extraction"]
            offset = batch["abs_start_page"]

            for exam in extraction.metadata.exams:
                page = offset + exam.rel_start_page - 1
                exams_by_key[(exam.exam_id, page)] = AggregatedExamMeta(
                    exam_id=exam.exam_id, name=exam.name, page=page
                )
            for part in extraction.metadata.parts:
                page = offset + part.rel_start_page - 1
                parts_by_key[(part.part_id, page)] = AggregatedPartMeta(
                    part_id=part.part_id, page=page, exam_id=""
                )
            for answer_key in extraction.answers:
                answers.setdefault(answer_key.exam_id, {}).update(answer_key.answers)

        exams_sorted = sorted(exams_by_key.values(), key=lambda e: e.page)
        parts_sorted = sorted(parts_by_key.values(), key=lambda p: p.page)

        for part in parts_sorted:
            exam_id = self._exam_id_for_page(exams_sorted, part.page)
            if exam_id is not None:
                part.exam_id = exam_id
        parts_sorted = [p for p in parts_sorted if p.exam_id]

        return exams_sorted, parts_sorted, answers

    @staticmethod
    def _exam_id_for_page(exams_sorted: list[AggregatedExamMeta], page: int) -> str | None:
        current: str | None = None
        for exam in exams_sorted:
            if exam.page <= page:
                current = exam.exam_id
            else:
                break
        return current

    @staticmethod
    def _part_id_for_page(
        parts_sorted: list[AggregatedPartMeta], page: int, exam_id: str
    ) -> int | None:
        current: int | None = None
        for part in parts_sorted:
            if part.exam_id != exam_id:
                continue
            if part.page <= page:
                current = part.part_id
            else:
                break
        return current

    def _group_content(
        self,
        batch_results: list[BatchResult],
        exams_sorted: list[AggregatedExamMeta],
        parts_sorted: list[AggregatedPartMeta],
        answers: dict[str, dict[str, str]],
    ) -> list[AggregatedExam]:
        questions_by_exam: dict[str, list[AggregatedQuestion]] = {
            e.exam_id: [] for e in exams_sorted
        }
        paragraphs_by_exam: dict[str, list[AggregatedParagraph]] = {
            e.exam_id: [] for e in exams_sorted
        }
        paragraph_counter: dict[tuple[str, int], int] = {}
        question_to_paragraph: dict[tuple[str, int], int] = {}

        seen_questions: dict[tuple[str, int], AggregatedQuestion] = {}
        seen_paragraphs: set[tuple[str, int, str]] = set()

        for br in batch_results:
            batch, extraction = br["batch"], br["extraction"]
            offset = batch["abs_start_page"]

            for paragraph in extraction.paragraphs:
                page = offset + paragraph.rel_page - 1
                exam_id = self._exam_id_for_page(exams_sorted, page)
                if exam_id is None:
                    continue
                part_id = self._part_id_for_page(parts_sorted, page, exam_id)
                if part_id is None:
                    continue
                dedup_key = (exam_id, page, paragraph.paragraph)
                if dedup_key in seen_paragraphs:
                    continue
                seen_paragraphs.add(dedup_key)

                counter_key = (exam_id, part_id)
                paragraph_counter[counter_key] = paragraph_counter.get(counter_key, 0) + 1
                paragraph_id = paragraph_counter[counter_key]

                paragraphs_by_exam[exam_id].append(
                    AggregatedParagraph(
                        paragraph_id=paragraph_id,
                        paragraph=paragraph.paragraph,
                        related_question_ids=paragraph.related_question_ids,
                        part_id=part_id,
                    )
                )
                for qid in paragraph.related_question_ids:
                    question_to_paragraph[(exam_id, qid)] = paragraph_id

            for question in extraction.questions:
                page = offset + question.rel_page - 1
                exam_id = self._exam_id_for_page(exams_sorted, page)
                if exam_id is None:
                    continue
                part_id = self._part_id_for_page(parts_sorted, page, exam_id)
                if part_id is None:
                    continue

                key = (exam_id, question.question_id)
                candidate = AggregatedQuestion(
                    question_id=question.question_id,
                    question=question.question,
                    options=question.options,
                    answer=answers.get(exam_id, {}).get(str(question.question_id)),
                    part_id=part_id,
                    paragraph_id=None,
                    page=page,
                )
                existing = seen_questions.get(key)
                if existing is None or len(candidate.question) > len(existing.question):
                    seen_questions[key] = candidate

        for (exam_id, qid), question in seen_questions.items():
            question.paragraph_id = question_to_paragraph.get((exam_id, qid))
            questions_by_exam[exam_id].append(question)

        return [
            AggregatedExam(
                exam_id=exam.exam_id,
                name=exam.name,
                questions=sorted(questions_by_exam[exam.exam_id], key=lambda q: q.question_id),
                paragraphs=sorted(paragraphs_by_exam[exam.exam_id], key=lambda p: p.paragraph_id),
            )
            for exam in exams_sorted
        ]

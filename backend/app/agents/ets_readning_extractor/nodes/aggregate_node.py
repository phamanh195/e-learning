import re
import statistics
from collections.abc import Iterable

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

_QUESTION_RANGE_RE = re.compile(r"Questions?\s+(\d+)\s*[-–—]\s*(\d+)", re.IGNORECASE)


class AggregateNode(BaseNode[ExtractorState]):
    """Resolve batch-relative extraction results into absolute-page exam/part groupings, join
    answers, and link paragraphs to questions — pure code, no LLM calls."""

    async def __call__(self, state: ExtractorState) -> dict:
        batch_results = state["batch_results"]

        exams_sorted, answers = self._resolve_metadata(batch_results)
        answers = self._merge_seed_answers(state.get("seed_answers"), answers)
        exams = self._group_content(batch_results, exams_sorted, answers)
        exams_sorted, exams, answers = self._merge_empty_exams(exams_sorted, exams, answers)

        metadata = BookMetadata(
            book=state["book_name"],
            slug=state["book_slug"],
            source_pdf=state["pdf_path"].name,
            total_pages=state["total_pages"],
            exams=exams_sorted,
            answers=answers,
        )
        return {"metadata": metadata, "exams": exams}

    def _resolve_metadata(
        self, batch_results: list[BatchResult]
    ) -> tuple[list[AggregatedExamMeta], dict[str, dict[str, str]]]:
        exam_occurrences: dict[str, list[AggregatedExamMeta]] = {}
        part_occurrences: set[tuple[int, int]] = set()
        answers: dict[str, dict[str, str]] = {}

        for br in batch_results:
            batch, extraction = br["batch"], br["extraction"]
            offset = batch["abs_start_page"]

            for exam in extraction.metadata.exams:
                page = offset + exam.rel_start_page - 1
                exam_occurrences.setdefault(exam.exam_id, []).append(
                    AggregatedExamMeta(exam_id=exam.exam_id, name=exam.name, page=page)
                )
            for part in extraction.metadata.parts:
                page = offset + part.rel_start_page - 1
                part_occurrences.add((part.part_id, page))
            for answer_key in extraction.answers:
                answers.setdefault(answer_key.exam_id, {}).update(answer_key.answers)

        exam_occurrences, id_remap = self._merge_fuzzy_exam_ids(exam_occurrences)
        if id_remap:
            remapped_answers: dict[str, dict[str, str]] = {}
            for raw_id, exam_answers in answers.items():
                remapped_answers.setdefault(id_remap.get(raw_id, raw_id), {}).update(exam_answers)
            answers = remapped_answers

        exams_sorted = sorted(
            (
                self._dedupe_exam(occurrences, exam_id)
                for exam_id, occurrences in exam_occurrences.items()
            ),
            key=lambda e: e.page,
        )

        parts_by_exam: dict[str, list[tuple[int, int]]] = {}
        for part_id, page in part_occurrences:
            exam_id = self._exam_id_for_page(exams_sorted, page)
            if exam_id is not None:
                parts_by_exam.setdefault(exam_id, []).append((part_id, page))

        for exam in exams_sorted:
            exam.parts = self._dedupe_parts(parts_by_exam.get(exam.exam_id, []))

        return exams_sorted, answers

    @staticmethod
    def _merge_seed_answers(
        seed: dict[str, dict[str, str]] | None, answers: dict[str, dict[str, str]]
    ) -> dict[str, dict[str, str]]:
        """Fold in answers already known from a prior extraction run (partial-resume mode,
        where this run's batches don't cover the answer-key pages at all) — this run's
        freshly-extracted answers win on conflict, since a re-extraction is presumed more
        accurate than what was seeded."""
        if not seed:
            return answers
        merged = {exam_id: dict(exam_answers) for exam_id, exam_answers in seed.items()}
        for exam_id, exam_answers in answers.items():
            merged.setdefault(exam_id, {}).update(exam_answers)
        return merged

    @staticmethod
    def _dedupe_exam(occurrences: list[AggregatedExamMeta], exam_id: str) -> AggregatedExamMeta:
        """A multi-page exam is re-detected once per batch it spans, each report claiming a
        different start page. Collapse those into one entry: the most common name (mode, to
        shrug off an occasional OCR misread) at the earliest reported page (min, since later
        occurrences are the exam continuing, not restarting)."""
        name = statistics.mode(o.name for o in occurrences)
        page = min(o.page for o in occurrences)
        return AggregatedExamMeta(exam_id=exam_id, name=name, page=page)

    @staticmethod
    def _dedupe_parts(parts: Iterable[tuple[int, int]]) -> list[AggregatedPartMeta]:
        """A part spanning multiple batches is re-detected once per batch it spans, each report
        claiming a different start page — same failure mode as multi-page exams. Collapse by
        part_id, keeping the earliest reported page as the true start."""
        occurrences: dict[int, list[int]] = {}
        for part_id, page in parts:
            occurrences.setdefault(part_id, []).append(page)

        deduped = [
            AggregatedPartMeta(part_id=part_id, page=min(pages))
            for part_id, pages in occurrences.items()
        ]
        return sorted(deduped, key=lambda p: p.page)

    @staticmethod
    def _canonical_exam_key(exam_id: str) -> str:
        match = re.search(r"(\d+)$", exam_id)
        return str(int(match.group(1))) if match else exam_id

    def _merge_fuzzy_exam_ids(
        self, exam_occurrences: dict[str, list[AggregatedExamMeta]]
    ) -> tuple[dict[str, list[AggregatedExamMeta]], dict[str, str]]:
        """Safety net for when different batches still slug the same exam differently despite
        the normalized-id prompt instruction (e.g. a stray "test_01" vs "test_1"). Group ids by
        their trailing number — ids with no trailing number are left untouched so unrelated,
        non-numeric exams never get merged by accident."""
        groups: dict[str, list[str]] = {}
        for exam_id in exam_occurrences:
            groups.setdefault(self._canonical_exam_key(exam_id), []).append(exam_id)

        merged: dict[str, list[AggregatedExamMeta]] = {}
        id_remap: dict[str, str] = {}
        for ids in groups.values():
            if len(ids) == 1:
                merged[ids[0]] = exam_occurrences[ids[0]]
                continue
            combined = [o for exam_id in ids for o in exam_occurrences[exam_id]]
            survivor = statistics.mode(o.exam_id for o in combined)
            merged.setdefault(survivor, []).extend(combined)
            for exam_id in ids:
                id_remap[exam_id] = survivor

        return merged, id_remap

    @staticmethod
    def _merge_empty_exams(
        exams_sorted: list[AggregatedExamMeta],
        exams: list[AggregatedExam],
        answers: dict[str, dict[str, str]],
    ) -> tuple[list[AggregatedExamMeta], list[AggregatedExam], dict[str, dict[str, str]]]:
        """A stray title-page detection (e.g. a book cover misread as its own exam boundary)
        gets no questions or paragraphs before the next real exam starts. Fold it into its
        neighbor — preferring the next exam, falling back to the previous one if it's last —
        keeping the neighbor's earliest page as the merged start, and carrying over its parts
        and answers."""
        if len(exams_sorted) <= 1:
            return exams_sorted, exams, answers

        merged_meta: list[AggregatedExamMeta] = []
        merged_exams: list[AggregatedExam] = []
        exam_id_remap: dict[str, str] = {}

        n = len(exams_sorted)
        for i, (meta, content) in enumerate(zip(exams_sorted, exams, strict=True)):
            is_empty = not content.questions and not content.paragraphs
            if is_empty and i + 1 < n:
                next_meta = exams_sorted[i + 1]
                next_meta.page = min(meta.page, next_meta.page)
                next_meta.parts = sorted(next_meta.parts + meta.parts, key=lambda p: p.page)
                exam_id_remap[meta.exam_id] = next_meta.exam_id
                continue
            if is_empty and i + 1 >= n and merged_meta:
                prev_meta = merged_meta[-1]
                prev_meta.parts = sorted(prev_meta.parts + meta.parts, key=lambda p: p.page)
                exam_id_remap[meta.exam_id] = prev_meta.exam_id
                continue
            merged_meta.append(meta)
            merged_exams.append(content)

        if not merged_meta:
            return exams_sorted, exams, answers

        if exam_id_remap:
            merged_answers: dict[str, dict[str, str]] = {}
            for exam_id, exam_answers in answers.items():
                merged_answers.setdefault(exam_id_remap.get(exam_id, exam_id), {}).update(
                    exam_answers
                )
            answers = merged_answers

        return merged_meta, merged_exams, answers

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
    def _part_id_for_page(parts_sorted: list[AggregatedPartMeta], page: int) -> int | None:
        current: int | None = None
        for part in parts_sorted:
            if part.page <= page:
                current = part.part_id
            else:
                break
        return current

    @staticmethod
    def _question_ids_from_text(text: str) -> list[int] | None:
        """Passages are often headed with "Questions <start>-<end>" directly above the text;
        that heading is a more reliable source of the related question range than whatever the
        model reported separately, so prefer it when present."""
        match = _QUESTION_RANGE_RE.search(text)
        if not match:
            return None
        start, end = int(match.group(1)), int(match.group(2))
        if start > end:
            return None
        return list(range(start, end + 1))

    @staticmethod
    def _merge_subset_paragraphs(
        paragraphs: list[AggregatedParagraph],
    ) -> list[AggregatedParagraph]:
        """A passage's sub-sections (e.g. a second email in a chain) are sometimes reported as
        their own paragraph whose related questions are a subset of the section right before
        it. Fold those into the preceding paragraph instead of keeping them separate."""
        merged: list[AggregatedParagraph] = []
        for paragraph in paragraphs:
            prev = merged[-1] if merged else None
            if (
                prev is not None
                and paragraph.related_question_ids
                and set(paragraph.related_question_ids) <= set(prev.related_question_ids)
            ):
                prev.paragraph = f"{prev.paragraph}\n---\n{paragraph.paragraph}"
                continue
            merged.append(paragraph)
        return merged

    def _group_content(
        self,
        batch_results: list[BatchResult],
        exams_sorted: list[AggregatedExamMeta],
        answers: dict[str, dict[str, str]],
    ) -> list[AggregatedExam]:
        questions_by_exam: dict[str, list[AggregatedQuestion]] = {
            e.exam_id: [] for e in exams_sorted
        }
        paragraphs_by_exam: dict[str, list[AggregatedParagraph]] = {
            e.exam_id: [] for e in exams_sorted
        }
        parts_by_exam = {e.exam_id: e.parts for e in exams_sorted}
        question_to_paragraph: dict[tuple[str, int], int] = {}

        seen_questions: dict[tuple[str, int], AggregatedQuestion] = {}
        seen_paragraphs: set[tuple[str, int, str]] = set()
        paragraphs_by_group: dict[str, list[AggregatedParagraph]] = {}

        for br in batch_results:
            batch, extraction = br["batch"], br["extraction"]
            offset = batch["abs_start_page"]

            for paragraph in extraction.paragraphs:
                page = offset + paragraph.rel_page - 1
                exam_id = self._exam_id_for_page(exams_sorted, page)
                if exam_id is None:
                    continue
                part_id = self._part_id_for_page(parts_by_exam[exam_id], page)
                if part_id is None:
                    continue
                dedup_key = (exam_id, page, paragraph.paragraph)
                if dedup_key in seen_paragraphs:
                    continue
                seen_paragraphs.add(dedup_key)

                related_question_ids = (
                    self._question_ids_from_text(paragraph.paragraph)
                    or paragraph.related_question_ids
                )
                paragraphs_by_group.setdefault(exam_id, []).append(
                    AggregatedParagraph(
                        paragraph_id=0,
                        paragraph=paragraph.paragraph,
                        related_question_ids=related_question_ids,
                        part_id=part_id,
                        page=page,
                    )
                )

            for question in extraction.questions:
                page = offset + question.rel_page - 1
                exam_id = self._exam_id_for_page(exams_sorted, page)
                if exam_id is None:
                    continue
                part_id = self._part_id_for_page(parts_by_exam[exam_id], page)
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

        for exam_id, group in paragraphs_by_group.items():
            ordered = self._merge_subset_paragraphs(sorted(group, key=lambda p: p.page))
            for paragraph_id, paragraph in enumerate(ordered, start=1):
                paragraph.paragraph_id = paragraph_id
                paragraphs_by_exam[exam_id].append(paragraph)
                for qid in paragraph.related_question_ids:
                    question_to_paragraph[(exam_id, qid)] = paragraph_id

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

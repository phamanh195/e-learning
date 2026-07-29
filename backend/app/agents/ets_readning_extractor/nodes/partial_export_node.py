from app.agents.ets_readning_extractor.schemas import AggregatedExam, BookMetadata
from app.agents.ets_readning_extractor.state import ExtractorState
from app.shared.agents.base_node import BaseNode


class PartialExportNode(BaseNode[ExtractorState]):
    """Merge this run's freshly (re-)extracted exams into the book's previously persisted
    metadata/exams — overriding an exam already on disk when its exam_id matches, appending it
    otherwise — instead of overwriting the whole book's history the way a from-scratch
    ExportNode would."""

    async def __call__(self, state: ExtractorState) -> dict:
        output_dir = state["output_dir"]
        merged_metadata = self._merge_metadata(state["existing_metadata"], state["metadata"])
        merged_exams = self._merge_exams(state["existing_exams"], state["exams"])

        (output_dir / "metadata.json").write_text(
            merged_metadata.model_dump_json(indent=2), encoding="utf-8"
        )

        exams_dir = output_dir / "exams"
        exams_dir.mkdir(exist_ok=True)
        for exam in state["exams"]:
            (exams_dir / f"{exam.exam_id}.json").write_text(
                exam.model_dump_json(indent=2), encoding="utf-8"
            )

        return {"metadata": merged_metadata, "exams": merged_exams}

    @staticmethod
    def _merge_metadata(existing: BookMetadata, delta: BookMetadata) -> BookMetadata:
        exams_by_id = {exam.exam_id: exam for exam in existing.exams}
        for exam in delta.exams:
            exams_by_id[exam.exam_id] = exam

        answers = {
            exam_id: dict(exam_answers) for exam_id, exam_answers in existing.answers.items()
        }
        for exam_id, exam_answers in delta.answers.items():
            answers.setdefault(exam_id, {}).update(exam_answers)

        return existing.model_copy(
            update={
                "exams": sorted(exams_by_id.values(), key=lambda e: e.page),
                "answers": answers,
            }
        )

    @staticmethod
    def _merge_exams(
        existing: list[AggregatedExam], delta: list[AggregatedExam]
    ) -> list[AggregatedExam]:
        exams_by_id = {exam.exam_id: exam for exam in existing}
        for exam in delta:
            exams_by_id[exam.exam_id] = exam
        return list(exams_by_id.values())

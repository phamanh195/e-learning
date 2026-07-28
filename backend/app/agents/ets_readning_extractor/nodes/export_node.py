from app.agents.ets_readning_extractor.state import ExtractorState
from app.shared.agents.base_node import BaseNode


class ExportNode(BaseNode[ExtractorState]):
    """Write the aggregated metadata and per-exam JSON to disk under the book's output dir."""

    async def __call__(self, state: ExtractorState) -> dict:
        output_dir = state["output_dir"]

        (output_dir / "metadata.json").write_text(
            state["metadata"].model_dump_json(indent=2), encoding="utf-8"
        )

        exams_dir = output_dir / "exams"
        exams_dir.mkdir(exist_ok=True)
        for exam in state["exams"]:
            (exams_dir / f"{exam.exam_id}.json").write_text(
                exam.model_dump_json(indent=2), encoding="utf-8"
            )

        return {}

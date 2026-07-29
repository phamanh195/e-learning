import asyncio
from pathlib import Path

from app.agents.ets_readning_extractor.schemas import AggregatedExam, BookMetadata
from app.agents.ets_readning_extractor.state import ExtractorState
from app.shared.agents.base_node import BaseNode


class PartialInitNode(BaseNode[ExtractorState]):
    """Resume an incomplete extraction for an existing `book_slug`: load the metadata/exams a
    prior run already persisted, and resolve the paths that prior run's Init step already
    produced — without touching the source PDF or re-rasterizing pages."""

    async def __call__(self, state: ExtractorState) -> dict:
        return await asyncio.to_thread(
            self._init, state["resources_dir"], state["book_slug"]
        )

    def _init(self, resources_dir: Path, book_slug: str) -> dict:
        output_dir = resources_dir / book_slug
        if not output_dir.is_dir():
            raise FileNotFoundError(f"book_slug {book_slug!r} not found under {resources_dir}")

        metadata_path = output_dir / "metadata.json"
        existing_metadata = BookMetadata.model_validate_json(
            metadata_path.read_text(encoding="utf-8")
        )

        exams_dir = output_dir / "exams"
        existing_exams = [
            AggregatedExam.model_validate_json(path.read_text(encoding="utf-8"))
            for path in sorted(exams_dir.glob("*.json"))
        ]

        pdf_path = output_dir / existing_metadata.source_pdf

        return {
            "book_name": existing_metadata.book,
            "book_slug": book_slug,
            "output_dir": output_dir,
            "pdf_path": pdf_path,
            "images_dir": output_dir / "images",
            "total_pages": existing_metadata.total_pages,
            "existing_metadata": existing_metadata,
            "existing_exams": existing_exams,
            "seed_answers": existing_metadata.answers,
        }

from pathlib import Path
from typing import NotRequired, TypedDict

from app.agents.ets_readning_extractor.schemas import AggregatedExam, BatchExtraction, BookMetadata

BATCH_SIZE = 10
BATCH_OVERLAP = 1
# Fallback only — the production model name is resolved from `settings.extract_model` and
# dependency-injected by the agent classes in `agent.py` when they construct default nodes.
EXTRACT_MODEL = "gemini-2.5-flash"
MAX_CONCURRENT_BATCHES = 10
EXTRACT_RPM_LIMIT = None
ANSWER_TAIL_PAGES = 5


class Batch(TypedDict):
    index: int
    abs_start_page: int
    abs_end_page: int
    kind: NotRequired[str]  # "content" (default) | "answers_only"


class BatchResult(TypedDict):
    batch: Batch
    extraction: BatchExtraction


class ExtractorState(TypedDict, total=False):
    pdf_path: Path
    book_name: str
    resources_dir: Path
    book_slug: str
    output_dir: Path
    images_dir: Path
    total_pages: int
    batches: list[Batch]
    batch_results: list[BatchResult]
    metadata: BookMetadata
    exams: list[AggregatedExam]

    # --- Partial-extraction only ---
    extract_start_page: int
    extract_end_page: int
    seed_answers: dict[str, dict[str, str]]
    existing_metadata: BookMetadata
    existing_exams: list[AggregatedExam]

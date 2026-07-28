from pathlib import Path
from typing import TypedDict

from app.agents.ets_readning_extractor.schemas import AggregatedExam, BatchExtraction, BookMetadata

BATCH_SIZE = 32
BATCH_OVERLAP = 2
EXTRACT_MODEL = "gemini-2.5-flash"
MAX_CONCURRENT_BATCHES = 10
GEMINI_RPM_LIMIT = 5


class Batch(TypedDict):
    index: int
    abs_start_page: int
    abs_end_page: int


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

from pathlib import Path

from openai import AsyncOpenAI

from app.agents.ets_readning_extractor.nodes import (
    AggregateNode,
    ExportNode,
    ExtractNode,
    InitNode,
    PartialExportNode,
    PartialExtractNode,
    PartialInitNode,
)
from app.agents.ets_readning_extractor.state import ExtractorState
from app.agents.ets_readning_extractor.utils import get_extract_client
from app.core.config import settings
from app.shared.agents.base_agent import BaseAgent
from app.shared.agents.base_node import BaseNode


class ETSReadingExtractionAgent(BaseAgent[ExtractorState]):
    """ETS reading extractor: init -> extract -> aggregate -> export.

    Each step's dependencies are injectable via the constructor, defaulting to the production
    implementation — pass an alternate node (e.g. a fake `ExtractNode` with a stub
    `extraction_agent_factory`) to swap Gemini/poppler out in tests without touching graph
    wiring.
    """

    state_type = ExtractorState

    def __init__(
        self,
        init_node: BaseNode[ExtractorState] | None = None,
        extract_node: BaseNode[ExtractorState] | None = None,
        aggregate_node: BaseNode[ExtractorState] | None = None,
        export_node: BaseNode[ExtractorState] | None = None,
        client: AsyncOpenAI | None = None,
        rpm_limit: int | None = None,
    ) -> None:
        self._init_node = init_node or InitNode()
        self._extract_node = extract_node or ExtractNode(
            client=client or get_extract_client(),
            model_name=settings.extract_model,
            rpm_limit=rpm_limit,
        )
        self._aggregate_node = aggregate_node or AggregateNode()
        self._export_node = export_node or ExportNode()

    def _nodes(self) -> dict[str, BaseNode[ExtractorState]]:
        return {
            "init": self._init_node,
            "extract": self._extract_node,
            "aggregate": self._aggregate_node,
            "export": self._export_node,
        }


async def run(
    pdf_path: Path,
    book_name: str,
    resources_dir: Path,
    rpm_limit: int | None = None,
) -> ExtractorState:
    """Run the ETS reading extractor pipeline with default dependencies."""
    return await ETSReadingExtractionAgent(rpm_limit=rpm_limit).run(
        {"pdf_path": pdf_path, "book_name": book_name, "resources_dir": resources_dir}
    )


class ETSReadingPartialExtractionAgent(BaseAgent[ExtractorState]):
    """Partial extraction of a *new* source PDF: init -> extract (selected page range plus a
    trailing answers-only slice) -> aggregate -> export. Init is unchanged from the full-book
    pipeline (still rasterizes every page); Aggregate/Export are unchanged too, since this run
    produces the book's first (partial) extraction result — nothing to merge with yet.
    """

    state_type = ExtractorState

    def __init__(
        self,
        init_node: BaseNode[ExtractorState] | None = None,
        extract_node: BaseNode[ExtractorState] | None = None,
        aggregate_node: BaseNode[ExtractorState] | None = None,
        export_node: BaseNode[ExtractorState] | None = None,
        client: AsyncOpenAI | None = None,
        rpm_limit: int | None = None,
    ) -> None:
        self._init_node = init_node or InitNode()
        self._extract_node = extract_node or PartialExtractNode(
            client=client or get_extract_client(),
            model_name=settings.extract_model,
            extract_answers=True,
            rpm_limit=rpm_limit,
        )
        self._aggregate_node = aggregate_node or AggregateNode()
        self._export_node = export_node or ExportNode()

    def _nodes(self) -> dict[str, BaseNode[ExtractorState]]:
        return {
            "init": self._init_node,
            "extract": self._extract_node,
            "aggregate": self._aggregate_node,
            "export": self._export_node,
        }


async def run_partial(
    pdf_path: Path,
    book_name: str,
    resources_dir: Path,
    extract_start_page: int,
    extract_end_page: int,
    rpm_limit: int | None = None,
) -> ExtractorState:
    """Run a partial extraction of a new source PDF: only `extract_start_page..extract_end_page`
    plus a trailing answers-only slice are extracted."""
    return await ETSReadingPartialExtractionAgent(rpm_limit=rpm_limit).run(
        {
            "pdf_path": pdf_path,
            "book_name": book_name,
            "resources_dir": resources_dir,
            "extract_start_page": extract_start_page,
            "extract_end_page": extract_end_page,
        }
    )


class ETSReadingResumeExtractionAgent(BaseAgent[ExtractorState]):
    """Resume an incomplete extraction for an existing `book_slug`: partial_init (load
    previously persisted metadata/exams instead of touching the source PDF) -> extract
    (selected page range only — answers were already extracted in the prior run) -> aggregate
    (seeded with those previously known answers) -> export (merge into and override the
    existing metadata/exams on disk).
    """

    state_type = ExtractorState

    def __init__(
        self,
        partial_init_node: BaseNode[ExtractorState] | None = None,
        extract_node: BaseNode[ExtractorState] | None = None,
        aggregate_node: BaseNode[ExtractorState] | None = None,
        export_node: BaseNode[ExtractorState] | None = None,
        client: AsyncOpenAI | None = None,
        rpm_limit: int | None = None,
    ) -> None:
        self._partial_init_node = partial_init_node or PartialInitNode()
        self._extract_node = extract_node or PartialExtractNode(
            client=client or get_extract_client(),
            model_name=settings.extract_model,
            extract_answers=False,
            rpm_limit=rpm_limit,
        )
        self._aggregate_node = aggregate_node or AggregateNode()
        self._export_node = export_node or PartialExportNode()

    def _nodes(self) -> dict[str, BaseNode[ExtractorState]]:
        return {
            "partial_init": self._partial_init_node,
            "extract": self._extract_node,
            "aggregate": self._aggregate_node,
            "export": self._export_node,
        }


async def run_resume(
    book_slug: str,
    resources_dir: Path,
    extract_start_page: int,
    extract_end_page: int,
    rpm_limit: int | None = None,
) -> ExtractorState:
    """Resume an incomplete extraction for an existing `book_slug`, (re-)extracting only
    `extract_start_page..extract_end_page` and merging the result into what's already persisted
    under `resources/<book_slug>/`."""
    return await ETSReadingResumeExtractionAgent(rpm_limit=rpm_limit).run(
        {
            "resources_dir": resources_dir,
            "book_slug": book_slug,
            "extract_start_page": extract_start_page,
            "extract_end_page": extract_end_page,
        }
    )

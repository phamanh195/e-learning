import asyncio
import logging
from collections.abc import Callable
from pathlib import Path

from openai import AsyncOpenAI
from pydantic_ai import Agent, BinaryContent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from app.agents.ets_readning_extractor.prompts import EXTRACT_BATCH_INSTRUCTIONS
from app.agents.ets_readning_extractor.schemas import BatchExtraction
from app.agents.ets_readning_extractor.state import (
    BATCH_OVERLAP,
    BATCH_SIZE,
    EXTRACT_MODEL,
    EXTRACT_RPM_LIMIT,
    MAX_CONCURRENT_BATCHES,
    Batch,
    BatchResult,
    ExtractorState,
)
from app.agents.ets_readning_extractor.utils import RateLimiter, get_extract_client, page_image_path
from app.shared.agents.base_node import BaseNode

logger = logging.getLogger(__name__)


class ExtractNode(BaseNode[ExtractorState]):
    """Read each batch's page images and extract structured content from them via an LLM, in
    parallel across batches, capped at `max_concurrent_batches` in-flight requests at a time."""

    def __init__(
        self,
        client: AsyncOpenAI | None = None,
        model_name: str = EXTRACT_MODEL,
        batch_size: int = BATCH_SIZE,
        overlap: int = BATCH_OVERLAP,
        extract_instructions: str = EXTRACT_BATCH_INSTRUCTIONS,
        extraction_agent_factory: Callable[[Batch], Agent] | None = None,
        max_concurrent_batches: int = MAX_CONCURRENT_BATCHES,
        rpm_limit: int | None = EXTRACT_RPM_LIMIT,
    ) -> None:
        # `client` is dependency-injected by the owning agent (see `agent.py`), which resolves
        # it from `settings.extract_provider`/`extract_model` once at agent construction time.
        # Falls back to resolving it here too, so the node stays usable standalone (e.g. tests,
        # ad-hoc scripts) without going through an agent.
        self._client = client
        self._model_name = model_name
        self._batch_size = batch_size
        self._overlap = overlap
        self._extract_instructions = extract_instructions
        self._extraction_agent_factory = (
            extraction_agent_factory or self._default_extraction_agent_factory
        )
        self._semaphore = asyncio.Semaphore(max_concurrent_batches)
        self._rate_limiter = RateLimiter(rpm_limit)
        self._completed_batches = 0

    def _default_extraction_agent_factory(self, batch: Batch) -> Agent:
        model = OpenAIChatModel(
            self._model_name,
            provider=OpenAIProvider(openai_client=self._client or get_extract_client()),
        )
        return Agent(
            model=model,
            output_type=BatchExtraction,
            instructions=self._extract_instructions,
        )

    def _build_batches_over_range(self, start_page: int, end_page: int) -> list[Batch]:
        batches: list[Batch] = []
        start = start_page
        index = 0
        while start <= end_page:
            end = min(start + self._batch_size - 1, end_page)
            batches.append({"index": index, "abs_start_page": start, "abs_end_page": end})
            if end == end_page:
                break
            start = end - self._overlap + 1
            index += 1
        return batches

    def _build_batches(self, total_pages: int) -> list[Batch]:
        return self._build_batches_over_range(1, total_pages)

    def _factory_for(self, batch: Batch) -> Callable[[Batch], Agent]:
        return self._extraction_agent_factory

    async def _extract_batch(
        self, images_dir: Path, batch: Batch, total_batches: int
    ) -> BatchResult:
        async with self._semaphore:
            logger.info(
                "Extracting batch %d (pages %d-%d)",
                batch["index"],
                batch["abs_start_page"],
                batch["abs_end_page"],
            )
            contents: list[BinaryContent] = [
                BinaryContent(
                    data=await asyncio.to_thread(
                        page_image_path(images_dir, page_num).read_bytes
                    ),
                    media_type="image/jpeg",
                )
                for page_num in range(batch["abs_start_page"], batch["abs_end_page"] + 1)
            ]
            await self._rate_limiter.acquire()
            result = await self._factory_for(batch)(batch).run(contents)
            self._completed_batches += 1
            logger.info(
                "Extracted batch %d (pages %d-%d) — %d/%d batches done",
                batch["index"],
                batch["abs_start_page"],
                batch["abs_end_page"],
                self._completed_batches,
                total_batches,
            )
            return {"batch": batch, "extraction": result.output}

    async def __call__(self, state: ExtractorState) -> dict:
        batches = self._build_batches(state["total_pages"])
        self._completed_batches = 0
        logger.info("Starting extraction: %d batches", len(batches))
        batch_results = await asyncio.gather(
            *(self._extract_batch(state["images_dir"], b, len(batches)) for b in batches)
        )
        logger.info("Extraction complete: %d/%d batches", self._completed_batches, len(batches))
        return {"batches": batches, "batch_results": list(batch_results)}

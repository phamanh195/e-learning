import asyncio
from collections.abc import Callable

from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from app.agents.ets_readning_extractor.nodes.extract_node import ExtractNode
from app.agents.ets_readning_extractor.prompts import EXTRACT_ANSWERS_ONLY_INSTRUCTIONS
from app.agents.ets_readning_extractor.schemas import BatchExtraction
from app.agents.ets_readning_extractor.state import ANSWER_TAIL_PAGES, Batch, ExtractorState
from app.agents.ets_readning_extractor.utils import get_extract_client


class PartialExtractNode(ExtractNode):
    """Extract only `state["extract_start_page"]..extract_end_page"]` instead of the whole
    book. When `extract_answers` is set (new source, not extracted before), also extracts a
    trailing `answer_tail_pages`-page slice of the book, answers-only, so the selected range's
    questions can still be scored — skipped when the range already covers/overlaps that tail,
    or when answers were already extracted in a prior run (resuming an existing book_slug)."""

    def __init__(
        self,
        extract_answers: bool = False,
        answer_tail_pages: int = ANSWER_TAIL_PAGES,
        answer_only_instructions: str = EXTRACT_ANSWERS_ONLY_INSTRUCTIONS,
        answer_only_agent_factory: Callable[[Batch], Agent] | None = None,
        **kwargs: object,
    ) -> None:
        super().__init__(**kwargs)
        self._extract_answers = extract_answers
        self._answer_tail_pages = answer_tail_pages
        self._answer_only_instructions = answer_only_instructions
        self._answer_only_agent_factory = (
            answer_only_agent_factory or self._default_answer_only_agent_factory
        )

    def _default_answer_only_agent_factory(self, batch: Batch) -> Agent:
        model = OpenAIChatModel(
            self._model_name,
            provider=OpenAIProvider(openai_client=self._client or get_extract_client()),
        )
        return Agent(
            model=model,
            output_type=BatchExtraction,
            instructions=self._answer_only_instructions,
        )

    def _factory_for(self, batch: Batch) -> Callable[[Batch], Agent]:
        if batch.get("kind") == "answers_only":
            return self._answer_only_agent_factory
        return self._extraction_agent_factory

    def _build_partial_batches(self, state: ExtractorState) -> list[Batch]:
        batches = self._build_batches_over_range(
            state["extract_start_page"], state["extract_end_page"]
        )

        if self._extract_answers:
            total_pages = state["total_pages"]
            tail_start = max(1, total_pages - self._answer_tail_pages + 1)
            if tail_start > state["extract_end_page"]:
                tail_batches = self._build_batches_over_range(tail_start, total_pages)
                for batch in tail_batches:
                    batch["kind"] = "answers_only"
                batches.extend(tail_batches)

        for index, batch in enumerate(batches):
            batch["index"] = index
        return batches

    async def __call__(self, state: ExtractorState) -> dict:
        batches = self._build_partial_batches(state)
        self._completed_batches = 0
        batch_results = await asyncio.gather(
            *(self._extract_batch(state["images_dir"], b, len(batches)) for b in batches)
        )
        return {"batches": batches, "batch_results": list(batch_results)}

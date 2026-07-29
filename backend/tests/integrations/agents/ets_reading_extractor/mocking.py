"""Record/replay wrapper around the ETS extractor's LLM agent, so the end-to-end integration test
doesn't need a live OpenAI call on every run.

Each batch is keyed by its page range; a cached `BatchExtraction` under `mock_dir` is replayed if
present, otherwise the real agent is called once and its output is cached for next time.
"""

import json
from collections.abc import Callable
from pathlib import Path

from pydantic_ai import Agent, BinaryContent

from app.agents.ets_readning_extractor.schemas import BatchExtraction
from app.agents.ets_readning_extractor.state import Batch


class _RunResult:
    def __init__(self, output: BatchExtraction) -> None:
        self.output = output


class RecordingReplayAgent:
    """Drop-in replacement for a pydantic-ai `Agent` (only the `run` method is used by
    `ExtractNode`), backed by a JSON cassette per batch page range."""

    def __init__(
        self,
        real_agent_factory: Callable[[], Agent],
        mock_dir: Path,
        batch: Batch,
        overwrite: bool = False,
    ) -> None:
        self._real_agent_factory = real_agent_factory
        self._mock_dir = mock_dir
        self._batch = batch
        self._overwrite = overwrite

    async def run(self, contents: list[BinaryContent]) -> _RunResult:
        mock_path = self._mock_path_for(self._batch)

        if mock_path.exists() and not self._overwrite:
            data = json.loads(mock_path.read_text(encoding="utf-8"))
            return _RunResult(BatchExtraction.model_validate(data))

        result = await self._real_agent_factory().run(contents)
        mock_path.parent.mkdir(parents=True, exist_ok=True)
        mock_path.write_text(result.output.model_dump_json(indent=2), encoding="utf-8")
        return _RunResult(result.output)

    def _mock_path_for(self, batch: Batch) -> Path:
        start, end = batch["abs_start_page"], batch["abs_end_page"]
        return self._mock_dir / f"pages_{start:04d}-{end:04d}.json"

"""Record/replay wrapper around the ETS extractor's LLM agent, so the end-to-end integration test
doesn't need a live Gemini call on every run.

Each batch's page images are hashed to a cache key; a cached `BatchExtraction` under `mock_dir` is
replayed if present, otherwise the real agent is called once and its output is cached for next
time.
"""

import hashlib
import json
from collections.abc import Callable
from pathlib import Path

from pydantic_ai import Agent, BinaryContent

from app.agents.ets_readning_extractor.schemas import BatchExtraction


class _RunResult:
    def __init__(self, output: BatchExtraction) -> None:
        self.output = output


class RecordingReplayAgent:
    """Drop-in replacement for a pydantic-ai `Agent` (only the `run` method is used by
    `ExtractNode`), backed by a JSON cassette per unique set of input page images."""

    def __init__(
        self,
        real_agent_factory: Callable[[], Agent],
        mock_dir: Path,
        overwrite: bool = False,
    ) -> None:
        self._real_agent_factory = real_agent_factory
        self._mock_dir = mock_dir
        self._overwrite = overwrite

    async def run(self, contents: list[BinaryContent]) -> _RunResult:
        mock_path = self._mock_path_for(contents)

        if mock_path.exists() and not self._overwrite:
            data = json.loads(mock_path.read_text(encoding="utf-8"))
            return _RunResult(BatchExtraction.model_validate(data))

        result = await self._real_agent_factory().run(contents)
        mock_path.parent.mkdir(parents=True, exist_ok=True)
        mock_path.write_text(result.output.model_dump_json(indent=2), encoding="utf-8")
        return _RunResult(result.output)

    def _mock_path_for(self, contents: list[BinaryContent]) -> Path:
        digest = hashlib.sha256(b"".join(c.data for c in contents)).hexdigest()[:16]
        return self._mock_dir / f"{digest}.json"

"""End-to-end test for the ETS reading extractor pipeline (init -> extract -> aggregate ->
export), run against a small real sample PDF and real poppler rasterization.

LLM calls in the extract node are mocked by default via `RecordingReplayAgent`, which replays a
cached `BatchExtraction` per batch (keyed by page range) from this test's own
`fixtures/mock_responses/`. If no cassette exists yet for a batch, it transparently falls back to
a real OpenAI call and caches the result — so the first run against a fresh checkout (or after
`reading_sample.pdf` changes) needs `OPENAI_API_KEY` set, subsequent runs don't.

The sample PDF and mock cassettes live under this test's own `fixtures/` folder (small,
git-tracked) rather than the gitignored `resources/` tree — only the pipeline's own output
(rasterized images, exported JSON) is written to `resources/tests/output/`.

Env flags:
- `ETS_TEST_USE_REAL_LLM=1`   — bypass the cassette entirely, always call the real LLM.
- `ETS_TEST_OVERRIDE_MOCK=1`  — force re-recording every batch's cassette, even if cached.
"""

import os
import shutil
from pathlib import Path

import pytest

from app.agents.ets_readning_extractor.agent import ETSReadingExtractionAgent
from app.agents.ets_readning_extractor.nodes import ExtractNode
from app.core.config import settings
from app.shared.utils.slug import slugify
from tests.integrations.agents.ets_reading_extractor.mocking import RecordingReplayAgent

pytestmark = pytest.mark.anyio

TEST_DIR = Path(__file__).resolve().parent
REPO_ROOT = TEST_DIR.parents[4]
SAMPLE_PDF = TEST_DIR / "fixtures" / "reading_sample.pdf"
MOCK_DIR = TEST_DIR / "fixtures" / "mock_responses"
OUTPUT_ROOT = REPO_ROOT / "resources" / "tests" / "output"

BOOK_NAME = "ETS Reading Sample"
SAMPLE_TOTAL_PAGES = 34


def _env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes"}


USE_REAL_LLM = _env_flag("ETS_TEST_USE_REAL_LLM")
OVERRIDE_MOCK = _env_flag("ETS_TEST_OVERRIDE_MOCK")
HAS_CACHED_MOCKS = any(MOCK_DIR.glob("*.json"))
NEEDS_REAL_LLM = USE_REAL_LLM or OVERRIDE_MOCK or not HAS_CACHED_MOCKS

# Encoded into the test's parametrize id so the LLM mode shows up in plain `pytest -v` output,
# e.g. `test_ets_reading_extractor_end_to_end[mock-replay]` — no need for `-s` to see it.
if USE_REAL_LLM:
    LLM_MODE = "real-llm"
elif OVERRIDE_MOCK:
    LLM_MODE = "mock-regenerate"
elif not HAS_CACHED_MOCKS:
    LLM_MODE = "mock-record"
else:
    LLM_MODE = "mock-replay"

LLM_MODE_MESSAGES = {
    "real-llm": "REAL (ETS_TEST_USE_REAL_LLM=1) — every batch calls OpenAI live",
    "mock-regenerate": (
        "MOCK, regenerating (ETS_TEST_OVERRIDE_MOCK=1) — every batch calls OpenAI live and "
        "overwrites its cassette"
    ),
    "mock-record": (
        "MOCK, recording — no cassette yet, batches call OpenAI live and cache the result"
    ),
    "mock-replay": "MOCK, replaying cached cassettes from fixtures/mock_responses/ — no live calls",
}


@pytest.mark.parametrize("llm_mode", [LLM_MODE], ids=[LLM_MODE])
async def test_ets_reading_extractor_end_to_end(llm_mode: str) -> None:
    if not SAMPLE_PDF.exists():
        pytest.skip(
            f"sample PDF not found at {SAMPLE_PDF} — run "
            "`uv --directory backend run python -m "
            "tests.integrations.agents.ets_reading_extractor.build_sample_pdf`"
        )
    if NEEDS_REAL_LLM and not settings.openai_api_key:
        pytest.skip("OPENAI_API_KEY not set — required to record/refresh mock LLM responses")

    print(f"\n[ets_reading_extractor test] LLM mode: {LLM_MODE_MESSAGES[llm_mode]}")

    slug = slugify(BOOK_NAME)
    shutil.rmtree(OUTPUT_ROOT / slug, ignore_errors=True)

    extract_node = ExtractNode() if USE_REAL_LLM else _mocked_extract_node()

    agent = ETSReadingExtractionAgent(extract_node=extract_node)
    state = await agent.run(
        {"pdf_path": SAMPLE_PDF, "book_name": BOOK_NAME, "resources_dir": OUTPUT_ROOT}
    )

    output_dir = state["output_dir"]
    assert output_dir == OUTPUT_ROOT / slug
    assert state["total_pages"] == SAMPLE_TOTAL_PAGES
    assert (output_dir / "reading_sample.pdf").exists()
    assert (output_dir / "images" / "page_0001.jpg").exists()
    assert (output_dir / "images" / f"page_{SAMPLE_TOTAL_PAGES:04d}.jpg").exists()

    assert (output_dir / "metadata.json").exists()
    assert len(state["metadata"].exams) >= 1

    exams = state["exams"]
    assert len(exams) >= 1
    for exam in exams:
        assert (output_dir / "exams" / f"{exam.exam_id}.json").exists()
        assert exam.questions, f"expected at least one question extracted for {exam.exam_id}"


def _mocked_extract_node() -> ExtractNode:
    default_node = ExtractNode()
    return ExtractNode(
        extraction_agent_factory=lambda batch: RecordingReplayAgent(
            lambda: default_node._default_extraction_agent_factory(batch),
            MOCK_DIR,
            batch=batch,
            overwrite=OVERRIDE_MOCK,
        )
    )

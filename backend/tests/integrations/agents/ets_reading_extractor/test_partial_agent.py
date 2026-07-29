"""End-to-end tests for the partial-extraction pipelines (new-source partial extract, and
resuming an existing book_slug), run against the same small real sample PDF and real poppler
rasterization as `test_agent.py`.

LLM calls in the extract node are mocked the same way as `test_agent.py`: replayed from cached
`BatchExtraction` cassettes in `fixtures/mock_responses/`, keyed by absolute page range. Both
tests below are deliberately scoped to page ranges that line up with cassettes the full-book
test already produced (`pages_0001-0010.json`, `pages_0010-0019.json`, `pages_0019-0028.json`,
`pages_0028-0034.json`) — no new cassette is needed for a normal (non-recording) run. The
new-source test uses `answer_tail_pages=7` specifically so its trailing answers-only batch
(`28-34`) lands on that same cached range instead of the default 10-page tail (`25-34`), which
has no cassette.

Env flags: same as `test_agent.py` (`ETS_TEST_USE_REAL_LLM`, `ETS_TEST_OVERRIDE_MOCK`).
"""

import os
import shutil
from pathlib import Path

import pytest

from app.agents.ets_readning_extractor.agent import (
    ETSReadingPartialExtractionAgent,
    ETSReadingResumeExtractionAgent,
)
from app.agents.ets_readning_extractor.nodes import PartialExtractNode
from app.core.config import settings
from app.shared.utils.slug import slugify
from tests.integrations.agents.ets_reading_extractor.mocking import RecordingReplayAgent

pytestmark = pytest.mark.anyio

TEST_DIR = Path(__file__).resolve().parent
REPO_ROOT = TEST_DIR.parents[4]
SAMPLE_PDF = TEST_DIR / "fixtures" / "reading_sample.pdf"
MOCK_DIR = TEST_DIR / "fixtures" / "mock_responses"
OUTPUT_ROOT = REPO_ROOT / "resources" / "tests" / "output"

SAMPLE_TOTAL_PAGES = 34

# Cassette-aligned tail: total_pages(34) - ANSWER_TAIL_PAGES(7) + 1 == 28, matching the cached
# pages_0028-0034.json — the default ANSWER_TAIL_PAGES=10 would land on 25-34, uncached.
ANSWER_TAIL_PAGES = 7


def _env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes"}


USE_REAL_LLM = _env_flag("ETS_TEST_USE_REAL_LLM")
OVERRIDE_MOCK = _env_flag("ETS_TEST_OVERRIDE_MOCK")
HAS_CACHED_MOCKS = any(MOCK_DIR.glob("*.json"))
NEEDS_REAL_LLM = USE_REAL_LLM or OVERRIDE_MOCK or not HAS_CACHED_MOCKS


def _skip_if_unavailable() -> None:
    if not SAMPLE_PDF.exists():
        pytest.skip(
            f"sample PDF not found at {SAMPLE_PDF} — run "
            "`uv --directory backend run python -m "
            "tests.integrations.agents.ets_reading_extractor.build_sample_pdf`"
        )
    if NEEDS_REAL_LLM and not settings.openai_api_key:
        pytest.skip("OPENAI_API_KEY not set — required to record/refresh mock LLM responses")


def _mocked_partial_extract_node(
    *, extract_answers: bool, answer_tail_pages: int = ANSWER_TAIL_PAGES
) -> PartialExtractNode:
    default_node = PartialExtractNode(
        extract_answers=extract_answers, answer_tail_pages=answer_tail_pages
    )
    return PartialExtractNode(
        extract_answers=extract_answers,
        answer_tail_pages=answer_tail_pages,
        extraction_agent_factory=lambda batch: RecordingReplayAgent(
            lambda: default_node._default_extraction_agent_factory(batch),
            MOCK_DIR,
            batch=batch,
            overwrite=OVERRIDE_MOCK,
        ),
        answer_only_agent_factory=lambda batch: RecordingReplayAgent(
            lambda: default_node._default_answer_only_agent_factory(batch),
            MOCK_DIR,
            batch=batch,
            overwrite=OVERRIDE_MOCK,
        ),
    )


async def test_ets_reading_partial_extractor_new_source() -> None:
    """New source PDF, page range 1-19 plus a trailing answers-only slice (28-34)."""
    _skip_if_unavailable()

    book_name = "ETS Reading Sample Partial"
    slug = slugify(book_name)
    shutil.rmtree(OUTPUT_ROOT / slug, ignore_errors=True)

    extract_node = (
        PartialExtractNode(extract_answers=True, answer_tail_pages=ANSWER_TAIL_PAGES)
        if USE_REAL_LLM
        else _mocked_partial_extract_node(extract_answers=True)
    )

    agent = ETSReadingPartialExtractionAgent(extract_node=extract_node)
    state = await agent.run(
        {
            "pdf_path": SAMPLE_PDF,
            "book_name": book_name,
            "resources_dir": OUTPUT_ROOT,
            "extract_start_page": 1,
            "extract_end_page": 19,
        }
    )

    output_dir = state["output_dir"]
    assert output_dir == OUTPUT_ROOT / slug
    # Init still rasterizes every page regardless of the extracted range.
    assert state["total_pages"] == SAMPLE_TOTAL_PAGES
    assert (output_dir / "images" / "page_0001.jpg").exists()
    assert (output_dir / "images" / f"page_{SAMPLE_TOTAL_PAGES:04d}.jpg").exists()

    batches = state["batches"]
    assert [(b["abs_start_page"], b["abs_end_page"]) for b in batches] == [
        (1, 10),
        (10, 19),
        (28, 34),
    ]
    assert [b.get("kind", "content") for b in batches] == ["content", "content", "answers_only"]

    assert (output_dir / "metadata.json").exists()
    exams = state["exams"]
    assert len(exams) >= 1
    for exam in exams:
        assert (output_dir / "exams" / f"{exam.exam_id}.json").exists()
        assert exam.questions, f"expected at least one question extracted for {exam.exam_id}"

    # The answers-only tail batch covers the sample book's answer-key pages, so at least one
    # exam's answers should have been joined in despite the main range (1-19) not reaching them.
    assert state["metadata"].answers
    assert any(exam.answer for exam in exams[0].questions)


async def test_ets_reading_resume_extractor() -> None:
    """Resume an incomplete book_slug: seed it with a 1-19(+answers) partial run, then
    re-extract 19-28 for the same exam and confirm PartialExportNode overrides that exam's
    content wholesale with the freshly extracted pages, while the already-known answer key
    (seeded from the first run, never re-requested this run) still gets joined onto it.
    """
    _skip_if_unavailable()

    book_name = "ETS Reading Sample Resume"
    slug = slugify(book_name)
    shutil.rmtree(OUTPUT_ROOT / slug, ignore_errors=True)

    seed_extract_node = (
        PartialExtractNode(extract_answers=True, answer_tail_pages=ANSWER_TAIL_PAGES)
        if USE_REAL_LLM
        else _mocked_partial_extract_node(extract_answers=True)
    )
    seed_state = await ETSReadingPartialExtractionAgent(extract_node=seed_extract_node).run(
        {
            "pdf_path": SAMPLE_PDF,
            "book_name": book_name,
            "resources_dir": OUTPUT_ROOT,
            "extract_start_page": 1,
            "extract_end_page": 19,
        }
    )
    seed_exam = next(e for e in seed_state["exams"] if e.questions)
    seed_answers = dict(seed_state["metadata"].answers)
    assert seed_answers, "seed run's answers-only tail should have populated answers"

    resume_extract_node = (
        PartialExtractNode(extract_answers=False)
        if USE_REAL_LLM
        else _mocked_partial_extract_node(extract_answers=False)
    )
    resume_state = await ETSReadingResumeExtractionAgent(extract_node=resume_extract_node).run(
        {
            "resources_dir": OUTPUT_ROOT,
            "book_slug": slug,
            "extract_start_page": 19,
            "extract_end_page": 28,
        }
    )

    output_dir = resume_state["output_dir"]
    assert output_dir == OUTPUT_ROOT / slug

    # No answer batch this time — the resumed run relies entirely on the seeded answers.
    assert [b.get("kind", "content") for b in resume_state["batches"]] == ["content"]

    resume_exam = next(e for e in resume_state["exams"] if e.exam_id == seed_exam.exam_id)
    # PartialExportNode overrides an already-known exam_id wholesale with this run's fresh
    # content — it merges *across* exam_ids, not within one — so resume_exam reflects only the
    # pages just (re-)extracted (19-28), not the seed run's 1-19.
    assert resume_exam.questions
    assert all(19 <= q.page <= 28 for q in resume_exam.questions)
    assert resume_exam.questions != seed_exam.questions
    assert any(q.answer for q in resume_exam.questions), (
        "the exam's already-known answer key should still be joined onto freshly "
        "(re-)extracted questions even though this run's batch never requested answers"
    )

    # Previously known answers survive even though this run's own batch never requested them.
    assert resume_state["metadata"].answers.get(seed_exam.exam_id) == seed_answers.get(
        seed_exam.exam_id
    )

    on_disk_exam = (output_dir / "exams" / f"{seed_exam.exam_id}.json").read_text(
        encoding="utf-8"
    )
    assert on_disk_exam == resume_exam.model_dump_json(indent=2)

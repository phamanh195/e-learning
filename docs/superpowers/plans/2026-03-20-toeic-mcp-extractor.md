# TOEIC MCP Extractor Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a FastMCP server with 7 tools (Google Vision OCR + Gemini 2.5 Flash) so Claude Code can orchestrate TOEIC PDF extraction end-to-end by receiving a file path.

**Architecture:** A Python FastMCP stdio server in `mcp/` exposes tools for OCR and LLM extraction. Claude Code calls these tools natively (no subprocess). OCR results are cached to `output/raw_text/` per page — cache is checked before converting each page image, so re-runs skip already-processed pages. A `CLAUDE.md` trigger activates the pipeline when the user sends a `.pdf` path.

**Tech Stack:** Python 3.10+, FastMCP 2.x, httpx (Google Vision REST), google-generativeai (Gemini 2.5 Flash), pdf2image, pdfplumber, pytest, unittest.mock

**Spec:** `docs/superpowers/specs/2026-03-20-toeic-mcp-extractor-design.md`

---

## File Map

| File | Action | Responsibility |
|---|---|---|
| `mcp/__init__.py` | Create | Empty — marks mcp/ as package |
| `mcp/vision.py` | Create | PDF info + Google Vision REST OCR (per-page, cache-first) |
| `mcp/gemini.py` | Create | Gemini 2.5 Flash analyze + extract |
| `mcp/server.py` | Create | FastMCP server — registers all 7 tools |
| `tests/__init__.py` | Create | Empty |
| `tests/mcp/__init__.py` | Create | Empty |
| `tests/mcp/test_vision.py` | Create | Tests for vision.py |
| `tests/mcp/test_gemini.py` | Create | Tests for gemini.py |
| `tests/mcp/test_server.py` | Create | Tests for server.py tool registration |
| `pyproject.toml` | Modify | Add fastmcp, httpx, google-generativeai, pytest + pythonpath config |
| `.gitignore` | Create/Modify | Add .mcp.json, output/raw_text/, .venv/ |
| `.mcp.json` | Create | MCP server registration (gitignored) |
| `.mcp.json.example` | Create | Template with placeholder keys |
| `CLAUDE.md` | Create | PDF path trigger instruction |
| `output/raw_text/` | Create (dir) | OCR cache directory |

---

## Chunk 1: Setup + vision.py

### Task 1: Add dependencies and create directory structure

**Files:**
- Modify: `pyproject.toml`
- Create: `.gitignore`
- Create: `mcp/__init__.py`, `tests/__init__.py`, `tests/mcp/__init__.py`
- Create: `output/raw_text/.gitkeep`

- [ ] **Step 1: Update pyproject.toml**

Replace the full `pyproject.toml` with:

```toml
[project]
name = "e-learning"
version = "0.1.0"
description = "Add your description here"
readme = "README.md"
requires-python = ">=3.10"
dependencies = [
    "anthropic>=0.86.0",
    "pdf2image>=1.17.0",
    "pdfplumber>=0.11.9",
    "pillow>=12.1.1",
    "fastmcp>=2.0",
    "httpx>=0.27",
    "google-generativeai>=0.8",
]

[dependency-groups]
dev = [
    "pytest>=8.0",
    "pytest-mock>=3.14",
]

[tool.pytest.ini_options]
pythonpath = ["."]
```

- [ ] **Step 2: Create/update .gitignore**

Create `.gitignore` (or append if it exists):

```gitignore
# MCP server config (contains API keys)
.mcp.json

# OCR cache (large, regenerable)
output/raw_text/

# Python
.venv/
__pycache__/
*.pyc
.python-version
```

- [ ] **Step 3: Install dependencies and create package structure**

```bash
uv sync --dev
mkdir -p mcp tests/mcp output/raw_text
touch mcp/__init__.py tests/__init__.py tests/mcp/__init__.py output/raw_text/.gitkeep
```

Expected: Dependencies resolve without error.

- [ ] **Step 4: Commit**

```bash
git add pyproject.toml uv.lock .gitignore mcp/__init__.py tests/__init__.py tests/mcp/__init__.py output/raw_text/.gitkeep
git commit -m "chore: add mcp deps, test structure, and gitignore"
```

---

### Task 2: Implement vision.py

**Files:**
- Create: `mcp/vision.py`
- Create: `tests/mcp/test_vision.py`

- [ ] **Step 1: Write failing tests**

Create `tests/mcp/test_vision.py`:

```python
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from mcp.vision import get_pdf_info, ocr_pages, _page_to_jpeg_b64, _ocr_image_b64

PDF_PATH = "/home/phamanh195/Documents/TOEIC/READING.pdf"


def test_get_pdf_info_valid_pdf():
    if not Path(PDF_PATH).exists():
        pytest.skip("Test PDF not available")
    result = get_pdf_info(PDF_PATH)
    assert result["total_pages"] > 0
    assert result["pdf_path"] == str(Path(PDF_PATH).resolve())


def test_get_pdf_info_missing_file():
    result = get_pdf_info("/tmp/nonexistent_abc123.pdf")
    assert "error" in result
    assert "not found" in result["error"]


def test_ocr_image_b64_success():
    fake_response = {
        "responses": [{"fullTextAnnotation": {"text": "Question 1\nA) foo"}}]
    }
    with patch("mcp.vision.httpx.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.json.return_value = fake_response
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        result = _ocr_image_b64("abc123", api_key="test-key")

    assert result == "Question 1\nA) foo"
    url = mock_post.call_args[0][0]
    assert "test-key" in url
    payload = mock_post.call_args[1]["json"]
    assert payload["requests"][0]["image"]["content"] == "abc123"


def test_ocr_image_b64_empty_response():
    fake_response = {"responses": [{}]}
    with patch("mcp.vision.httpx.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.json.return_value = fake_response
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp
        result = _ocr_image_b64("b64", api_key="key")
    assert result == ""


def test_ocr_pages_skips_cached_without_conversion(tmp_path):
    """Cache hit must not call convert_from_path at all."""
    raw_dir = tmp_path / "output" / "raw_text"
    raw_dir.mkdir(parents=True)
    (raw_dir / "page_0001.txt").write_text("cached text")

    with patch("mcp.vision.OUTPUT_RAW", raw_dir):
        with patch("mcp.vision.convert_from_path") as mock_convert:
            result = ocr_pages("/fake.pdf", 1, 1, api_key="key")

    mock_convert.assert_not_called()
    assert result["pages_skipped"] == 1
    assert result["pages_processed"] == 0
    assert result["failed_pages"] == []


def test_ocr_pages_processes_uncached_page(tmp_path):
    raw_dir = tmp_path / "output" / "raw_text"
    raw_dir.mkdir(parents=True)

    fake_image = MagicMock()
    with patch("mcp.vision.OUTPUT_RAW", raw_dir):
        with patch("mcp.vision.convert_from_path", return_value=[fake_image]):
            with patch("mcp.vision._page_to_jpeg_b64", return_value="b64data"):
                with patch("mcp.vision._ocr_image_b64", return_value="page text"):
                    result = ocr_pages("/fake.pdf", 5, 5, api_key="key")

    assert result["pages_processed"] == 1
    assert result["pages_skipped"] == 0
    assert result["failed_pages"] == []
    assert len(result["saved_files"]) == 1
    assert (raw_dir / "page_0005.txt").read_text() == "page text"


def test_ocr_pages_records_failure_and_saves_empty(tmp_path):
    """When OCR throws, page is added to failed_pages and empty file is saved."""
    raw_dir = tmp_path / "output" / "raw_text"
    raw_dir.mkdir(parents=True)

    fake_image = MagicMock()
    with patch("mcp.vision.OUTPUT_RAW", raw_dir):
        with patch("mcp.vision.convert_from_path", return_value=[fake_image]):
            with patch("mcp.vision._page_to_jpeg_b64", side_effect=Exception("API error")):
                result = ocr_pages("/fake.pdf", 7, 7, api_key="key")

    assert result["failed_pages"] == [7]
    assert result["pages_processed"] == 0
    assert (raw_dir / "page_0007.txt").read_text() == ""
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
uv run pytest tests/mcp/test_vision.py -v 2>&1 | head -15
```

Expected: `ModuleNotFoundError: No module named 'mcp.vision'`

- [ ] **Step 3: Implement mcp/vision.py**

Create `mcp/vision.py`:

```python
import base64
import io
from pathlib import Path

import httpx
import pdfplumber
from pdf2image import convert_from_path

VISION_URL = "https://vision.googleapis.com/v1/images:annotate"
OUTPUT_RAW = Path("output/raw_text")


def get_pdf_info(pdf_path: str) -> dict:
    path = Path(pdf_path)
    if not path.exists():
        return {"error": f"file not found: {pdf_path}"}
    with pdfplumber.open(path) as pdf:
        return {"total_pages": len(pdf.pages), "pdf_path": str(path.resolve())}


def _page_to_jpeg_b64(image) -> str:
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode()


def _ocr_image_b64(b64: str, api_key: str) -> str:
    payload = {
        "requests": [{
            "image": {"content": b64},
            "features": [{"type": "DOCUMENT_TEXT_DETECTION"}],
        }]
    }
    resp = httpx.post(f"{VISION_URL}?key={api_key}", json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()["responses"][0].get("fullTextAnnotation", {}).get("text", "")


def ocr_pages(pdf_path: str, start_page: int, end_page: int, api_key: str) -> dict:
    """OCR each page individually, checking cache first. convert_from_path is
    called only for pages that are NOT already cached."""
    OUTPUT_RAW.mkdir(parents=True, exist_ok=True)
    pages_processed = 0
    pages_skipped = 0
    failed_pages: list[int] = []
    saved_files: list[str] = []

    for page_num in range(start_page, end_page + 1):
        cache_file = OUTPUT_RAW / f"page_{page_num:04d}.txt"

        # Cache hit — skip expensive image conversion entirely
        if cache_file.exists():
            pages_skipped += 1
            saved_files.append(str(cache_file))
            continue

        try:
            images = convert_from_path(
                pdf_path, dpi=300, first_page=page_num, last_page=page_num
            )
            b64 = _page_to_jpeg_b64(images[0])
            text = _ocr_image_b64(b64, api_key)
            cache_file.write_text(text, encoding="utf-8")
            saved_files.append(str(cache_file))
            pages_processed += 1
        except Exception as e:
            cache_file.write_text("", encoding="utf-8")
            failed_pages.append(page_num)
            print(f"[WARN] OCR failed for page {page_num}: {e}", flush=True)

    return {
        "pages_processed": pages_processed,
        "pages_skipped": pages_skipped,
        "failed_pages": failed_pages,
        "saved_files": saved_files,
    }
```

- [ ] **Step 4: Run tests — verify all pass**

```bash
uv run pytest tests/mcp/test_vision.py -v
```

Expected: 6 tests PASSED, 1 skipped (test_get_pdf_info_valid_pdf skips if no PDF present).

- [ ] **Step 5: Commit**

```bash
git add mcp/vision.py tests/mcp/test_vision.py
git commit -m "feat: add vision.py — Google Vision REST OCR with per-page cache-first logic"
```

---

## Chunk 2: gemini.py + server.py

### Task 3: Implement gemini.py

**Files:**
- Create: `mcp/gemini.py`
- Create: `tests/mcp/test_gemini.py`

- [ ] **Step 1: Write failing tests**

Create `tests/mcp/test_gemini.py`:

```python
import json
import pytest
from unittest.mock import patch, MagicMock

from mcp.gemini import gemini_analyze, gemini_extract


def _mock_model(text: str):
    model = MagicMock()
    resp = MagicMock()
    resp.text = text
    model.generate_content.return_value = resp
    return model


def test_gemini_analyze_returns_result():
    with patch("mcp.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = _mock_model("This is Part 5")
        result = gemini_analyze("some text", "What part is this?", api_key="key")
    assert result == {"result": "This is Part 5"}


def test_gemini_extract_questions_valid_json():
    questions = [{"question_number": 101, "part": 5, "passage": None,
                  "question_text": "Q?", "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
                  "correct_answer": None}]
    with patch("mcp.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = _mock_model(json.dumps(questions))
        result = gemini_extract({"1": "page text"}, "extract_questions", api_key="key")
    assert result["task"] == "extract_questions"
    assert result["parse_error"] is None
    assert result["data"][0]["question_number"] == 101


def test_gemini_extract_answers_valid_json():
    answers = {"101": "A", "102": "C"}
    with patch("mcp.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = _mock_model(json.dumps(answers))
        result = gemini_extract({"1": "answer text"}, "extract_answers", api_key="key")
    assert result["task"] == "extract_answers"
    assert result["parse_error"] is None
    assert result["data"]["101"] == "A"


def test_gemini_extract_retries_on_bad_json():
    good = json.dumps([{"question_number": 101, "part": 5, "passage": None,
                        "question_text": "Q?", "options": {}, "correct_answer": None}])
    model = MagicMock()
    bad_resp = MagicMock(); bad_resp.text = "not json"
    good_resp = MagicMock(); good_resp.text = good
    model.generate_content.side_effect = [bad_resp, good_resp]

    with patch("mcp.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = model
        result = gemini_extract({"1": "text"}, "extract_questions", api_key="key")

    assert result["parse_error"] is None
    assert model.generate_content.call_count == 2


def test_gemini_extract_returns_error_after_two_failures():
    model = MagicMock()
    bad_resp = MagicMock(); bad_resp.text = "not json"
    model.generate_content.side_effect = [bad_resp, bad_resp]

    with patch("mcp.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = model
        result = gemini_extract({"1": "text"}, "extract_questions", api_key="key")

    assert result["data"] == []
    assert result["parse_error"] is not None


def test_gemini_extract_unknown_task():
    with patch("mcp.gemini.genai"):
        result = gemini_extract({"1": "text"}, "bad_task", api_key="key")
    assert result["data"] == []
    assert "unknown task" in result["parse_error"]


def test_gemini_extract_strips_markdown_fences():
    questions = [{"question_number": 101, "part": 5, "passage": None,
                  "question_text": "Q?", "options": {}, "correct_answer": None}]
    fenced = f"```json\n{json.dumps(questions)}\n```"
    with patch("mcp.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = _mock_model(fenced)
        result = gemini_extract({"1": "text"}, "extract_questions", api_key="key")
    assert result["parse_error"] is None
    assert len(result["data"]) == 1
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
uv run pytest tests/mcp/test_gemini.py -v 2>&1 | head -10
```

Expected: `ModuleNotFoundError: No module named 'mcp.gemini'`

- [ ] **Step 3: Implement mcp/gemini.py**

Create `mcp/gemini.py`:

```python
import json

import google.generativeai as genai

EXTRACT_QUESTIONS_PROMPT = """\
Extract ALL TOEIC multiple-choice questions from the OCR text below.
Return ONLY a valid JSON array (no markdown, no explanation):
[
  {{
    "question_number": <int>,
    "part": <5, 6, or 7>,
    "passage": <string or null>,
    "question_text": <string>,
    "options": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
    "correct_answer": null
  }}
]
If no questions found, return [].

OCR TEXT:
{text}"""

EXTRACT_ANSWERS_PROMPT = """\
Extract the answer key from the OCR text below.
Return ONLY a valid JSON object mapping question number (string) to answer letter:
{{"101": "A", "102": "C"}}

OCR TEXT:
{text}"""


def gemini_analyze(text: str, prompt: str, api_key: str) -> dict:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(f"{prompt}\n\nTEXT:\n{text}")
    return {"result": response.text}


def _strip_fences(text: str) -> str:
    if "```" not in text:
        return text
    return "\n".join(
        l for l in text.splitlines() if not l.strip().startswith("```")
    ).strip()


def _try_parse(model, prompt_text: str) -> tuple[bool, object]:
    response = model.generate_content(prompt_text)
    clean = _strip_fences(response.text.strip())
    try:
        return True, json.loads(clean)
    except json.JSONDecodeError as e:
        return False, str(e)


def gemini_extract(pages_text: dict[str, str], task: str, api_key: str) -> dict:
    if task not in ("extract_questions", "extract_answers"):
        return {"task": task, "data": [], "parse_error": f"unknown task: {task}"}

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.5-flash")

    combined = "\n\n".join(f"--- Page {p} ---\n{t}" for p, t in pages_text.items())
    prompt = (EXTRACT_QUESTIONS_PROMPT if task == "extract_questions"
              else EXTRACT_ANSWERS_PROMPT).format(text=combined)

    ok, result = _try_parse(model, prompt)
    if ok:
        return {"task": task, "data": result, "parse_error": None}

    # Retry with minimal prompt
    retry = f"Return only JSON. Extract {'questions array' if task == 'extract_questions' else 'answers object'}:\n{combined}"
    ok2, result2 = _try_parse(model, retry)
    if ok2:
        return {"task": task, "data": result2, "parse_error": None}

    return {"task": task, "data": [], "parse_error": result2}
```

- [ ] **Step 4: Run tests — verify all pass**

```bash
uv run pytest tests/mcp/test_gemini.py -v
```

Expected: 7 tests PASSED.

- [ ] **Step 5: Commit**

```bash
git add mcp/gemini.py tests/mcp/test_gemini.py
git commit -m "feat: add gemini.py with Gemini 2.5 Flash analyze and extract tools"
```

---

### Task 4: Implement server.py

**Files:**
- Create: `mcp/server.py`
- Create: `tests/mcp/test_server.py`

- [ ] **Step 1: Write failing tests**

Create `tests/mcp/test_server.py`:

```python
import json
import pytest
from pathlib import Path
from unittest.mock import patch


def test_server_imports_without_error():
    import mcp.server as srv
    assert hasattr(srv, "mcp")


def test_all_seven_tools_registered():
    import mcp.server as srv
    tool_names = {t.name for t in srv.mcp._tool_manager.tools.values()}
    expected = {
        "get_pdf_info", "ocr_pages", "read_page_text",
        "read_pages_text", "gemini_analyze", "gemini_extract", "save_output",
    }
    assert expected == tool_names


def test_read_page_text_cached(tmp_path):
    import mcp.server as srv
    (tmp_path / "page_0042.txt").write_text("hello world")
    with patch.object(srv, "OUTPUT_RAW", tmp_path):
        result = srv.read_page_text(42)
    assert result == {"page": 42, "text": "hello world", "cached": True}


def test_read_page_text_missing(tmp_path):
    import mcp.server as srv
    with patch.object(srv, "OUTPUT_RAW", tmp_path):
        result = srv.read_page_text(99)
    assert result == {"page": 99, "text": "", "cached": False}


def test_read_pages_text_mixed(tmp_path):
    import mcp.server as srv
    (tmp_path / "page_0001.txt").write_text("page one")
    with patch.object(srv, "OUTPUT_RAW", tmp_path):
        result = srv.read_pages_text([1, 2])
    assert result["pages"]["1"]["text"] == "page one"
    assert result["pages"]["1"]["cached"] is True
    assert result["pages"]["2"]["cached"] is False


def test_save_output_relative(tmp_path):
    import mcp.server as srv
    with patch.object(srv, "OUTPUT_DIR", tmp_path):
        result = srv.save_output([{"q": 1}, {"q": 2}], "out.json")
    assert result["items"] == 2
    data = json.loads((tmp_path / "out.json").read_text())
    assert len(data) == 2


def test_save_output_absolute(tmp_path):
    import mcp.server as srv
    out_file = str(tmp_path / "custom.json")
    result = srv.save_output({"101": "A"}, out_file)
    assert result["items"] == 1
    assert json.loads(Path(out_file).read_text()) == {"101": "A"}
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
uv run pytest tests/mcp/test_server.py -v 2>&1 | head -10
```

Expected: `ModuleNotFoundError: No module named 'mcp.server'`

- [ ] **Step 3: Implement mcp/server.py**

Create `mcp/server.py`:

```python
import json
import os
from pathlib import Path

from fastmcp import FastMCP
from mcp.vision import get_pdf_info as _get_pdf_info, ocr_pages as _ocr_pages
from mcp.gemini import gemini_analyze as _gemini_analyze, gemini_extract as _gemini_extract

mcp = FastMCP("toeic-tools")

OUTPUT_RAW = Path("output/raw_text")
OUTPUT_DIR = Path("output")


def _vision_key() -> str:
    key = os.environ.get("GOOGLE_VISION_API_KEY", "")
    if not key:
        raise RuntimeError("GOOGLE_VISION_API_KEY env var is not set")
    return key


def _gemini_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        raise RuntimeError("GEMINI_API_KEY env var is not set")
    return key


@mcp.tool()
def get_pdf_info(pdf_path: str) -> dict:
    """Return total page count and resolved path for a PDF file."""
    return _get_pdf_info(pdf_path)


@mcp.tool()
def ocr_pages(pdf_path: str, start_page: int, end_page: int) -> dict:
    """OCR a range of PDF pages using Google Vision REST API. Cache-first: skips already-processed pages."""
    return _ocr_pages(pdf_path, start_page, end_page, _vision_key())


@mcp.tool()
def read_page_text(page_num: int) -> dict:
    """Read cached OCR text for a single page. Returns {page, text, cached}. Does not trigger re-OCR."""
    cache_file = OUTPUT_RAW / f"page_{page_num:04d}.txt"
    if not cache_file.exists():
        return {"page": page_num, "text": "", "cached": False}
    return {"page": page_num, "text": cache_file.read_text(encoding="utf-8"), "cached": True}


@mcp.tool()
def read_pages_text(page_nums: list[int]) -> dict:
    """Read cached OCR text for multiple pages. Returns {pages: {str(num): {text, cached}}}."""
    pages = {}
    for n in page_nums:
        r = read_page_text(n)
        pages[str(n)] = {"text": r["text"], "cached": r["cached"]}
    return {"pages": pages}


@mcp.tool()
def gemini_analyze(text: str, prompt: str) -> dict:
    """Send text + free-form prompt to Gemini 2.5 Flash. Returns {result: string}."""
    return _gemini_analyze(text, prompt, _gemini_key())


@mcp.tool()
def gemini_extract(pages_text: dict, task: str) -> dict:
    """Extract structured data from OCR pages. task: 'extract_questions' or 'extract_answers'."""
    return _gemini_extract(pages_text, task, _gemini_key())


@mcp.tool()
def save_output(data: list | dict, filename: str) -> dict:
    """Save data to output/<filename> or an absolute path. Returns {saved_to, items}."""
    out_path = Path(filename) if Path(filename).is_absolute() else OUTPUT_DIR / filename
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"saved_to": str(out_path.resolve()), "items": len(data)}


if __name__ == "__main__":
    mcp.run()
```

> **Note:** Run as `python -m mcp.server` (not `python mcp/server.py`) so Python adds the project root to `sys.path` and `from mcp.vision import ...` resolves correctly. The `.mcp.json` already uses `-m mcp.server`.
```

- [ ] **Step 4: Run all tests — verify they pass**

```bash
uv run pytest tests/ -v
```

Expected: All tests PASSED.

- [ ] **Step 5: Commit**

```bash
git add mcp/server.py tests/mcp/test_server.py
git commit -m "feat: add FastMCP server with all 7 tools"
```

---

## Chunk 3: Configuration + CLAUDE.md

### Task 5: MCP registration, secrets, CLAUDE.md

**Files:**
- Create: `.mcp.json` (gitignored)
- Create: `.mcp.json.example`
- Create: `CLAUDE.md`

- [ ] **Step 1: Create .mcp.json.example (committed — no real keys)**

```json
{
  "mcpServers": {
    "toeic-tools": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "python", "-m", "mcp.server"],
      "env": {
        "GOOGLE_VISION_API_KEY": "YOUR_GOOGLE_VISION_API_KEY_HERE",
        "GEMINI_API_KEY": "YOUR_GEMINI_API_KEY_HERE"
      }
    }
  }
}
```

- [ ] **Step 2: Create .mcp.json with real keys**

```bash
cp .mcp.json.example .mcp.json
# Edit .mcp.json — replace both placeholder values with real API keys
```

- [ ] **Step 3: Create CLAUDE.md**

```markdown
# TOEIC MCP Extractor

## Automatic PDF Extraction

When the user sends a message matching ANY of these patterns:
- A bare `.pdf` file path (e.g. `/home/user/exam.pdf`)
- A `.pdf` path with a keyword: "extract", "toeic", "exam", "questions"
- A `.pdf` path with output redirection (e.g. `/path/exam.pdf → save to output/my.json`)

**Run the full extraction pipeline using MCP tools:**

### Phase 0 — PDF Info
```
get_pdf_info(pdf_path)  →  learn total_pages
```

### Phase 1 — OCR All Pages
```
ocr_pages(pdf_path, 1, total_pages)
```
Idempotent — already-cached pages are skipped automatically.

### Phase 2 — Structure Discovery
```
read_pages_text([1, 2, 3, 4, 5])       →  identify TOEIC parts and question numbering
read_pages_text([last 30 pages])       →  locate answer key section
```
Use `gemini_analyze(text, prompt)` for ambiguous pages.
Output structure map: `{question_pages: {start, end}, answer_pages: [list of page nums]}`

### Phase 3 — Extract Questions (batches of 10 pages)
```
read_pages_text([batch]) → gemini_extract(pages_text, "extract_questions")
```
Repeat until all question pages processed. Accumulate results.

### Phase 4 — Extract Answer Key
```
read_pages_text(answer_pages) → gemini_extract(pages_text, "extract_answers")
```

### Phase 5 — Correlate and Save
Fill `correct_answer` on each question, then:
```
save_output(questions, output_filename)
```
Default output: `questions_final.json`. Use user-specified path if provided.

## Example Trigger Messages
```
/home/phamanh195/Documents/TOEIC/READING.pdf
extract /home/phamanh195/Documents/TOEIC/READING.pdf
/tmp/exam.pdf → save to output/reading_test.json
```
```

- [ ] **Step 4: Verify MCP server starts**

```bash
echo '{"jsonrpc":"2.0","method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{}},"id":1}' | \
  GOOGLE_VISION_API_KEY=test GEMINI_API_KEY=test uv run python -m mcp.server 2>&1 | head -3
```

Expected: JSON response with `"result"` containing server capabilities. No crash.

- [ ] **Step 5: Commit config files**

```bash
git add .mcp.json.example CLAUDE.md
git commit -m "feat: add MCP registration template and CLAUDE.md pipeline trigger"
```

- [ ] **Step 6: Reload MCP servers in Claude Code**

`Ctrl+Shift+P` → `Claude: Restart MCP Servers`

Then type `/mcp` in the chat — `toeic-tools` should appear as connected with 7 tools.

---

## Final Verification

- [ ] **Run full test suite**

```bash
uv run pytest tests/ -v
```

Expected: All tests green.

- [ ] **Smoke test the trigger**

Send in Claude Code chat:
```
/home/phamanh195/Documents/TOEIC/READING.pdf
```

Expected: Claude calls `get_pdf_info` automatically and begins Phase 1.

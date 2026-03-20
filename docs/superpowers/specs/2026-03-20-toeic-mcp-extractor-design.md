# TOEIC MCP Extractor — Design Spec
**Date:** 2026-03-20
**Status:** Approved
**Python:** ≥3.10

---

## Goal

Extract TOEIC Reading exam questions and correct answers from any PDF file into a structured `questions_final.json`, using Claude Code as the orchestrating agent with Google Vision (OCR) and Gemini 2.5 Flash (LLM extraction) as MCP tools.

**User interface:** User sends a PDF file path in chat (optionally with a keyword like "extract") → Claude runs the full pipeline automatically.

---

## Architecture

```
User: "extract /path/to/exam.pdf"
        ↓
Claude Code (Orchestrator)
  - Phase 0: get_pdf_info → total pages
  - Phase 1: ocr_pages → raw text cached to disk
  - Phase 2: read samples → gemini_analyze → structure map
  - Phase 3: gemini_extract questions batch by batch
  - Phase 4: gemini_extract answer key
  - Phase 5: correlate Q+A → save_output
        ↓
MCP Server (local stdio process)
  ├── Google Vision tools  (OCR via REST API + API key)
  └── Gemini 2.5 tools     (LLM extraction)
        ↓
output/
  ├── raw_text/page_XXXX.txt   (OCR cache, idempotent)
  └── questions_final.json     (final output, overwritten on re-run)
```

---

## MCP Server

**Location:** `mcp/server.py` (FastMCP Python stdio server)
**Auth:** Google Vision uses REST API with `GOOGLE_VISION_API_KEY`. Gemini uses `GEMINI_API_KEY`. Both read from environment variables injected by `.mcp.json` (which is gitignored; keys stored in `.env.mcp`).

### Tools

#### `get_pdf_info(pdf_path: str) → dict`
Returns basic PDF metadata.
```json
{"total_pages": 300, "pdf_path": "/abs/path/file.pdf"}
```
Used by Claude in Phase 0 to know the page count before calling `ocr_pages`.

---

#### `ocr_pages(pdf_path: str, start_page: int, end_page: int) → dict`
OCR pages `start_page` through `end_page` (inclusive) using Google Vision REST API.
- Converts each page to JPEG image (300 DPI), sends to Vision REST API
- Saves each page text to `output/raw_text/page_XXXX.txt`
- **Idempotent:** skips pages where the cache file already exists
- Output directory is hardcoded to `output/raw_text/` (relative to project root)

Returns:
```json
{
  "pages_processed": 280,
  "pages_skipped": 20,
  "failed_pages": [45, 103],
  "saved_files": ["output/raw_text/page_0001.txt", "..."]
}
```

---

#### `read_page_text(page_num: int) → dict`
Read cached OCR text for one page.
- If cache file missing: returns `{"page": N, "text": "", "cached": false}`
- Does NOT trigger re-OCR — Claude decides whether to re-run `ocr_pages`

Returns:
```json
{"page": 42, "text": "...", "cached": true}
```

---

#### `read_pages_text(page_nums: list[int]) → dict`
Read cached OCR text for multiple pages in one call.

Returns:
```json
{
  "pages": {
    "1": {"text": "...", "cached": true},
    "2": {"text": "", "cached": false}
  }
}
```

---

#### `gemini_analyze(text: str, prompt: str) → dict`
General-purpose Gemini 2.5 Flash call for analysis and decisions.
- Used in Phase 2 for structure discovery on ambiguous pages
- `prompt` is a free-form instruction (Claude constructs it)

Returns:
```json
{"result": "...free-form text response..."}
```

---

#### `gemini_extract(pages_text: dict[str, str], task: str) → dict`
Structured extraction using Gemini 2.5 Flash. `pages_text` is a `dict` mapping page number (as string) to raw OCR text — passed directly from `read_pages_text` output.

`task` must be one of two values:

**`"extract_questions"`**
Prompt: extract all TOEIC multiple-choice questions visible in these pages. Return JSON array:
```json
[
  {
    "question_number": 101,
    "part": 5,
    "passage": null,
    "question_text": "...",
    "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
    "correct_answer": null
  }
]
```

**`"extract_answers"`**
Prompt: extract the answer key from these pages. Return JSON object mapping question number to answer letter:
```json
{"101": "A", "102": "C", "103": "B"}
```

Both tasks return:
```json
{"task": "extract_questions", "data": [...], "parse_error": null}
```
On Gemini parse failure: one retry with simplified prompt. If still failing:
```json
{"task": "extract_questions", "data": [], "parse_error": "...description..."}
```

**Batch size guidance:** Default 10 pages per call (~5,000–8,000 tokens). Configurable via `GEMINI_BATCH_SIZE` env var. Gemini 2.5 Flash supports 1M context so this is conservative for reliability, not capacity.

---

#### `save_output(data: list | dict, filename: str) → dict`
Save extraction result to `output/<filename>`. If `filename` is an absolute path, save there directly.
- Overwrites existing file (no versioning — OCR cache is the resumable layer)

Returns:
```json
{"saved_to": "/abs/path/output/questions_final.json", "items": 150}
```

---

## Extraction Workflow (Claude-driven)

### Phase 0 — PDF Info
```
get_pdf_info(pdf_path) → {total_pages: 300}
```

### Phase 1 — OCR All Pages
```
ocr_pages(pdf_path, 1, total_pages)
→ output/raw_text/page_0001.txt … page_0300.txt
```
Idempotent — safe to re-run if interrupted.

### Phase 2 — Structure Discovery
```
read_pages_text([1,2,3,4,5])           → understand TOEIC parts/numbering
read_pages_text([271..300])            → find answer key section
gemini_analyze(text, prompt)           → if structure is ambiguous
```
Claude builds a structure map:
```json
{
  "question_pages": {"start": 6, "end": 270},
  "answer_pages": [275, 276, 277],
  "notes": "Answer key starts at page 275, covers Q101-Q200"
}
```
`answer_pages` is a list of specific page numbers (not a range) to handle non-contiguous layouts.

### Phase 3 — Question Extraction
Loop question pages in batches of 10 (configurable):
```
read_pages_text([6..15]) → gemini_extract(pages_text, "extract_questions")
read_pages_text([16..25]) → gemini_extract(...)
...
```
Accumulate all question objects.

### Phase 4 — Answer Key Extraction
```
read_pages_text(answer_pages) → gemini_extract(pages_text, "extract_answers")
→ {"101": "A", "102": "C", ...}
```

### Phase 5 — Correlate & Save
Claude fills `correct_answer` on each question object, then:
```
save_output(questions, output_filename)
```
`output_filename` defaults to `questions_final.json`. If user specified a custom path in their message (e.g., "save to output/reading_test.json"), Claude uses that value.

---

## Output Schema

```json
[
  {
    "question_number": 101,
    "part": 5,
    "passage": null,
    "question_text": "The manager asked that all reports ___ by Friday.",
    "options": {"A": "submit", "B": "submits", "C": "be submitted", "D": "submitting"},
    "correct_answer": "C"
  }
]
```

---

## User Interface — CLAUDE.md Trigger

Add to `CLAUDE.md`:
> When the user sends a message that includes a file path ending in `.pdf` AND contains a keyword such as "extract", "toeic", "exam", or "questions" — OR when the message is just a `.pdf` path with no other text — treat it as a TOEIC extraction request. Run the full MCP pipeline (Phases 0–5). Default output: `output/questions_final.json`. If the user specifies a different output path, use that.

**Example triggers (all valid):**
```
/home/user/Documents/TOEIC/READING.pdf
extract /home/user/exam.pdf
/tmp/new_toeic.pdf → save to output/reading2.json
```

---

## File Structure

```
e-learning/
├── mcp/
│   ├── server.py          # FastMCP server — registers all 7 tools
│   ├── vision.py          # Google Vision REST OCR (pdf→images→text)
│   └── gemini.py          # Gemini 2.5 Flash wrapper
├── output/
│   ├── raw_text/          # OCR cache: page_0001.txt … page_NNNN.txt
│   └── questions_final.json
├── .mcp.json              # MCP server registration (gitignored)
├── .env.mcp               # API keys (gitignored, sourced by .mcp.json)
├── CLAUDE.md              # Workflow trigger instruction
├── pyproject.toml         # + fastmcp, google-cloud-vision, google-generativeai
└── extract_toeic_cc.py    # kept for reference (previous approach)
```

---

## Security

- `.mcp.json` and `.env.mcp` are added to `.gitignore`
- API keys stored only in `.env.mcp`, referenced as env vars in `.mcp.json`
- `.mcp.json` template (no keys) committed as `.mcp.json.example`

---

## Dependencies to Add

```toml
[project.dependencies]
# existing: anthropic, pdf2image, pdfplumber, pillow
fastmcp = ">=2.0"
httpx = ">=0.27"           # Google Vision REST API (no SDK needed)
google-generativeai = ">=0.8"
```

---

## Error Handling

| Scenario | Behavior |
|---|---|
| OCR page fails | Log warning, save `""` to cache, `failed_pages` list returned |
| `read_page_text` cache miss | Return `{cached: false, text: ""}` — Claude decides to re-OCR |
| `gemini_extract` parse fail | Retry once with simplified prompt; return `{data: [], parse_error: "..."}` |
| Answer key not found | Save questions with `correct_answer: null`; warn user |
| PDF path invalid | `get_pdf_info` returns `{error: "file not found"}` |
| Custom output path collision | `save_output` overwrites; no versioning |

---

## Cost

| Component | Cost (300 pages) |
|---|---|
| Google Vision REST OCR | $0 (free tier: 1000 units/month) |
| Gemini 2.5 Flash | $0 (free tier: 1M tokens/day) |
| Claude Code | $0 (subscription) |
| **Total** | **$0** |

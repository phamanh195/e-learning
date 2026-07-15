# extractor

TOEIC PDF extraction pipeline exposed as an MCP server: OCR (Google Vision), structure discovery and question/answer extraction (Gemini 2.5 Flash), then merge into final JSON.

## 1. Setup and run MCP tools

### 1.1. Environment

This module is a member of the repo-level uv workspace — dependencies are resolved and installed into one shared `.venv` at the repo root.

From the repo root:

```
uv sync --all-packages
```

(`uv sync` alone only installs the root's dev deps, not `extractor`'s runtime deps — you need `--all-packages`.)

Two API keys are required:

- `GOOGLE_VISION_API_KEY`
- `GEMINI_API_KEY`

They're loaded from `envs/extractor.env` at repo root — each module under the workspace gets its own env file (`envs/<module>.env`), so `.mcp.json` no longer needs to carry secrets.

Copy the templates and fill in real keys:

```
cp .mcp.json.example .mcp.json
cp envs/extractor.env.example envs/extractor.env
```

`.mcp.json` and `envs/*.env` are gitignored since they hold real keys; the `.example` templates stay tracked.

### 1.2. Run MCP server

The server is normally launched automatically by Claude Code via the root `.mcp.json` (see section 2). To run it directly, e.g. for debugging outside Claude Code:

```
uv run python -m extractor.server
```

(reads keys from `envs/extractor.env`; override with real env vars if you need to bypass the file)

Verify connectivity without incurring OCR/Gemini costs by calling the `health_check` tool once the server is running — it pings both Google Vision and Gemini and reports per-service status.

## 2. Connect with Claude Code

The repo root `.mcp.json` registers the `toeic-tools` MCP server (`args: ["run", "python", "-m", "extractor.server"]`), pointing at this module's code without needing any config files inside `extractor/` itself.

Claude Code is run from the **repo root**. Skill and rule discovery both live at the repo root `.claude/` directory:

- `.claude/skills/extract-toeic/SKILL.md` — the `/extract-toeic <pdf_path> [book name]` skill, invoked explicitly (no auto-detection).
- `.claude/rules/toeic-extraction.md` — pipeline reference (output layout, tool list, book naming), auto-loaded when working in `extractor/**` or `resources/**`.

The skill drives a 5-phase workflow over the MCP tools:

1. **PDF info + book init** — `get_pdf_info` gets total pages; `init_book` copies the source PDF and writes `metadata.json`.
2. **OCR all pages** — `ocr_pages` runs Google Vision OCR page-by-page, cache-first (already-processed pages are skipped), and saves page images alongside.
3. **Structure discovery** — `read_pages_text` on the first few and last pages to locate question ranges and the answer-key pages.
4. **Extract questions** — question pages are split into ~10-page batches and sent through `gemini_extract_parallel` concurrently.
5. **Extract answers + finalize** — `gemini_extract` pulls the answer key from the located pages, then `finalize_test` merges everything, applies answers, tags `book`/`test`/`page`, and saves the final JSON.

The skill always asks for a **book name** before starting if one wasn't given — this drives the output directory and slug, so extraction never proceeds without it.

## 3. How to use extractor tool

In a Claude Code session at the repo root, run:

```
/extract-toeic <pdf_path> [book name]
```

Example:

```
/extract-toeic /home/user/ETS-2026-Test1.pdf ETS 2026
```

Claude Code will confirm the book name (if not given), then work through the 5 phases above, calling the underlying MCP tools (`get_pdf_info`, `init_book`, `ocr_pages`, `read_pages_text`, `gemini_extract_parallel`, `gemini_extract`, `finalize_test`, `merge_and_validate`) as needed.

Output for each book is written to `resources/<book_slug>/`:

```
resources/<book_slug>/
  raw_text/          ← OCR cache (page_XXXX.txt)
  images/            ← page JPEGs (page_XXXX.jpg)
  tests/             ← final JSON (testN_final.json)
  metadata.json      ← book info
  <source>.pdf       ← copy of source PDF
```

Book naming: book names like `ETS 2026` are slugged to lowercase with underscores (`ets_2026`), and every extracted question is tagged with `"book"` and `"test"` fields.

### Running tests

```
uv run pytest extractor/tests
```

# ETS Reading Extractor Agent

## Purpose

Extract structured content (exams, parts, questions, paragraphs, answers) from ETS TOEIC
practice books (PDF) into per-exam JSON resources, along with page images for later preview.

## Overview

The agent is a 4-node pipeline:

```
PDF ──► [0. Init] ──► [1. Extract] ──► [2. Aggregate] ──► [3. Export] ──► resources/<book_slug>/
        (pure code /     (LLM, batched,      (pure code)        (pure code)
         PDF rasterize)   parallel)
```

| Node | Technique | Concurrency |
|---|---|---|
| Init | Deterministic code / PDF rasterization | Single pass, up front |
| Extract | LLM (Gemini) per batch, reading page images already rasterized by Init | Parallel across batches |
| Aggregate | Deterministic code | Single pass |
| Export | Deterministic code | Single pass |

---

## 0. Init Node

Pure code — no LLM calls. Prepares everything downstream nodes need from the raw PDF, once,
before any LLM calls happen:

1. **Copy source file** — copies the input PDF into `resources/<book_slug>/<source>.pdf`, the
   book's own output directory (see [Final Output Layout](#final-output-layout)). All
   subsequent nodes operate on this copy, not the original path the CLI was given.
2. **Rasterize to page images** — converts every page of the (copied) PDF to a JPEG once and
   saves it to `resources/<book_slug>/images/page_NNNN.jpg`. This replaces converting pages to
   images from then on: the Extract node reads each batch's pages back from these saved files
   instead of re-rasterizing (and instead of holding whole-book image bytes in memory), and the
   Export node's image output is already in place by the time it runs.

**Output of this node:** the copied PDF path, the images directory, and the book's total page
count — inputs the Extract node needs to build batches.

---

## 1. Extract Node

**Input:** the page images written by the Init node, split into overlapping batches —
**10 pages per batch, 1-page overlap** (e.g. batch 1 = pages 1–10, batch 2 = pages 10–19,
batch 3 = pages 19–28, ...). The overlap page is included in both neighboring batches so
content split across a page boundary (e.g. a question that starts on page 10 and continues on
page 11) is not lost by either batch; the aggregate node dedupes it.

**Processing:** each batch's page images are read from disk and sent to an LLM independently
and **in parallel**. The LLM extracts whatever of the following is present on each page — none
of these are guaranteed to appear on every page:

### 1. `metadata`
Per-page markers for exam and part boundaries.

```jsonc
{
  "metadata": {
    "exams": [{ "name": "Test 1", "exam_id": "test_1", "rel_start_page": 1 }],
    "parts":  [{ "part_id": 5, "rel_start_page": 1 }]
  }
}
```

- `exams[]`: detected exam/test boundary. `rel_start_page` is the page **relative to the
  batch** (1-indexed within the batch, not the absolute PDF page). A test's title page is
  usually a near-blank page containing only the test name (e.g. "Test 1"); the following
  page starts the first part's questions.
- `exam_id`: **slug of `name`** — lowercase, spaces → underscores (`"Test 1"` →
  `"test_1"`). This is the canonical identifier used everywhere downstream (question/
  paragraph grouping, answer-key matching, export filenames); `name` is kept only as the
  human-readable label.
- `parts[]`: detected TOEIC part boundary (`part_id` — e.g. 5, 6, 7). Same
  `rel_start_page` convention.

### 2. `questions`
```jsonc
{
  "questions": [
    {
      "question_id": 101,
      "question": "...",
      "options": { "A": "...", "B": "...", "C": "...", "D": "..." },
      "rel_page": 3
    }
  ]
}
```
One entry per question found on the page. `question_id` is the printed question number
(globally unique per book, per TOEIC numbering). `rel_page` uses the same batch-relative
convention as above.

### 3. `paragraphs`
Reading-passage text associated with one or more questions (Part 6/7).
```jsonc
{
  "paragraphs": [
    {
      "paragraph": "... markdown text ...",
      "rel_page": 5,
      "related_question_ids": [147, 148, 149, 150]
    }
  ]
}
```
`paragraph` is stored as markdown to preserve structure (headings, emails, lists, tables)
found in reading passages. `related_question_ids` links the passage to the questions it
answers, letting the aggregate node associate them without needing the paragraph to sit on
the same page as its questions.

### 4. `answers`
Only present in the batches covering the answer-key pages, typically the last chunk(s) of
the book.
```jsonc
{
  "answers": [
    {
      "exam_id": "test_1",
      "answers": { "101": "B", "102": "A", "...": "..." }
    }
  ]
}
```
`exam_id` here must match the slug produced for the same exam in `metadata.exams[].exam_id`
— this is how the aggregate node joins an answer key back to its exam without relying on
page ranges (answer-key pages sit outside any exam's question-page range).

**Output of this node:** one raw extraction result per batch (batch index, absolute page
range, and the 4 fields above). Batches run independently, so results are unordered and may
contain duplicate items on the overlap page — resolved in aggregation.

---

## 2. Aggregate Node

Pure code — no LLM calls. Consumes all batch results and produces one normalized document
per exam. Two steps:

### Step 1 — Aggregate metadata / resolve absolute pages

- Convert every `rel_start_page` / `rel_page` to an absolute book page (`page`) using the
  batch's known absolute start offset: `page = batch.abs_start_page + rel_page - 1`.
- On the overlap page, the same event may be reported by two adjacent batches; dedupe by
  `(type, absolute page, identity)` — e.g. same `exam.exam_id` + same page, or same
  `question_id`.
- Once all `exams[]` and `parts[]` are on absolute pages, sort them to get each entry's
  **effective page range**: an exam/part's range runs from its `page` up to (but not
  including) the `page` of the next exam/part of the same kind.

**Output of Step 1** — flat, sorted lists of exams and parts on absolute pages, used as the
lookup tables Step 2 matches questions/paragraphs against (and later written out as
`metadata.json` by the export node):

```jsonc
{
  "exams": [
    { "exam_id": "test_1", "name": "Test 1", "page": 3 },
    { "exam_id": "test_2", "name": "Test 2", "page": 118 }
  ],
  "parts": [
    { "part_id": 5, "page": 4,   "exam_id": "test_1" },
    { "part_id": 6, "page": 8,   "exam_id": "test_1" },
    { "part_id": 7, "page": 12,  "exam_id": "test_1" },
    { "part_id": 5, "page": 119, "exam_id": "test_2" }
  ]
}
```

`parts[].exam_id` is resolved here too (same interval rule against `exams[]`) so Step 2 can
scope a question's part lookup to its exam without redoing exam resolution per item.

### Step 2 — Group questions & paragraphs by part / exam

For every question and paragraph (now on absolute pages):

- **exam_id**: taken from the `exam_id` of the exam whose range contains the item's page
  (`exam.page <= item.page < next_exam.page`) — already a slug from the extract node, no
  re-slugging needed here.
- **part_id**: the part whose range contains the item's page, using the same
  interval rule, scoped within the item's exam.
- **Answer mapping**: join `answers[exam_id].answers[question_id]` onto the matching
  question by `question_id`.
- **Paragraph linkage**: for each paragraph, assign a `paragraph_id` local to its part
  (e.g. incrementing per part, not global), then set `paragraph_id` on every question whose
  `question_id` appears in the paragraph's `related_question_ids`.

**Output of this node** — one aggregated object per exam:

```jsonc
{
  "exam_id": "test_1",
  "name": "Test 1",
  "questions": [
    {
      "question_id": 147,
      "question": "...",
      "options": { "A": "...", "B": "...", "C": "...", "D": "..." },
      "answer": "B",
      "part_id": 7,
      "paragraph_id": 3,         // nullable — null for Part 5 style standalone questions
      "page": 118                // absolute book page, carried from Step 1 — used for preview (pairs with images/page_0118.jpg)
    }
  ],
  "paragraphs": [
    {
      "paragraph_id": 3,
      "paragraph": "... markdown ...",
      "related_question_ids": [147, 148, 149, 150],
      "part_id": 7
    }
  ]
}
```

Items that cannot be resolved to a known exam/part range (e.g. extraction noise, cover
pages) are dropped or flagged for review rather than silently mis-assigned — the interval
match must be exact, not "closest".

---

## 3. Export Node

Writes the aggregated results to disk under the book's resource folder. The source PDF and
page images were already written by the [Init Node](#0-init-node), so this node only writes
the extraction result:

```
resources/<book_slug>/
  metadata.json           ← book + exam + part metadata (from aggregate Step 1)
  exams/
    test_1.json            ← one file per exam, filename = <exam_id>.json
    test_2.json
    ...
```

Each `exams/<slug>.json` holds the full aggregated object for that exam (questions +
paragraphs, as produced by the aggregate node).

Filenames under `images/` are zero-padded to 4 digits (`page_<n>` up to 4 digits) to keep
lexicographic and numeric ordering identical — see the Init Node for how they're produced.

---

## Final Output Layout

```
resources/<book_slug>/
  metadata.json
  <source>.pdf
  exams/
    test_1.json
    test_2.json
  images/
    page_0001.jpg
    page_0002.jpg
    ...
```

## Partial Extraction Mode

Besides extracting a whole book in one run, the agent supports extracting only a **page
range** — e.g. because only that range needs a fix, or because the full book hasn't finished
extracting yet. There are two variants, each its own `BaseAgent`, since the two cases start
from different inputs and need different Init/Export behavior even though they share the same
Extract and Aggregate logic:

```
New source, new partial run:
PDF ──► [Init] ──► [Partial Extract] ──► [Aggregate] ──► [Export] ──► resources/<book_slug>/
        (same as        (selected range +
         full mode)       answers-only tail)

Resume an existing, incomplete book_slug:
book_slug ──► [Partial Init] ──► [Partial Extract] ──► [Aggregate] ──► [Partial Export]
              (load metadata/       (selected range          (seeded with        (merge into
               exams from disk,      only — no answer          previously          resources/<slug>/,
               no PDF touched)       re-extraction)             known answers)      override by exam_id)
```

| Agent | Nodes | Entry point |
|---|---|---|
| `ETSReadingPartialExtractionAgent` | `InitNode → PartialExtractNode → AggregateNode → ExportNode` | `agent.run_partial(...)`, CLI `extract-reading-partial` |
| `ETSReadingResumeExtractionAgent` | `PartialInitNode → PartialExtractNode → AggregateNode → PartialExportNode` | `agent.run_resume(...)`, CLI `resume-extract-reading` |

Both variants add `extract_start_page` / `extract_end_page` to `ExtractorState` — the
(inclusive, 1-indexed) page range to (re-)extract this run.

### Why two agents instead of one with a mode flag

The two cases genuinely differ at three of the four steps — what Init has available (a fresh
PDF vs. a slug already on disk), whether Extract needs to also find answers, and what Export
must do with the result (write fresh vs. merge into existing data) — so branching a single
pipeline on a mode flag would push `if partial: ...` checks into nodes that are otherwise pure
and reusable. Instead, only the step that's genuinely new gets a new node; steps whose logic is
identical (or a strict superset, parameterized) are reused or extended in place:

- **Init** — the new-source case reuses `InitNode` unchanged (still rasterizes every page: the
  agent doesn't know ahead of time which pages the *next* partial run might need, so raster
  everything once, as always). The resume case needs fundamentally different behavior — read
  state back from disk instead of touching the PDF at all — so it's a new node,
  `PartialInitNode`.
- **Extract** — both variants only need to change *which pages* get batched (and, in the
  new-source case, whether an answers-only tail batch is appended), which is a parameterization
  of the existing batch-building logic, not a different pipeline step. `PartialExtractNode`
  extends `ExtractNode`, reusing its batching, concurrency, and rate-limiting machinery.
- **Aggregate** — unchanged for both. The one gap a partial run creates — the resumed run's
  batches never touch the answer-key pages, so it can't resolve `answer` on its own — is closed
  by a small, backward-compatible addition: `AggregateNode` merges in `state["seed_answers"]`
  (populated by `PartialInitNode` from the previously persisted `metadata.json`) before
  grouping, a no-op when absent.
- **Export** — the new-source case reuses `ExportNode` unchanged: this run *is* the book's
  first (partial) extraction result, so there's nothing to merge with. The resume case must
  merge into what's already on disk instead of overwriting it, so it's a new node,
  `PartialExportNode`.

### Partial Init Node (`PartialInitNode`)

Pure code — no LLM, no PDF access. Loads what a prior `InitNode`/`PartialExportNode` run
already persisted under `resources/<book_slug>/`:

- `metadata.json` → `existing_metadata` (also seeds `total_pages` and `seed_answers`).
- `exams/*.json` → `existing_exams`.
- `images/` and `<source>.pdf` paths are resolved (not re-read/re-rasterized) so the Extract
  node can read the same page images the original Init node produced.

Raises if `book_slug` doesn't exist under `resources_dir` — resuming requires a prior run to
have completed at least Init + Export once.

### Partial Extract Node (`PartialExtractNode`)

Extends `ExtractNode`. Builds batches only over `extract_start_page..extract_end_page` (same
10-page/1-page-overlap batching as full mode, just scoped to the range) instead of
`1..total_pages`.

When constructed with `extract_answers=True` (new-source case only — the resume case passes
`extract_answers=False` since answers were already extracted in a prior run), also appends a
trailing batch (or batches) covering the last `ANSWER_TAIL_PAGES` (10) pages of the book,
tagged `kind: "answers_only"` and routed to a separate, answers-only LLM prompt
(`EXTRACT_ANSWERS_ONLY_INSTRUCTIONS`) that reports only the `answers` field. Skipped entirely
when the selected range already reaches into that tail, to avoid a redundant LLM call over
pages the main batches already cover.

### Partial Export Node (`PartialExportNode`)

Pure code. Instead of writing `state["metadata"]`/`state["exams"]` straight to disk (which
would erase every exam this run didn't touch), it merges:

- `metadata.exams` and `metadata.answers`: `existing_metadata` as the base, this run's
  `metadata` overlaid on top (by `exam_id`, and per-question for answers) — new exams are
  added, previously-known exams/answers not touched by this run are kept, and exams re-detected
  this run are overridden.
- `exams/*.json`: only the exam files this run actually (re-)extracted are written — a new
  `exam_id` creates a new file, an existing one is overridden; every other exam file already on
  disk is left untouched.

The merged, full-book `metadata.json` is written back so the book's persisted state always
reflects everything extracted so far, across every partial run.

---

## Design Notes

- **Why a separate Init node instead of rasterizing inside Extract:** rasterizing the whole
  book once up front and saving pages to disk means each parallel Extract batch just reads its
  slice of already-rasterized JPEGs back from disk, instead of every batch (or worse, every
  retry) re-invoking the PDF renderer and holding decoded page images in memory. It also
  guarantees the `images/` preview assets and the copied source PDF exist before any LLM calls
  are made, so a partial/failed Extract run still leaves usable preview output behind.
- **Why overlap batches by 1 page:** questions, paragraphs, and metadata markers can span a
  page boundary; a naive non-overlapping split would silently truncate content that starts
  near the bottom of one batch's last page. The aggregate node's dedupe step is what makes
  the overlap safe rather than duplicating data downstream.
- **Why keep extraction (LLM) and aggregation (code) as separate nodes:** the LLM step
  yields unstructured-but-typed output per page; all cross-page logic (page arithmetic,
  range containment, answer joins) is deterministic and cheaper/more reliable in plain code
  than asking an LLM to reason across a whole book at once.
- **Why `rel_start_page` / `rel_page` instead of absolute pages at extraction time:** each
  batch is processed independently and in parallel without knowledge of the full book's
  layout; only the orchestrator (aggregate node) knows each batch's absolute offset, so
  page numbers are resolved once, centrally, instead of duplicating that context into every
  LLM call.

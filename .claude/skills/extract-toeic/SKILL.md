---
name: extract-toeic
description: Run the full TOEIC PDF extraction pipeline — OCR, structure discovery, question extraction, answer correlation, and save JSON. Invoke with /extract-toeic <pdf_path> [book name].
allowed-tools: mcp__toeic-tools__get_pdf_info, mcp__toeic-tools__init_book, mcp__toeic-tools__ocr_pages, mcp__toeic-tools__save_page_images, mcp__toeic-tools__read_page_text, mcp__toeic-tools__read_pages_text, mcp__toeic-tools__gemini_extract_parallel, mcp__toeic-tools__gemini_extract, mcp__toeic-tools__finalize_test, mcp__toeic-tools__merge_and_validate
---

Extract a TOEIC PDF into structured JSON using the 5-phase pipeline below.

Arguments: `$ARGUMENTS` (format: `<pdf_path> [book name]`)

Parse arguments:
- First token ending in `.pdf` → `pdf_path`
- Remaining text → `book` name (ask if not provided)

---

## Phase 0 — PDF Info + Book Init
```
get_pdf_info(pdf_path)         →  total_pages
init_book(pdf_path, book)      →  copies PDF, creates metadata.json
```

## Phase 1 — OCR All Pages
```
ocr_pages(pdf_path, 1, total_pages, book=book)
```
Cache-first — already-processed pages are skipped automatically.
Also saves page images to `resources/<book_slug>/images/`.

## Phase 2 — Structure Discovery
```
read_pages_text([1..5], book)           →  identify parts, question numbering
read_pages_text([last 30 pages], book)  →  locate answer key pages
```
Build structure map: `{question_pages: {start, end}, answer_pages: [...]}`

## Phase 3 — Extract Questions (parallel)
Split question pages into batches of ~10 pages:
```
read_pages_text([all question pages], book)
gemini_extract_parallel(batches, "extract_questions", max_workers=4)
```

## Phase 4 — Extract Answer Key
```
read_pages_text(answer_pages, book)
gemini_extract(pages_text, "extract_answers")
```

## Phase 5 — Finalize and Save
```
finalize_test(
    questions_source=<path or inline list>,
    answer_key=<dict from Phase 4>,
    output_filename="testN_final.json",
    test_num=N,
    book=book
)
```
Output saved to `resources/<book_slug>/tests/testN_final.json`.

---

**Always confirm book name before starting. Never proceed without it.**

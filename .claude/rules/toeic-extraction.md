---
paths:
  - "extractor/**"
  - "resources/**"
---

# TOEIC Extraction Pipeline

## Output Structure (per book)
```
resources/<book_slug>/
  raw_text/          ← OCR cache (page_XXXX.txt)
  images/            ← page JPEGs (page_XXXX.jpg)
  tests/             ← final JSON (testN_final.json)
  metadata.json      ← book info
  <source>.pdf       ← copy of source PDF
```

## MCP Tools Reference

| Tool | Purpose |
|------|---------|
| `get_pdf_info` | Get total_pages |
| `init_book` | Copy PDF + create metadata.json |
| `ocr_pages` | OCR with cache-first, parallel |
| `save_page_images` | Save page JPEGs, cache-first |
| `read_page_text` / `read_pages_text` | Read cached OCR text |
| `gemini_extract_parallel` | Parallel batch extraction |
| `gemini_extract` | Single extraction (answer key) |
| `finalize_test` | Merge + apply answers + save JSON |
| `merge_and_validate` | Validate question completeness |

## Book Naming
- Always confirm book name before extraction (e.g. "ETS 2026", "ETS 2024")
- Slug: lowercase, spaces → underscores (`ETS 2026` → `ets_2026`)
- Output path: `resources/<book_slug>/tests/testN_final.json`
- Every question gets `"book"` and `"test"` fields

## finalize_test — key rules
- `questions_source`: file path (from auto-save) OR inline list
- `book`: always pass — drives output directory + field tagging
- `output_filename`: use pattern `testN_final.json`

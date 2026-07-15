import json
import os
import re
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from fastmcp import FastMCP
from extractor.vision import (
    get_pdf_info as _get_pdf_info,
    ocr_pages as _ocr_pages,
    save_page_images as _save_page_images,
)
from extractor.gemini import gemini_analyze as _gemini_analyze, gemini_extract as _gemini_extract

load_dotenv(Path(__file__).resolve().parent.parent / "envs" / "extractor.env")

mcp = FastMCP("toeic-tools")

OUTPUT_DIR = Path("resources")


def _book_slug(book: str) -> str:
    return book.lower().replace(" ", "_")


def _raw_text_dir(book: str) -> Path:
    if book:
        return OUTPUT_DIR / _book_slug(book) / "raw_text"
    return OUTPUT_DIR / "raw_text"


def _images_dir(book: str) -> Path:
    if book:
        return OUTPUT_DIR / _book_slug(book) / "images"
    return OUTPUT_DIR / "images"


def _build_page_map(raw_text_dir: Path) -> dict[int, int]:
    """Scan cached OCR page files and return {question_number: page_num}.
    Uses the first page where each question number pattern appears."""
    q_pattern = re.compile(r"^\s*(1\d{2}|200)\s*[.)]\s", re.MULTILINE)
    page_map: dict[int, int] = {}
    for txt_file in sorted(raw_text_dir.glob("page_*.txt")):
        page_num = int(txt_file.stem.split("_")[1])
        text = txt_file.read_text(encoding="utf-8", errors="ignore")
        for m in q_pattern.finditer(text):
            qn = int(m.group(1))
            if qn not in page_map:  # first occurrence wins
                page_map[qn] = page_num
    return page_map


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
def init_book(pdf_path: str, book: str, total_tests: int = 10, description: str = "") -> dict:
    """Copy source PDF into the book folder and create metadata.json.
    Call this once before starting extraction for a new book.
    book: e.g. 'ETS 2026' — creates resources/ets_2026/ with the PDF and metadata.json."""
    import pdfplumber
    src = Path(pdf_path)
    if not src.exists():
        return {"error": f"file not found: {pdf_path}"}

    slug = _book_slug(book)
    book_dir = OUTPUT_DIR / slug
    book_dir.mkdir(parents=True, exist_ok=True)

    dst = book_dir / src.name
    if not dst.exists():
        shutil.copy2(src, dst)

    with pdfplumber.open(src) as pdf:
        total_pages = len(pdf.pages)

    metadata = {
        "book": book,
        "slug": slug,
        "total_tests": total_tests,
        "source_pdf": src.name,
        "total_pages": total_pages,
        "description": description,
        "created_at": str(date.today()),
    }
    meta_path = book_dir / "metadata.json"
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "book_dir": str(book_dir.resolve()),
        "pdf_copied": str(dst.resolve()),
        "metadata": metadata,
    }


@mcp.tool()
def save_page_images(pdf_path: str, start_page: int, end_page: int, book: str = "", max_workers: int = 8) -> dict:
    """Convert PDF pages to JPEG and save to resources/<book_slug>/images/. Cache-first.
    Use to backfill images for books extracted before this feature was added,
    or to pre-generate images independently of OCR.
    book: e.g. 'ETS 2026'"""
    return _save_page_images(
        pdf_path, start_page, end_page,
        images_dir=str(_images_dir(book)),
        max_workers=max_workers,
    )


@mcp.tool()
def get_pdf_info(pdf_path: str) -> dict:
    """Return total page count and resolved path for a PDF file."""
    return _get_pdf_info(pdf_path)


@mcp.tool()
def ocr_pages(pdf_path: str, start_page: int, end_page: int, max_workers: int = 8, book: str = "") -> dict:
    """OCR a range of PDF pages using Google Vision REST API. Cache-first: skips already-processed pages.
    book: e.g. 'ETS 2026' — determines cache dirs (resources/ets_2026/raw_text/, resources/ets_2026/images/)."""
    return _ocr_pages(
        pdf_path, start_page, end_page, _vision_key(),
        max_workers=max_workers,
        raw_text_dir=str(_raw_text_dir(book)),
        images_dir=str(_images_dir(book)),
    )


@mcp.tool()
def read_page_text(page_num: int, book: str = "") -> dict:
    """Read cached OCR text for a single page. Returns {page, text, cached}. Does not trigger re-OCR.
    book: e.g. 'ETS 2026' — must match the book used during ocr_pages."""
    cache_file = _raw_text_dir(book) / f"page_{page_num:04d}.txt"
    if not cache_file.exists():
        return {"page": page_num, "text": "", "cached": False}
    return {"page": page_num, "text": cache_file.read_text(encoding="utf-8"), "cached": True}


@mcp.tool()
def read_pages_text(page_nums: list[int], book: str = "") -> dict:
    """Read cached OCR text for multiple pages. Returns {pages: {str(num): {text, cached}}}.
    book: e.g. 'ETS 2026' — must match the book used during ocr_pages."""
    pages = {}
    for n in page_nums:
        r = read_page_text(n, book=book)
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
def gemini_extract_parallel(batches: list[dict], task: str, max_workers: int = 4) -> dict:
    """Extract questions/answers from multiple page batches in parallel.
    Each batch is a pages_text dict. Returns {results: [{batch_index, questions}], errors: [{batch_index, error}]}.
    All results are collected in memory before returning — no file conflicts."""
    api_key = _gemini_key()
    results: list[dict] = []
    errors: list[dict] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_gemini_extract, batch, task, api_key): i
            for i, batch in enumerate(batches)
        }
        for future in as_completed(futures):
            batch_index = futures[future]
            try:
                result = future.result()
                if result.get("parse_error"):
                    errors.append({"batch_index": batch_index, "error": result["parse_error"]})
                else:
                    results.append({"batch_index": batch_index, "questions": result["data"]})
            except Exception as e:
                errors.append({"batch_index": batch_index, "error": str(e)})

    results.sort(key=lambda r: r["batch_index"])
    return {"results": results, "errors": errors}


@mcp.tool()
def merge_and_validate(results: list, expected_start: int, expected_end: int) -> dict:
    """Merge parallel extraction results, deduplicate by question_number, and validate completeness.
    Returns {questions, missing, incomplete, ok}."""
    all_questions: list[dict] = []
    for batch in results:
        all_questions.extend(batch.get("questions", []))

    # Deduplicate — keep the most complete version (most non-null fields)
    seen: dict[int, dict] = {}
    for q in all_questions:
        qn = q.get("question_number")
        if qn is None:
            continue
        if qn not in seen:
            seen[qn] = q
        else:
            existing_score = sum(1 for v in seen[qn].values() if v is not None)
            new_score = sum(1 for v in q.values() if v is not None)
            if new_score > existing_score:
                seen[qn] = q

    merged = sorted(seen.values(), key=lambda q: q.get("question_number", 9999))

    expected_nums = set(range(expected_start, expected_end + 1))
    missing = sorted(expected_nums - set(seen.keys()))

    incomplete = []
    for q in merged:
        issues = []
        if not q.get("question_text"):
            issues.append("missing question_text")
        opts = q.get("options") or {}
        for letter in ("A", "B", "C", "D"):
            if not opts.get(letter):
                issues.append(f"missing option {letter}")
        if issues:
            incomplete.append({"question_number": q["question_number"], "issues": issues})

    return {
        "questions": merged,
        "missing": missing,
        "incomplete": incomplete,
        "ok": len(missing) == 0 and len(incomplete) == 0,
    }


@mcp.tool()
def health_check() -> dict:
    """Check connectivity to Google Vision and Gemini APIs. Returns status for each service."""
    import base64
    import httpx
    import google.generativeai as genai

    results: dict = {}

    # --- Google Vision ---
    try:
        key = _vision_key()
        # Minimal 1x1 white JPEG to test auth without OCR cost
        white_1x1 = (
            "/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8U"
            "HRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgN"
            "DRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIy"
            "MjIyMjL/wAARCAABAAEDASIAAhEBAxEB/8QAFgABAQEAAAAAAAAAAAAAAAAABgUEB"
            "/8QAHhAAAgIDAQEBAAAAAAAAAAAAAQIDBAUREiEx/8QAFAEBAAAAAAAAAAAAAAAAAAAAAP"
            "/8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAwDAQACEQMRAD8Asy1rjutijFJFGRjknGM"
            "nH1Hmf//Z"
        )
        payload = {
            "requests": [{
                "image": {"content": white_1x1},
                "features": [{"type": "DOCUMENT_TEXT_DETECTION", "maxResults": 1}],
            }]
        }
        resp = httpx.post(
            f"https://vision.googleapis.com/v1/images:annotate?key={key}",
            json=payload,
            timeout=10,
        )
        if resp.status_code == 200:
            results["google_vision"] = {"status": "ok", "http_status": 200}
        elif resp.status_code == 400:
            # 400 with a proper error body means auth passed, request was just malformed
            results["google_vision"] = {"status": "ok", "http_status": 400, "note": "auth passed"}
        else:
            results["google_vision"] = {"status": "error", "http_status": resp.status_code, "body": resp.text[:200]}
    except RuntimeError as e:
        results["google_vision"] = {"status": "error", "error": str(e)}
    except Exception as e:
        results["google_vision"] = {"status": "error", "error": str(e)}

    # --- Gemini ---
    try:
        key = _gemini_key()
        genai.configure(api_key=key)
        model = genai.GenerativeModel("gemini-2.5-flash")
        resp = model.generate_content("Reply with the single word: ok")
        results["gemini"] = {"status": "ok", "response_preview": resp.text[:50].strip()}
    except RuntimeError as e:
        results["gemini"] = {"status": "error", "error": str(e)}
    except Exception as e:
        results["gemini"] = {"status": "error", "error": str(e)}

    overall = "ok" if all(v["status"] == "ok" for v in results.values()) else "degraded"
    return {"overall": overall, "services": results}


@mcp.tool()
def finalize_test(
    questions_source: str | list,
    answer_key: dict,
    output_filename: str,
    test_num: int,
    book: str = "",
) -> dict:
    """Merge extraction results, apply answer key, and save final JSON — no manual Python needed.

    questions_source: file path (str) from gemini_extract_parallel auto-save OR inline list.
      - If a path whose JSON has a top-level 'results' key → gemini_extract_parallel format:
        flattens results[i].questions automatically.
      - Otherwise treated as a plain list of question dicts.
    answer_key: {"101": "B", "102": "A", ...}
    output_filename: saved to resources/<book_slug>/<name> when book is set, else resources/<name>.
    test_num: written as the "test" field on every question.
    book: e.g. "ETS 2026" — written as the "book" field and used as output subdirectory.
    Returns {saved_to, total, applied, missing_answers, ok}.
    """
    # 1. Load questions
    if isinstance(questions_source, str):
        raw = json.loads(Path(questions_source).read_text(encoding="utf-8"))
        if isinstance(raw, dict) and "results" in raw:
            # gemini_extract_parallel output
            all_qs: list[dict] = []
            for batch in raw["results"]:
                all_qs.extend(batch.get("questions", []))
        else:
            all_qs = raw  # plain list
    else:
        all_qs = list(questions_source)

    # 2. Deduplicate — keep most complete (most non-null fields)
    seen: dict[int, dict] = {}
    for q in all_qs:
        qn = q.get("question_number")
        if qn is None:
            continue
        if qn not in seen:
            seen[qn] = q
        else:
            if sum(v is not None for v in q.values()) > sum(v is not None for v in seen[qn].values()):
                seen[qn] = q

    merged = sorted(seen.values(), key=lambda q: q.get("question_number", 9999))

    # 3. Build page map from raw_text cache (regex scan — no Gemini needed)
    page_map = _build_page_map(_raw_text_dir(book))

    # 4. Apply answer key + tag test/book/page
    applied = 0
    missing_answers: list[int] = []
    for q in merged:
        qn_int = q.get("question_number")
        qn = str(qn_int or "")
        if qn in answer_key:
            q["correct_answer"] = answer_key[qn]
            applied += 1
        else:
            missing_answers.append(qn_int)
        q["test"] = test_num
        if book:
            q["book"] = book
        if qn_int in page_map:
            q["page"] = page_map[qn_int]

    # 5. Resolve output path — use book slug/tests/ subdirectory when book is set
    if Path(output_filename).is_absolute():
        out_path = Path(output_filename)
    elif book:
        out_path = OUTPUT_DIR / _book_slug(book) / "tests" / output_filename
    else:
        out_path = OUTPUT_DIR / output_filename
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "saved_to": str(out_path.resolve()),
        "total": len(merged),
        "applied": applied,
        "missing_answers": missing_answers,
        "ok": len(missing_answers) == 0,
    }


@mcp.tool()
def save_output(data: list | dict | str, filename: str) -> dict:
    """Save data to resources/<filename> or an absolute path. Returns {saved_to, items}."""
    if isinstance(data, str):
        data = json.loads(data)
    out_path = Path(filename) if Path(filename).is_absolute() else OUTPUT_DIR / filename
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"saved_to": str(out_path.resolve()), "items": len(data)}


if __name__ == "__main__":
    mcp.run()

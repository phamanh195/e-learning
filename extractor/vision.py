import base64
import io
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx
import pdfplumber
from pdf2image import convert_from_path

VISION_URL = "https://vision.googleapis.com/v1/images:annotate"
PDF_DPI = 300
JPEG_QUALITY = 85


def get_pdf_info(pdf_path: str) -> dict:
    path = Path(pdf_path)
    if not path.exists():
        return {"error": f"file not found: {pdf_path}"}
    with pdfplumber.open(path) as pdf:
        return {"total_pages": len(pdf.pages), "pdf_path": str(path.resolve())}


def _page_to_jpeg_bytes(image: object) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=JPEG_QUALITY)
    return buf.getvalue()


def _page_to_jpeg_b64(image: object) -> str:
    return base64.b64encode(_page_to_jpeg_bytes(image)).decode()


def _ocr_image_b64(b64: str, api_key: str, client: httpx.Client | None = None) -> str:
    payload = {
        "requests": [{
            "image": {"content": b64},
            "features": [{"type": "DOCUMENT_TEXT_DETECTION"}],
        }]
    }
    if client is not None:
        resp = client.post(f"{VISION_URL}?key={api_key}", json=payload)
    else:
        resp = httpx.post(f"{VISION_URL}?key={api_key}", json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()["responses"][0].get("fullTextAnnotation", {}).get("text", "")


def _ocr_one_page(
    pdf_path: str,
    page_num: int,
    api_key: str,
    client: httpx.Client,
    images_dir: Path | None = None,
) -> tuple[int, str]:
    """Convert a single PDF page to JPEG, optionally save the image, then OCR it."""
    images = convert_from_path(pdf_path, dpi=PDF_DPI, first_page=page_num, last_page=page_num)
    img = images[0]

    if images_dir is not None:
        img_path = images_dir / f"page_{page_num:04d}.jpg"
        if not img_path.exists():
            img_path.write_bytes(_page_to_jpeg_bytes(img))

    b64 = _page_to_jpeg_b64(img)
    text = _ocr_image_b64(b64, api_key, client)
    return page_num, text


def save_page_images(
    pdf_path: str,
    start_page: int,
    end_page: int,
    images_dir: str,
    max_workers: int = 8,
) -> dict:
    """Convert PDF pages to JPEG and save to images_dir. Cache-first: skips existing files."""
    out = Path(images_dir)
    out.mkdir(parents=True, exist_ok=True)

    all_pages = list(range(start_page, end_page + 1))
    cached = [n for n in all_pages if (out / f"page_{n:04d}.jpg").exists()]
    uncached = [n for n in all_pages if n not in set(cached)]

    failed: list[int] = []

    def _save_one(page_num: int) -> int:
        imgs = convert_from_path(pdf_path, dpi=PDF_DPI, first_page=page_num, last_page=page_num)
        (out / f"page_{page_num:04d}.jpg").write_bytes(_page_to_jpeg_bytes(imgs[0]))
        return page_num

    if uncached:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {pool.submit(_save_one, n): n for n in uncached}
            for future in as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    failed.append(futures[future])
                    print(f"[WARN] image save failed for page {futures[future]}: {e}", flush=True)

    return {
        "saved": len(uncached) - len(failed),
        "skipped": len(cached),
        "failed": failed,
        "images_dir": str(out.resolve()),
    }


def ocr_pages(
    pdf_path: str,
    start_page: int,
    end_page: int,
    api_key: str,
    max_workers: int = 8,
    raw_text_dir: str = "resources/raw_text",
    images_dir: str = "",
) -> dict:
    """OCR pages in parallel using a thread pool. Cache-first: skips already-processed pages.
    If images_dir is set, saves each page JPEG alongside OCR (also cache-first)."""
    output_raw = Path(raw_text_dir)
    output_raw.mkdir(parents=True, exist_ok=True)
    img_out = Path(images_dir) if images_dir else None
    if img_out:
        img_out.mkdir(parents=True, exist_ok=True)

    failed_pages: list[int] = []
    saved_files: list[str] = []

    all_pages = list(range(start_page, end_page + 1))
    cached, uncached = [], []
    for page_num in all_pages:
        (cached if (output_raw / f"page_{page_num:04d}.txt").exists() else uncached).append(page_num)

    for page_num in cached:
        saved_files.append(str(output_raw / f"page_{page_num:04d}.txt"))

    if uncached:
        with httpx.Client(timeout=30) as client:
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                futures = {
                    pool.submit(_ocr_one_page, pdf_path, n, api_key, client, img_out): n
                    for n in uncached
                }
                for future in as_completed(futures):
                    page_num = futures[future]
                    cache_file = output_raw / f"page_{page_num:04d}.txt"
                    try:
                        _, text = future.result()
                        cache_file.write_text(text, encoding="utf-8")
                        saved_files.append(str(cache_file))
                    except Exception as e:
                        cache_file.write_text("", encoding="utf-8")
                        failed_pages.append(page_num)
                        print(f"[WARN] OCR failed for page {page_num}: {e}", flush=True)

    return {
        "pages_processed": len(uncached) - len(failed_pages),
        "pages_skipped": len(cached),
        "failed_pages": failed_pages,
        "saved_files": sorted(saved_files),
    }

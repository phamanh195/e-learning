"""Build a small sample PDF from resources/ets_2026/READING.pdf for the ETS reading extractor
integration test: pages 1-29 (first exam) plus 300-304 (answer keys near the end).

Run manually whenever the fixture needs regenerating:
    uv run python -m tests.integrations.agents.ets_reading_extractor.build_sample_pdf
"""

from pathlib import Path

from pypdf import PdfReader, PdfWriter

TEST_DIR = Path(__file__).resolve().parent
REPO_ROOT = TEST_DIR.parents[4]
SOURCE_PDF = REPO_ROOT / "resources" / "ets_2026" / "READING.pdf"
OUTPUT_PDF = TEST_DIR / "fixtures" / "reading_sample.pdf"

PAGE_RANGES = [(1, 29), (300, 304)]


def build_sample_pdf() -> Path:
    reader = PdfReader(SOURCE_PDF)
    writer = PdfWriter()
    for start, end in PAGE_RANGES:
        for page_num in range(start, end + 1):
            writer.add_page(reader.pages[page_num - 1])

    OUTPUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PDF.open("wb") as f:
        writer.write(f)
    return OUTPUT_PDF


if __name__ == "__main__":
    path = build_sample_pdf()
    print(f"Wrote {path}")

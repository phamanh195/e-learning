import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from extractor.vision import get_pdf_info, ocr_pages, _page_to_jpeg_b64, _ocr_image_b64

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
    with patch("extractor.vision.httpx.post") as mock_post:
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
    with patch("extractor.vision.httpx.post") as mock_post:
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

    with patch("extractor.vision.convert_from_path") as mock_convert:
        result = ocr_pages("/fake.pdf", 1, 1, api_key="key", raw_text_dir=str(raw_dir))

    mock_convert.assert_not_called()
    assert result["pages_skipped"] == 1
    assert result["pages_processed"] == 0
    assert result["failed_pages"] == []


def test_ocr_pages_processes_uncached_page(tmp_path):
    raw_dir = tmp_path / "output" / "raw_text"
    raw_dir.mkdir(parents=True)

    fake_image = MagicMock()
    with patch("extractor.vision.convert_from_path", return_value=[fake_image]):
        with patch("extractor.vision._page_to_jpeg_b64", return_value="b64data"):
            with patch("extractor.vision._ocr_image_b64", return_value="page text"):
                result = ocr_pages("/fake.pdf", 5, 5, api_key="key", raw_text_dir=str(raw_dir))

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
    with patch("extractor.vision.convert_from_path", return_value=[fake_image]):
        with patch("extractor.vision._page_to_jpeg_b64", side_effect=ValueError("API error")):
            result = ocr_pages("/fake.pdf", 7, 7, api_key="key", raw_text_dir=str(raw_dir))

    assert result["failed_pages"] == [7]
    assert result["pages_processed"] == 0
    assert (raw_dir / "page_0007.txt").read_text() == ""

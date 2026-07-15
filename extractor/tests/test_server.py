import json
import pytest
from pathlib import Path
from unittest.mock import patch


def test_server_imports_without_error():
    import extractor.server as srv
    assert hasattr(srv, "mcp")


def test_all_tools_registered():
    import asyncio
    import extractor.server as srv
    tools = asyncio.run(srv.mcp.list_tools())
    tool_names = {t.name for t in tools}
    expected = {
        "init_book", "save_page_images", "get_pdf_info", "ocr_pages",
        "read_page_text", "read_pages_text", "gemini_analyze", "gemini_extract",
        "gemini_extract_parallel", "merge_and_validate", "health_check",
        "finalize_test", "save_output",
    }
    assert expected == tool_names


def test_read_page_text_cached(tmp_path):
    import extractor.server as srv
    (tmp_path / "page_0042.txt").write_text("hello world")
    with patch.object(srv, "_raw_text_dir", return_value=tmp_path):
        result = srv.read_page_text(42)
    assert result == {"page": 42, "text": "hello world", "cached": True}


def test_read_page_text_missing(tmp_path):
    import extractor.server as srv
    with patch.object(srv, "_raw_text_dir", return_value=tmp_path):
        result = srv.read_page_text(99)
    assert result == {"page": 99, "text": "", "cached": False}


def test_read_pages_text_mixed(tmp_path):
    import extractor.server as srv
    (tmp_path / "page_0001.txt").write_text("page one")
    with patch.object(srv, "_raw_text_dir", return_value=tmp_path):
        result = srv.read_pages_text([1, 2])
    assert result["pages"]["1"]["text"] == "page one"
    assert result["pages"]["1"]["cached"] is True
    assert result["pages"]["2"]["cached"] is False


def test_save_output_relative(tmp_path):
    import extractor.server as srv
    with patch.object(srv, "OUTPUT_DIR", tmp_path):
        result = srv.save_output([{"q": 1}, {"q": 2}], "out.json")
    assert result["items"] == 2
    data = json.loads((tmp_path / "out.json").read_text())
    assert len(data) == 2


def test_save_output_absolute(tmp_path):
    import extractor.server as srv
    out_file = str(tmp_path / "custom.json")
    result = srv.save_output({"101": "A"}, out_file)
    assert result["items"] == 1
    assert json.loads(Path(out_file).read_text()) == {"101": "A"}

import json
import pytest
from unittest.mock import patch, MagicMock

from extractor.gemini import gemini_analyze, gemini_extract


def _mock_model(text: str):
    model = MagicMock()
    resp = MagicMock()
    resp.text = text
    model.generate_content.return_value = resp
    return model


def test_gemini_analyze_returns_result():
    with patch("extractor.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = _mock_model("This is Part 5")
        result = gemini_analyze("some text", "What part is this?", api_key="key")
    assert result == {"result": "This is Part 5"}


def test_gemini_extract_questions_valid_json():
    questions = [{"question_number": 101, "part": 5, "passage": None,
                  "question_text": "Q?", "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
                  "correct_answer": None}]
    with patch("extractor.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = _mock_model(json.dumps(questions))
        result = gemini_extract({"1": "page text"}, "extract_questions", api_key="key")
    assert result["task"] == "extract_questions"
    assert result["parse_error"] is None
    assert result["data"][0]["question_number"] == 101


def test_gemini_extract_answers_valid_json():
    answers = {"101": "A", "102": "C"}
    with patch("extractor.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = _mock_model(json.dumps(answers))
        result = gemini_extract({"1": "answer text"}, "extract_answers", api_key="key")
    assert result["task"] == "extract_answers"
    assert result["parse_error"] is None
    assert result["data"]["101"] == "A"


def test_gemini_extract_retries_on_bad_json():
    good = json.dumps([{"question_number": 101, "part": 5, "passage": None,
                        "question_text": "Q?", "options": {}, "correct_answer": None}])
    model = MagicMock()
    bad_resp = MagicMock(); bad_resp.text = "not json"
    good_resp = MagicMock(); good_resp.text = good
    model.generate_content.side_effect = [bad_resp, good_resp]

    with patch("extractor.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = model
        result = gemini_extract({"1": "text"}, "extract_questions", api_key="key")

    assert result["parse_error"] is None
    assert model.generate_content.call_count == 2


def test_gemini_extract_returns_error_after_two_failures():
    model = MagicMock()
    bad_resp = MagicMock(); bad_resp.text = "not json"
    model.generate_content.side_effect = [bad_resp, bad_resp]

    with patch("extractor.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = model
        result = gemini_extract({"1": "text"}, "extract_questions", api_key="key")

    assert result["data"] == []
    assert result["parse_error"] is not None


def test_gemini_extract_unknown_task():
    with patch("extractor.gemini.genai"):
        result = gemini_extract({"1": "text"}, "bad_task", api_key="key")
    assert result["data"] == []
    assert "unknown task" in result["parse_error"]


def test_gemini_extract_strips_markdown_fences():
    questions = [{"question_number": 101, "part": 5, "passage": None,
                  "question_text": "Q?", "options": {}, "correct_answer": None}]
    fenced = f"```json\n{json.dumps(questions)}\n```"
    with patch("extractor.gemini.genai") as mock_genai:
        mock_genai.GenerativeModel.return_value = _mock_model(fenced)
        result = gemini_extract({"1": "text"}, "extract_questions", api_key="key")
    assert result["parse_error"] is None
    assert len(result["data"]) == 1

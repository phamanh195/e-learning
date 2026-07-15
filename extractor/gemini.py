import json

import google.generativeai as genai

EXTRACT_QUESTIONS_PROMPT = """\
Extract ALL TOEIC multiple-choice questions from the OCR text below.
Return ONLY a valid JSON array (no markdown, no explanation):
[
  {{
    "question_number": <int>,
    "part": <5, 6, or 7>,
    "passage": <string or null>,
    "question_text": <string>,
    "options": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
    "correct_answer": null
  }}
]
If no questions found, return [].

OCR TEXT:
{text}"""

EXTRACT_ANSWERS_PROMPT = """\
Extract the answer key from the OCR text below.
Return ONLY a valid JSON object mapping question number (string) to answer letter:
{{"101": "A", "102": "C"}}

OCR TEXT:
{text}"""


def gemini_analyze(text: str, prompt: str, api_key: str) -> dict:
    """Send text + free-form prompt to Gemini 2.5 Flash. Returns {"result": str}."""
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(f"{prompt}\n\nTEXT:\n{text}")
    return {"result": response.text}


def _strip_fences(text: str) -> str:
    """Remove markdown code fence lines (``` or ```json) from text."""
    if "```" not in text:
        return text
    return "\n".join(
        l for l in text.splitlines() if not l.strip().startswith("```")
    ).strip()


def _try_parse(model: object, prompt_text: str) -> tuple[bool, object]:
    """Call model.generate_content, strip fences, parse JSON. Returns (ok, data_or_error)."""
    response = model.generate_content(prompt_text)
    clean = _strip_fences(response.text.strip())
    try:
        return True, json.loads(clean)
    except json.JSONDecodeError as e:
        return False, str(e)


def gemini_extract(pages_text: dict[str, str], task: str, api_key: str) -> dict:
    """Extract structured data from OCR pages using Gemini 2.5 Flash.

    task: 'extract_questions' -> list of question dicts
          'extract_answers'   -> dict mapping question num (str) to answer letter
    Retries once on bad JSON. Returns {"task", "data", "parse_error"}.
    """
    if task not in ("extract_questions", "extract_answers"):
        return {"task": task, "data": [], "parse_error": f"unknown task: {task}"}

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.5-flash")

    combined = "\n\n".join(f"--- Page {p} ---\n{t}" for p, t in pages_text.items())
    prompt = (EXTRACT_QUESTIONS_PROMPT if task == "extract_questions"
              else EXTRACT_ANSWERS_PROMPT).format(text=combined)

    ok, result = _try_parse(model, prompt)
    if ok:
        return {"task": task, "data": result, "parse_error": None}

    # Retry with minimal prompt
    retry = f"Return only JSON. Extract {'questions array' if task == 'extract_questions' else 'answers object'}:\n{combined}"
    ok2, result2 = _try_parse(model, retry)
    if ok2:
        return {"task": task, "data": result2, "parse_error": None}

    return {"task": task, "data": [], "parse_error": result2}

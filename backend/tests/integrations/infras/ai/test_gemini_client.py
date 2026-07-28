"""Real-network check that `get_gemini_client()` is wired correctly against the actual Gemini
OpenAI-compat endpoint. Off by default (no API cost on every test run) — set
`GEMINI_TEST_USE_REAL_LLM=1` (and `GEMINI_API_KEY`) to opt in.
"""

import os

import pytest

from app.infras.ai.gemini_client import get_gemini_client

pytestmark = pytest.mark.anyio

def _env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes"}


USE_REAL_LLM = _env_flag("GEMINI_TEST_USE_REAL_LLM")


@pytest.mark.skipif(not USE_REAL_LLM, reason="set GEMINI_TEST_USE_REAL_LLM=1 to use real Gemini")
async def test_get_gemini_client_calls_real_gemini_api() -> None:
    client = get_gemini_client()

    response = await client.chat.completions.create(
        model="gemini-2.5-flash",
        messages=[{"role": "user", "content": "Reply with exactly the word: pong"}],
    )

    assert "pong" in response.choices[0].message.content.lower()

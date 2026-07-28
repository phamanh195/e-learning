from httpx import AsyncClient, Timeout
from openai import AsyncOpenAI

from app.core.config import settings

GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

# httpx defaults to a 5s timeout; vision extraction over multiple page images routinely takes
# longer than that. Passing a custom `http_client` to `AsyncOpenAI` bypasses its own generous
# default (600s), so it must be set explicitly here.
REQUEST_TIMEOUT = Timeout(300.0, connect=10.0)

_client: AsyncOpenAI | None = None


def get_gemini_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        http_client = AsyncClient(timeout=REQUEST_TIMEOUT)
        _client = AsyncOpenAI(
            api_key=settings.gemini_api_key,
            base_url=GEMINI_OPENAI_BASE_URL,
            http_client=http_client,
            max_retries=0,
        )
    return _client

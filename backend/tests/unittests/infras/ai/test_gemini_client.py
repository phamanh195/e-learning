import pytest
from openai import AsyncOpenAI

from app.infras.ai import gemini_client
from app.infras.ai.gemini_client import GEMINI_OPENAI_BASE_URL, get_gemini_client


@pytest.fixture(autouse=True)
def _reset_client_singleton():
    gemini_client._client = None
    yield
    gemini_client._client = None


def test_get_gemini_client_returns_configured_client(mocker):
    mocker.patch.object(gemini_client.settings, "gemini_api_key", "test-api-key")

    client = get_gemini_client()

    assert isinstance(client, AsyncOpenAI)
    assert client.base_url == GEMINI_OPENAI_BASE_URL
    assert client.api_key == "test-api-key"


def test_get_gemini_client_returns_same_instance_on_repeated_calls():
    first = get_gemini_client()
    second = get_gemini_client()

    assert first is second

import asyncio
from pathlib import Path

from openai import AsyncOpenAI

from app.core.config import settings
from app.infras.ai.gemini_client import get_gemini_client
from app.infras.ai.openai_client import get_openai_client
from app.shared.utils.slug import slugify

_EXTRACT_PROVIDER_CLIENTS = {
    "gemini": get_gemini_client,
    "openai": get_openai_client,
}


def get_extract_client() -> AsyncOpenAI:
    """Client for `settings.extract_provider` ("gemini" by default, or "openai") — both are
    wired up as OpenAI-compatible endpoints, so callers only need the client, not per-provider
    wiring."""
    try:
        client_factory = _EXTRACT_PROVIDER_CLIENTS[settings.extract_provider]
    except KeyError:
        raise ValueError(
            f"Unsupported extract_provider {settings.extract_provider!r}; "
            f"expected one of {sorted(_EXTRACT_PROVIDER_CLIENTS)}"
        ) from None
    return client_factory()


class RateLimiter:
    """Cap acquisitions to `max_per_minute` within any rolling 60s window.

    `max_per_minute=None` disables the cap entirely — `acquire()` becomes a no-op.
    """

    def __init__(self, max_per_minute: int | None) -> None:
        self._semaphore = (
            asyncio.Semaphore(max_per_minute) if max_per_minute is not None else None
        )

    async def acquire(self) -> None:
        if self._semaphore is None:
            return
        await self._semaphore.acquire()
        asyncio.get_running_loop().call_later(60, self._semaphore.release)


def page_image_path(images_dir: Path, page_num: int) -> Path:
    return images_dir / f"page_{page_num:04d}.jpg"


def resolve_book_slug(resources_dir: Path, book_name: str) -> str:
    base_slug = slugify(book_name)
    slug = base_slug
    suffix = 1
    while (resources_dir / slug).exists():
        suffix += 1
        slug = f"{base_slug}_{suffix}"
    return slug

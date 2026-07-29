import asyncio
from pathlib import Path

from app.shared.utils.slug import slugify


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

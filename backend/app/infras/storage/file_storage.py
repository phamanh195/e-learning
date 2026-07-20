from app.core.config import settings


def build_preview_url(book_code: str, page: int) -> str:
    """Maps a question's source page to its static asset URL.

    Matches the on-disk layout under `resources/<book_code>/images/page_XXXX.jpg` (see
    `docs/backend/howto` extraction pipeline output) — one path segment more than the bare
    example in docs/api_integrations/API_USER_EXAM_TAKING.md, kept in sync with what's actually
    on disk rather than the doc's shorthand.
    """
    return f"{settings.exam_pages_url_prefix}/{book_code}/images/page_{page:04d}.jpg"

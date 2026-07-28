from pathlib import Path

from app.shared.utils.slug import slugify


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

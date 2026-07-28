import asyncio
import shutil
from collections.abc import Callable
from pathlib import Path

from app.agents.ets_readning_extractor.state import ExtractorState
from app.agents.ets_readning_extractor.utils import page_image_path, resolve_book_slug
from app.shared.agents.base_node import BaseNode
from app.shared.utils.pdf import DEFAULT_DPI, DEFAULT_JPEG_QUALITY, PDFReader


class InitNode(BaseNode[ExtractorState]):
    """Resolve the book slug, copy the source PDF into resources/<book_slug>/, and rasterize it
    to page images."""

    def __init__(
        self,
        pdf_reader_cls: type[PDFReader] = PDFReader,
        dpi: int = DEFAULT_DPI,
        jpeg_quality: int = DEFAULT_JPEG_QUALITY,
        slug_resolver: Callable[[Path, str], str] = resolve_book_slug,
    ) -> None:
        self._pdf_reader_cls = pdf_reader_cls
        self._dpi = dpi
        self._jpeg_quality = jpeg_quality
        self._slug_resolver = slug_resolver

    async def __call__(self, state: ExtractorState) -> dict:
        book_slug, output_dir, dest_pdf, images_dir, total_pages = await asyncio.to_thread(
            self._init, state["pdf_path"], state["resources_dir"], state["book_name"]
        )
        return {
            "book_slug": book_slug,
            "output_dir": output_dir,
            "pdf_path": dest_pdf,
            "images_dir": images_dir,
            "total_pages": total_pages,
        }

    def _init(
        self, pdf_path: Path, resources_dir: Path, book_name: str
    ) -> tuple[str, Path, Path, Path, int]:
        book_slug = self._slug_resolver(resources_dir, book_name)
        output_dir = resources_dir / book_slug
        output_dir.mkdir(parents=True, exist_ok=True)

        dest_pdf = output_dir / pdf_path.name
        shutil.copy2(pdf_path, dest_pdf)

        images_dir = output_dir / "images"
        images_dir.mkdir(parents=True, exist_ok=True)
        total_pages = 0
        reader = self._pdf_reader_cls(dest_pdf)
        pages = reader.write_pages(images_dir, dpi=self._dpi, jpeg_quality=self._jpeg_quality)
        for page_num, tmp_path in pages:
            tmp_path.rename(page_image_path(images_dir, page_num))
            total_pages = page_num

        return book_slug, output_dir, dest_pdf, images_dir, total_pages

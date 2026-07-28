import io
from collections.abc import Iterator
from pathlib import Path
from typing import BinaryIO

from pdf2image import convert_from_bytes, convert_from_path
from pdf2image.pdf2image import pdfinfo_from_bytes, pdfinfo_from_path

DEFAULT_DPI = 200
DEFAULT_JPEG_QUALITY = 85

PDFSource = Path | str | bytes | BinaryIO


class PDFReader:
    """General-purpose PDF reading utilities — page rasterization, page count, etc.
    Accepts either a PDF file path or an already-loaded PDF (bytes or file object).
    Rasterization returns images in memory; storage is the caller's concern."""

    def __init__(self, source: PDFSource) -> None:
        if isinstance(source, str | Path):
            self._path: str | None = str(source)
            self._data: bytes | None = None
        else:
            self._path = None
            self._data = source if isinstance(source, bytes) else source.read()

    def get_page_count(self) -> int:
        info = (
            pdfinfo_from_path(self._path)
            if self._path is not None
            else pdfinfo_from_bytes(self._data)
        )
        return int(info["Pages"])

    def read_pages(
        self, dpi: int = DEFAULT_DPI, jpeg_quality: int = DEFAULT_JPEG_QUALITY
    ) -> Iterator[tuple[int, io.BytesIO]]:
        """Yield (page_num, jpeg_file) for every page, 1-indexed."""
        for i, image in enumerate(self._convert(dpi=dpi), start=1):
            yield i, self._to_jpeg(image, jpeg_quality)

    def read_page(
        self, page_num: int, dpi: int = DEFAULT_DPI, jpeg_quality: int = DEFAULT_JPEG_QUALITY
    ) -> io.BytesIO:
        images = self._convert(dpi=dpi, first_page=page_num, last_page=page_num)
        return self._to_jpeg(images[0], jpeg_quality)

    def write_pages(
        self, output_dir: Path, dpi: int = DEFAULT_DPI, jpeg_quality: int = DEFAULT_JPEG_QUALITY
    ) -> Iterator[tuple[int, Path]]:
        """Rasterize every page straight to JPEG files under output_dir via poppler
        (paths_only=True), without decoding pages into in-memory PIL Images first.
        Yields (page_num, jpeg_path), 1-indexed."""
        kwargs: dict[str, object] = {
            "dpi": dpi,
            "output_folder": str(output_dir),
            "fmt": "jpeg",
            "jpegopt": {"quality": jpeg_quality},
            "paths_only": True,
        }
        paths = (
            convert_from_path(self._path, **kwargs)
            if self._path is not None
            else convert_from_bytes(self._data, **kwargs)
        )
        for page_num, path in enumerate(paths, start=1):
            yield page_num, Path(path)

    def _convert(self, **kwargs: object) -> list:
        if self._path is not None:
            return convert_from_path(self._path, **kwargs)
        return convert_from_bytes(self._data, **kwargs)

    @staticmethod
    def _to_jpeg(image: object, jpeg_quality: int) -> io.BytesIO:
        buf = io.BytesIO()
        image.save(buf, format="JPEG", quality=jpeg_quality)
        buf.seek(0)
        return buf

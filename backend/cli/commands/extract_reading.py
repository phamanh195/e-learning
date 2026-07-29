import asyncio
from pathlib import Path

import httpx
import typer

from app.agents.ets_readning_extractor.agent import run as run_extractor

app = typer.Typer()

RESOURCES_DIR = Path(__file__).resolve().parents[3] / "resources"


@app.command("extract-reading")
def extract_reading(
    book_link: str = typer.Argument(..., help="Local path or URL to the ETS reading PDF"),
    book_name: str = typer.Argument(..., help="Book name, e.g. 'ETS 2026'"),
    rpm_limit: int | None = typer.Option(
        None, "--rpm-limit", help="Cap extraction requests per minute (default: no limit)"
    ),
) -> None:
    """Run the ETS reading extractor agent and write output to resources/<book_slug>/."""
    asyncio.run(_extract_reading(book_link, book_name, rpm_limit))


async def _extract_reading(book_link: str, book_name: str, rpm_limit: int | None) -> None:
    pdf_path = await _resolve_pdf(book_link)

    typer.echo(f"Extracting '{book_name}' from {pdf_path} ...")
    state = await run_extractor(pdf_path, book_name, RESOURCES_DIR, rpm_limit=rpm_limit)

    output_dir = state["output_dir"]
    exams = state["exams"]
    typer.echo(f"Wrote {len(exams)} exam(s) to {output_dir}")
    for exam in exams:
        typer.echo(
            f"  {exam.exam_id}: {len(exam.questions)} questions, {len(exam.paragraphs)} paragraphs"
        )


async def _resolve_pdf(book_link: str) -> Path:
    if book_link.startswith("http://") or book_link.startswith("https://"):
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.get(book_link, follow_redirects=True)
            resp.raise_for_status()
        dest = Path.cwd() / Path(httpx.URL(book_link).path).name
        dest.write_bytes(resp.content)
        return dest

    path = Path(book_link).expanduser().resolve()
    if not path.exists():
        typer.echo(f"Error: file not found: {path}", err=True)
        raise typer.Exit(code=1)
    return path

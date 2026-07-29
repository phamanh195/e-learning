import asyncio
from pathlib import Path

import httpx
import typer

from app.agents.ets_readning_extractor.agent import run as run_extractor
from app.agents.ets_readning_extractor.agent import run_partial as run_partial_extractor
from app.agents.ets_readning_extractor.agent import run_resume as run_resume_extractor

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


@app.command("extract-reading-partial")
def extract_reading_partial(
    book_link: str = typer.Argument(..., help="Local path or URL to the ETS reading PDF"),
    book_name: str = typer.Argument(..., help="Book name, e.g. 'ETS 2026'"),
    start_page: int = typer.Option(..., "--start-page", help="First page to extract (1-indexed)"),
    end_page: int = typer.Option(..., "--end-page", help="Last page to extract (inclusive)"),
    rpm_limit: int | None = typer.Option(
        None, "--rpm-limit", help="Cap extraction requests per minute (default: no limit)"
    ),
) -> None:
    """Extract only a page range of a new source PDF (plus a trailing answers-only slice) and
    write output to resources/<book_slug>/."""
    asyncio.run(_extract_reading_partial(book_link, book_name, start_page, end_page, rpm_limit))


async def _extract_reading_partial(
    book_link: str, book_name: str, start_page: int, end_page: int, rpm_limit: int | None
) -> None:
    pdf_path = await _resolve_pdf(book_link)

    typer.echo(
        f"Partially extracting '{book_name}' pages {start_page}-{end_page} from {pdf_path} ..."
    )
    state = await run_partial_extractor(
        pdf_path, book_name, RESOURCES_DIR, start_page, end_page, rpm_limit=rpm_limit
    )

    output_dir = state["output_dir"]
    exams = state["exams"]
    typer.echo(f"Wrote {len(exams)} exam(s) to {output_dir}")
    for exam in exams:
        typer.echo(
            f"  {exam.exam_id}: {len(exam.questions)} questions, {len(exam.paragraphs)} paragraphs"
        )


@app.command("resume-extract-reading")
def resume_extract_reading(
    book_slug: str = typer.Argument(..., help="Existing resources/<book_slug> to resume"),
    start_page: int = typer.Option(..., "--start-page", help="First page to extract (1-indexed)"),
    end_page: int = typer.Option(..., "--end-page", help="Last page to extract (inclusive)"),
    rpm_limit: int | None = typer.Option(
        None, "--rpm-limit", help="Cap extraction requests per minute (default: no limit)"
    ),
) -> None:
    """Resume an incomplete extraction for an existing book_slug: (re-)extract only a page
    range and merge the result into resources/<book_slug>/, overriding exams that already
    exist there and adding any new ones."""
    asyncio.run(_resume_extract_reading(book_slug, start_page, end_page, rpm_limit))


async def _resume_extract_reading(
    book_slug: str, start_page: int, end_page: int, rpm_limit: int | None
) -> None:
    typer.echo(f"Resuming '{book_slug}' pages {start_page}-{end_page} ...")
    state = await run_resume_extractor(
        book_slug, RESOURCES_DIR, start_page, end_page, rpm_limit=rpm_limit
    )

    output_dir = state["output_dir"]
    exams = state["exams"]
    typer.echo(f"Merged and wrote {len(exams)} exam(s) to {output_dir}")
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

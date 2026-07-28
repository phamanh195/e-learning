import asyncio

import typer

from app.infras.db.engine import get_engine
from app.repositories.attempt_repository import AttemptRepository
from app.repositories.exam_repository import ExamRepository

app = typer.Typer()


@app.command("clean-data")
def clean_data(
    force: bool = typer.Option(False, "--force", help="Skip the confirmation prompt."),
) -> None:
    """Delete all attempts, exams, and books from the database."""
    if not force:
        typer.confirm(
            "This will permanently delete ALL attempts, exams, and books. Continue?", abort=True
        )
    asyncio.run(_clean_data())


async def _clean_data() -> None:
    engine = get_engine()
    async with engine.begin() as conn:
        attempts_deleted = await AttemptRepository(conn).delete_all()
        exams_deleted = await ExamRepository(conn).delete_all_exams()
        books_deleted = await ExamRepository(conn).delete_all_books()
    typer.echo(
        f"Deleted {attempts_deleted} attempt(s), {exams_deleted} exam(s), {books_deleted} book(s)"
    )

import asyncio
import json
import shutil
from pathlib import Path

import typer

from app.core.config import settings
from app.domain.models.exam import Question
from app.infras.db.engine import get_engine
from app.repositories.exam_repository import ExamRepository

app = typer.Typer()

RESOURCES_DIR = Path(__file__).resolve().parents[3] / "resources"

# TOEIC Reading section (Parts 5/6/7): 75 minutes, 495 max scaled score.
READING_DURATION_SECONDS = 75 * 60
READING_TOTAL_SCORE = 495.0


@app.command("import-exams")
def import_exams(
    slug: str = typer.Argument(..., help="Book resource dir under resources/, e.g. ets_2026"),
    copy_images: bool = typer.Option(
        False,
        "--copy-images",
        help="Also copy resources/<slug>/images to the static dir (skipped by default).",
    ),
) -> None:
    """Scan resources/<slug> (metadata.json + tests/*.json) and upsert the book and its exams."""
    asyncio.run(_import_exams(slug, copy_images))


async def _import_exams(slug: str, copy_images: bool) -> None:
    resource_dir = RESOURCES_DIR / slug
    metadata_path = resource_dir / "metadata.json"
    if not metadata_path.exists():
        typer.echo(f"Error: {metadata_path} not found", err=True)
        raise typer.Exit(code=1)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

    test_files = sorted((resource_dir / "tests").glob("*.json"))
    if not test_files:
        typer.echo(f"Error: no test files found under {resource_dir / 'tests'}", err=True)
        raise typer.Exit(code=1)

    engine = get_engine()
    async with engine.begin() as conn:
        repo = ExamRepository(conn)
        book = await repo.upsert_book(book_code=slug, name=metadata["book"])
        typer.echo(f"Book '{book.name}' ({book.book_code})")

        for path in test_files:
            raw_questions = json.loads(path.read_text(encoding="utf-8"))
            test_number = raw_questions[0]["test"]
            questions = [_to_question(q) for q in raw_questions]
            exam = await repo.upsert_exam(
                exam_code=f"{slug}_{test_number:02d}",
                book_code=slug,
                name=f"{metadata['book']} - Test {test_number}",
                duration_seconds=READING_DURATION_SECONDS,
                questions=questions,
                total_score=READING_TOTAL_SCORE,
            )
            typer.echo(f"  {exam.exam_code}: {exam.total_questions} questions")

    if copy_images:
        _copy_images(slug, resource_dir)


def _copy_images(slug: str, resource_dir: Path) -> None:
    src_dir = resource_dir / "images"
    if not src_dir.is_dir():
        typer.echo(f"Error: {src_dir} not found", err=True)
        raise typer.Exit(code=1)
    dest_dir = settings.static_dir / "resources" / slug / "images"
    dest_dir.mkdir(parents=True, exist_ok=True)
    copied = 0
    skipped = 0
    for image_path in src_dir.iterdir():
        if not image_path.is_file():
            continue
        dest_path = dest_dir / image_path.name
        if dest_path.exists():
            skipped += 1
            continue
        shutil.copy2(image_path, dest_path)
        copied += 1
    typer.echo(f"Copied {copied} images to {dest_dir} ({skipped} already present, skipped)")


def _to_question(raw: dict) -> Question:
    return Question(
        id=raw["question_number"],
        part=raw["part"],
        passage=raw["passage"] or "",
        question=raw.get("question_text") or "",
        options=raw["options"],
        correct_answer=raw["correct_answer"],
        page=raw["page"],
        explaination=raw.get("explaination") or "",
    )

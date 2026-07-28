import asyncio
import json
import shutil
from pathlib import Path

import typer

from app.core.config import settings
from app.domain.models.exam import Paragraph, Question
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
    """Scan resources/<slug> (metadata.json + exams/*.json) and upsert the book and its exams."""
    asyncio.run(_import_exams(slug, copy_images))


async def _import_exams(slug: str, copy_images: bool) -> None:
    resource_dir = RESOURCES_DIR / slug
    metadata_path = resource_dir / "metadata.json"
    if not metadata_path.exists():
        typer.echo(f"Error: {metadata_path} not found", err=True)
        raise typer.Exit(code=1)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

    exam_files = sorted((resource_dir / "exams").glob("*.json"))
    if not exam_files:
        typer.echo(f"Error: no exam files found under {resource_dir / 'exams'}", err=True)
        raise typer.Exit(code=1)

    engine = get_engine()
    async with engine.begin() as conn:
        repo = ExamRepository(conn)
        book = await repo.upsert_book(book_code=slug, name=metadata["book"])
        typer.echo(f"Book '{book.name}' ({book.book_code})")

        for path in exam_files:
            raw_exam = json.loads(path.read_text(encoding="utf-8"))
            questions = [_to_question(q) for q in raw_exam["questions"]]
            paragraphs = [_to_paragraph(p) for p in raw_exam["paragraphs"]]
            exam = await repo.upsert_exam(
                exam_code=f"{slug}_{raw_exam['exam_id']}",
                book_code=slug,
                name=f"{metadata['book']} - {raw_exam['name']}",
                duration_seconds=READING_DURATION_SECONDS,
                questions=questions,
                paragraphs=paragraphs,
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
        id=raw["question_id"],
        part=raw["part_id"],
        question=raw["question"],
        options=raw["options"],
        correct_answer=raw.get("answer") or "",
        page=raw["page"],
        explaination=raw.get("explaination") or "",
        paragraph_id=raw.get("paragraph_id"),
    )


def _to_paragraph(raw: dict) -> Paragraph:
    return Paragraph(
        paragraph_id=raw["paragraph_id"],
        part=raw["part_id"],
        paragraph=raw["paragraph"],
        related_question_ids=raw["related_question_ids"],
    )

import typer

from cli.commands import create_user, import_exams

app = typer.Typer()
app.add_typer(create_user.app)
app.add_typer(import_exams.app)

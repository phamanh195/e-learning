import typer

from cli.commands import create_user

app = typer.Typer()
app.add_typer(create_user.app)

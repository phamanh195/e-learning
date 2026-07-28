import logging

import typer

from cli.commands import clean_data, create_user, extract_reading, import_exams

app = typer.Typer()
app.add_typer(create_user.app)
app.add_typer(import_exams.app)
app.add_typer(extract_reading.app)
app.add_typer(clean_data.app)


@app.callback()
def main(
    log_level: str = typer.Option("INFO", help="Logging level, e.g. DEBUG, INFO, WARNING"),
) -> None:
    logging.basicConfig(
        level=log_level.upper(), format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )

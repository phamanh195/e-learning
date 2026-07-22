# How to Create a CLI Command

## 1. Implement the command

Add a module under [`backend/cli/commands/`](../../../backend/cli/commands) with a Typer `app`
and a `@app.command(...)` function. Wrap async work in `asyncio.run(...)`.

```python
# cli/commands/my_command.py
import asyncio

import typer

app = typer.Typer()


@app.command("my-command")
def my_command(
    arg: str = typer.Argument(..., help="What this argument is for"),
) -> None:
    """One-line summary shown in --help."""
    asyncio.run(_my_command(arg))


async def _my_command(arg: str) -> None:
    ...
```

Register it in [`cli/__init__.py`](../../../backend/cli/__init__.py):

```python
from cli.commands import create_user, import_exams, my_command

app.add_typer(my_command.app)
```

## 2. Update the docs

Add an example under the `## CLI` section of
[commands.md](../commands.md), following the existing entries:

```bash
# One-line description of what it does
uv run --directory backend python -m cli my-command <arg>
```

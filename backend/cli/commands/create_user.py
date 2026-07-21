import asyncio

import typer
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.infras.db.engine import get_engine
from app.repositories.user_repository import UserRepository

app = typer.Typer()


@app.command("create-user")
def create_user(
    username: str = typer.Argument(..., help="Unique username for the new user"),
    password: str = typer.Option(None, help="Password (omit to be prompted securely)"),
) -> None:
    """Create a user directly in the database."""
    if password is None:
        password = typer.prompt("Password", hide_input=True, confirmation_prompt=True)
    asyncio.run(_create_user(username, password))


async def _create_user(username: str, password: str) -> None:
    engine = get_engine()
    async with engine.begin() as conn:
        repo = UserRepository(conn)
        if await repo.find_by_username(username) is not None:
            typer.echo(f"Error: username '{username}' already exists", err=True)
            raise typer.Exit(code=1)
        try:
            user = await repo.create(username, hash_password(password))
        except IntegrityError as err:
            typer.echo(f"Error: username '{username}' already exists", err=True)
            raise typer.Exit(code=1) from err
    typer.echo(f"Created user '{user.username}' (id={user.id})")

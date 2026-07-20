from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncConnection

from app.domain.models.user import User
from app.infras.db.tables import user_table


class UserRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def find_by_username(self, username: str) -> User | None:
        row = (
            await self._conn.execute(select(user_table).where(user_table.c.username == username))
        ).first()
        return User(**row._mapping) if row else None

    async def find_by_id(self, user_id: int) -> User | None:
        row = (
            await self._conn.execute(select(user_table).where(user_table.c.id == user_id))
        ).first()
        return User(**row._mapping) if row else None

    async def create(self, username: str, hashed_password: str) -> User:
        row = (
            await self._conn.execute(
                insert(user_table)
                .values(username=username, hashed_password=hashed_password)
                .returning(*user_table.c)
            )
        ).one()
        return User(**row._mapping)

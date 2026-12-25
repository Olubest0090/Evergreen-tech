"""Discord user to nation links."""
from evergreen.db.client import Database


class MemberRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def nation_of(self, user_id: int) -> int | None:
        rows = await self._db.select("members", discord_user_id=user_id)
        return rows[0]["nation_id"] if rows else None

    async def user_of(self, nation_id: int) -> int | None:
        rows = await self._db.select("members", nation_id=nation_id)
        return rows[0]["discord_user_id"] if rows else None

    async def save(self, user_id: int, nation_id: int) -> None:
        row = {"discord_user_id": user_id, "nation_id": nation_id}
        await self._db.upsert("members", row, "discord_user_id")

    async def delete(self, user_id: int) -> None:
        await self._db.delete("members", discord_user_id=user_id)

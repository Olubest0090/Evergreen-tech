"""Recruiting settings and recruits."""
from evergreen.db.client import Database


class RecruitRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def settings(self, guild_id: int) -> dict | None:
        rows = await self._db.select("recruit_settings", guild_id=guild_id)
        return rows[0] if rows else None

    async def save_settings(self, row: dict) -> None:
        await self._db.upsert("recruit_settings", row, "guild_id")

    async def all(self, guild_id: int) -> list[dict]:
        return await self._db.select("recruits", guild_id=guild_id)

    async def add(self, guild_id: int, user_id: int, nation_id: int) -> None:
        row = {"guild_id": guild_id, "user_id": user_id, "nation_id": nation_id}
        await self._db.upsert("recruits", row, "guild_id,user_id")

    async def remove(self, guild_id: int, user_id: int) -> None:
        await self._db.delete("recruits", guild_id=guild_id, user_id=user_id)

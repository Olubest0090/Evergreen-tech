"""War room records."""
from evergreen.db.client import Database


class WarRoomRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def all(self, guild_id: int) -> list[dict]:
        return await self._db.select("war_rooms", guild_id=guild_id)

    async def save(
        self, guild_id: int, enemy_id: int, channel_id: int, ended_at: str | None = None
    ) -> None:
        row = {
            "guild_id": guild_id,
            "enemy_id": enemy_id,
            "channel_id": channel_id,
            "ended_at": ended_at,
        }
        await self._db.upsert("war_rooms", row, "guild_id,enemy_id")

    async def delete(self, guild_id: int, enemy_id: int) -> None:
        await self._db.delete("war_rooms", guild_id=guild_id, enemy_id=enemy_id)

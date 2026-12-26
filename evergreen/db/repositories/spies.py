"""Last known spy counts."""
from datetime import datetime, timezone

from evergreen.db.client import Database


class SpyRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def baselines(self, guild_id: int) -> dict[int, int]:
        rows = await self._db.select("spy_baselines", guild_id=guild_id)
        return {row["nation_id"]: row["spies"] for row in rows}

    async def save(self, guild_id: int, alliance_id: int, nation_id: int, spies: int) -> None:
        row = {
            "guild_id": guild_id,
            "alliance_id": alliance_id,
            "nation_id": nation_id,
            "spies": spies,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        await self._db.upsert("spy_baselines", row, "guild_id,nation_id")

    async def clear(self, guild_id: int) -> None:
        await self._db.delete("spy_baselines", guild_id=guild_id)

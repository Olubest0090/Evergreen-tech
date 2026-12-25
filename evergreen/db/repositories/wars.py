"""Which war alerts were already posted."""
from evergreen.db.client import Database


class WarRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def was_sent(self, guild_id: int, war_id: int, side: str) -> bool:
        rows = await self._db.select(
            "war_alerts_sent", guild_id=guild_id, war_id=war_id, side=side
        )
        return bool(rows)

    async def mark_sent(self, guild_id: int, alliance_id: int, war_id: int, side: str) -> None:
        await self._db.upsert(
            "war_alerts_sent",
            {"guild_id": guild_id, "alliance_id": alliance_id, "war_id": war_id, "side": side},
            "guild_id,war_id,side",
        )

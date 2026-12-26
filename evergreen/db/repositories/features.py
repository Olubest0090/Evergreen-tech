"""Optional features per server."""
from evergreen.db.client import Database


class FeatureRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def is_on(self, guild_id: int, feature: str) -> bool:
        return bool(await self._db.select("guild_features", guild_id=guild_id, feature=feature))

    async def set(self, guild_id: int, feature: str, on: bool) -> None:
        if on:
            row = {"guild_id": guild_id, "feature": feature}
            await self._db.upsert("guild_features", row, "guild_id,feature")
        else:
            await self._db.delete("guild_features", guild_id=guild_id, feature=feature)

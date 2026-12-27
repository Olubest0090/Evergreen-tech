"""Coalition lists and Do-Not-Raid settings."""
from evergreen.db.client import Database


class CoalitionRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def _owner(self, guild_id: int) -> int:
        """A milcom server shares its main server's lists."""
        rows = await self._db.select("server_links", milcom_guild_id=guild_id)
        return rows[0]["main_guild_id"] if rows else guild_id

    async def add(self, guild_id: int, alliance_id: int, name: str, bloc: str) -> None:
        row = {
            "guild_id": await self._owner(guild_id),
            "alliance_id": alliance_id,
            "alliance_name": name,
            "bloc_type": bloc,
        }
        await self._db.upsert("coalition_alliances", row, "guild_id,alliance_id,bloc_type")

    async def remove(self, guild_id: int, alliance_id: int, bloc: str) -> None:
        await self._db.delete(
            "coalition_alliances", guild_id=await self._owner(guild_id), alliance_id=alliance_id, bloc_type=bloc
        )

    async def all(self, guild_id: int) -> list[dict]:
        return await self._db.select("coalition_alliances", guild_id=await self._owner(guild_id))

    async def top_x(self, guild_id: int) -> int:
        rows = await self._db.select("dnr_settings", guild_id=await self._owner(guild_id))
        return rows[0]["top_x"] if rows else 0

    async def set_top_x(self, guild_id: int, top_x: int) -> None:
        row = {"guild_id": await self._owner(guild_id), "top_x": top_x}
        await self._db.upsert("dnr_settings", row, "guild_id")

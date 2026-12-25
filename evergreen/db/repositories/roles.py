"""Government roles per server."""
from evergreen.db.client import Database


class RoleRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def set(self, guild_id: int, role_type: str, role_id: int) -> None:
        row = {"guild_id": guild_id, "role_type": role_type, "role_id": role_id}
        await self._db.upsert("guild_roles", row, "guild_id,role_type")

    async def all(self, guild_id: int) -> dict[str, int]:
        rows = await self._db.select("guild_roles", guild_id=guild_id)
        return {row["role_type"]: row["role_id"] for row in rows}

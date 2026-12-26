"""Which reaction gives which role."""
from evergreen.db.client import Database


class SelfRoleRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def add(self, guild_id: int, message_id: int, emoji: str, role_id: int) -> None:
        row = {"guild_id": guild_id, "message_id": message_id, "emoji": emoji, "role_id": role_id}
        await self._db.upsert("self_roles", row, "message_id,emoji")

    async def role_for(self, message_id: int, emoji: str) -> int | None:
        rows = await self._db.select("self_roles", message_id=message_id, emoji=emoji)
        return rows[0]["role_id"] if rows else None

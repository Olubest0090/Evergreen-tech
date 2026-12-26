"""Ticket settings."""
from evergreen.db.client import Database


class TicketRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def settings(self, guild_id: int) -> dict | None:
        rows = await self._db.select("ticket_settings", guild_id=guild_id)
        return rows[0] if rows else None

    async def save(self, guild_id: int, staff_role_id: int, category_id: int, welcome: str) -> None:
        row = {
            "guild_id": guild_id,
            "staff_role_id": staff_role_id,
            "category_id": category_id,
            "welcome": welcome,
        }
        await self._db.upsert("ticket_settings", row, "guild_id")

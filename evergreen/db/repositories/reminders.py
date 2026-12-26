"""Saved reminders."""
from evergreen.db.client import Database


class ReminderRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def add(
        self, guild_id: int, user_id: int, channel_id: int, message: str, due_at: str
    ) -> None:
        row = {
            "guild_id": guild_id,
            "user_id": user_id,
            "channel_id": channel_id,
            "message": message,
            "due_at": due_at,
        }
        await self._db.upsert("reminders", row, "id")

    async def for_user(self, guild_id: int, user_id: int) -> list[dict]:
        return await self._db.select("reminders", guild_id=guild_id, user_id=user_id)

    async def all(self) -> list[dict]:
        return await self._db.select("reminders")

    async def delete(self, reminder_id: int) -> None:
        await self._db.delete("reminders", id=reminder_id)

"""Recruiting messages and the send queue."""
from evergreen.db.client import Database


class OutreachRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def messages(self, guild_id: int) -> dict[str, dict]:
        rows = await self._db.select("outreach_messages", guild_id=guild_id)
        return {row["kind"]: row for row in rows}

    async def save_message(self, row: dict) -> None:
        await self._db.upsert("outreach_messages", row, "guild_id,kind")

    async def delete_message(self, guild_id: int, kind: str) -> None:
        await self._db.delete("outreach_messages", guild_id=guild_id, kind=kind)

    async def history(self, guild_id: int, nation_id: int) -> list[dict]:
        return await self._db.select("outreach_sent", guild_id=guild_id, nation_id=nation_id)

    async def record_sent(self, guild_id: int, nation_id: int, digest: str, when: str) -> None:
        row = {
            "guild_id": guild_id,
            "nation_id": nation_id,
            "content_hash": digest,
            "sent_at": when,
        }
        await self._db.upsert("outreach_sent", row, "guild_id,nation_id,content_hash")

    async def queued(self, guild_id: int) -> list[dict]:
        return await self._db.select("outreach_queue", guild_id=guild_id, status="queued")

    async def save_entry(self, row: dict) -> None:
        await self._db.upsert("outreach_queue", row, "guild_id,nation_id,kind")

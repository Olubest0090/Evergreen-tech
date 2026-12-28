"""Verified answers."""
from evergreen.db.client import Database


class KnowledgeRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def entries(self, guild_id: int) -> list[dict]:
        return await self._db.select("knowledge", guild_id=guild_id)

    async def save(self, guild_id: int, keywords: str, answer: str, source: str) -> None:
        row = {"guild_id": guild_id, "keywords": keywords, "answer": answer, "source": source}
        await self._db.upsert("knowledge", row, "guild_id,keywords")

    async def delete(self, guild_id: int, keywords: str) -> None:
        await self._db.delete("knowledge", guild_id=guild_id, keywords=keywords)

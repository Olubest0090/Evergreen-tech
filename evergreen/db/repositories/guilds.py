"""Servers, their alliances, credentials, channels and links."""
from evergreen.db.client import Database


class GuildRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def link_alliance(
        self, guild_id: int, guild_name: str, alliance_id: int, alliance_name: str, api_key_enc: str
    ) -> None:
        await self._db.upsert("guilds", {"guild_id": guild_id, "name": guild_name}, "guild_id")
        await self._db.upsert(
            "alliances", {"alliance_id": alliance_id, "name": alliance_name}, "alliance_id"
        )
        linked = await self._db.select("guild_alliances", guild_id=guild_id)
        if not any(row["alliance_id"] == alliance_id for row in linked):
            await self._db.upsert(
                "guild_alliances",
                {"guild_id": guild_id, "alliance_id": alliance_id, "is_primary": not linked},
                "guild_id,alliance_id",
            )
        await self._db.upsert(
            "alliance_credentials",
            {"guild_id": guild_id, "alliance_id": alliance_id, "api_key_enc": api_key_enc},
            "guild_id,alliance_id",
        )

    async def set_channel(self, guild_id: int, purpose: str, channel_id: int) -> None:
        await self._db.upsert(
            "guild_channels",
            {"guild_id": guild_id, "purpose": purpose, "channel_id": channel_id},
            "guild_id,purpose",
        )

    async def channels(self, guild_id: int) -> dict[str, int]:
        rows = await self._db.select("guild_channels", guild_id=guild_id)
        return {row["purpose"]: row["channel_id"] for row in rows}

    async def remove_channel(self, guild_id: int, purpose: str) -> None:
        await self._db.delete("guild_channels", guild_id=guild_id, purpose=purpose)

    async def ensure(self, guild_id: int, name: str) -> None:
        await self._db.upsert("guilds", {"guild_id": guild_id, "name": name}, "guild_id")

    async def credentials(self, guild_id: int) -> list[dict]:
        return await self._db.select("alliance_credentials", guild_id=guild_id)

    async def main_of(self, guild_id: int) -> int | None:
        """The main server, if this is a linked milcom server."""
        rows = await self._db.select("server_links", milcom_guild_id=guild_id)
        return rows[0]["main_guild_id"] if rows else None

    async def milcom_of(self, guild_id: int) -> int | None:
        rows = await self._db.select("server_links", main_guild_id=guild_id)
        return rows[0]["milcom_guild_id"] if rows else None

    async def save_link(
        self, main_id: int, milcom_id: int | None, code_hash: str | None, expires: str | None
    ) -> None:
        row = {
            "main_guild_id": main_id,
            "milcom_guild_id": milcom_id,
            "code_hash": code_hash,
            "code_expires_at": expires,
        }
        await self._db.upsert("server_links", row, "main_guild_id")

    async def link_by_code(self, code_hash: str) -> dict | None:
        rows = await self._db.select("server_links", code_hash=code_hash)
        return rows[0] if rows else None

    async def alliance_name(self, alliance_id: int) -> str:
        rows = await self._db.select("alliances", alliance_id=alliance_id)
        return rows[0]["name"] if rows else str(alliance_id)

    async def remove_alliances(self, guild_id: int) -> None:
        """Also removes the keys and alert history that depend on them."""
        await self._db.delete("guild_alliances", guild_id=guild_id)

    async def all_credentials(self) -> list[dict]:
        return await self._db.select("alliance_credentials")

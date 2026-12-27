"""Link a milcom server to a main server."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from evergreen.db.repositories.guilds import GuildRepository
from evergreen.errors import UserError

CODE_LIFETIME = timedelta(minutes=15)


def hash_code(code: str) -> str:
    return hashlib.sha256(code.strip().encode()).hexdigest()


def is_live(expires_at: str | None, now: datetime) -> bool:
    return bool(expires_at) and datetime.fromisoformat(expires_at) > now


class ServerLinkService:
    def __init__(self, guilds: GuildRepository) -> None:
        self._guilds = guilds

    async def new_code(self, guild_id: int) -> str:
        """A one-time code, created on the main server."""
        if await self._guilds.main_of(guild_id):
            raise UserError("This is already a milcom server.")
        if not await self._guilds.credentials(guild_id):
            raise UserError("Run /setup on this main server first.")
        if await self._guilds.milcom_of(guild_id):
            raise UserError("A milcom server is already linked. Run /server unlink first.")
        code = secrets.token_urlsafe(12)
        expires = datetime.now(timezone.utc) + CODE_LIFETIME
        await self._guilds.save_link(guild_id, None, hash_code(code), expires.isoformat())
        return code

    async def join(
        self, guild_id: int, guild_name: str, code: str, defense_id: int, offense_id: int
    ) -> None:
        """Run on the milcom server."""
        link = await self._guilds.link_by_code(hash_code(code))
        if not link or not is_live(link["code_expires_at"], datetime.now(timezone.utc)):
            raise UserError("That code is wrong or has expired.")
        main_id = link["main_guild_id"]
        if main_id == guild_id:
            raise UserError("Use the code on your milcom server, not on the main one.")
        if await self._guilds.main_of(guild_id) or await self._guilds.credentials(guild_id):
            raise UserError("This server is already set up or linked.")
        # Saved first, so the code cannot be used twice
        await self._guilds.ensure(guild_id, guild_name)
        await self._guilds.save_link(main_id, guild_id, None, None)
        for row in await self._guilds.credentials(main_id):
            name = await self._guilds.alliance_name(row["alliance_id"])
            await self._guilds.link_alliance(
                guild_id, guild_name, row["alliance_id"], name, row["api_key_enc"]
            )
        await self._guilds.set_channel(guild_id, "defense_alerts", defense_id)
        await self._guilds.set_channel(guild_id, "offense_alerts", offense_id)

    async def unlink(self, guild_id: int) -> None:
        """Works from either server."""
        main_id = await self._guilds.main_of(guild_id) or guild_id
        milcom_id = await self._guilds.milcom_of(main_id)
        if not milcom_id:
            raise UserError("No milcom server is linked.")
        await self._guilds.remove_alliances(milcom_id)
        await self._guilds.save_link(main_id, None, None, None)

"""Link a server to an alliance."""
from evergreen.api.pw_client import PWClient
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.utils.crypto import SecretBox

_LEADERSHIP = {"OFFICER", "HEIR", "LEADER"}


class SetupError(Exception):
    """A message that is safe to show the user."""


class SetupService:
    def __init__(self, api: PWClient, guilds: GuildRepository, box: SecretBox) -> None:
        self._api, self._guilds, self._box = api, guilds, box

    async def link(
        self,
        guild_id: int,
        guild_name: str,
        alliance_id: int,
        api_key: str,
        defense_channel_id: int,
        offense_channel_id: int,
    ) -> str:
        if await self._guilds.main_of(guild_id):
            raise SetupError("This is a milcom server. Run /setup on the main server.")
        owner = await self._api.key_owner(api_key)
        # Proof that this server is allowed to manage the alliance
        if int(owner.get("alliance_id") or 0) != alliance_id:
            raise SetupError("That API key belongs to a nation outside this alliance.")
        if owner.get("alliance_position") not in _LEADERSHIP:
            raise SetupError("The API key must belong to an officer, heir or leader.")
        name = (owner.get("alliance") or {}).get("name") or str(alliance_id)
        await self._guilds.link_alliance(
            guild_id, guild_name, alliance_id, name, self._box.encrypt(api_key)
        )
        if milcom_id := await self._guilds.milcom_of(guild_id):
            await self._guilds.link_alliance(
                milcom_id, "Milcom", alliance_id, name, self._box.encrypt(api_key)
            )
        await self._guilds.set_channel(guild_id, "defense_alerts", defense_channel_id)
        await self._guilds.set_channel(guild_id, "offense_alerts", offense_channel_id)
        return name

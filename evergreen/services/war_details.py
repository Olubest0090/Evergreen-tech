"""Load one war with the server's own key."""
from evergreen.api.war_details import WarDetailsApi
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.models.war_detail import WarDetail
from evergreen.services.server import server_keys
from evergreen.utils.crypto import SecretBox


class WarDetailService:
    def __init__(self, api: WarDetailsApi, guilds: GuildRepository, box: SecretBox) -> None:
        self._api, self._guilds, self._box = api, guilds, box

    async def load(self, guild_id: int, war_id: int) -> WarDetail:
        keys = await server_keys(self._guilds, self._box, guild_id)
        return await self._api.war(next(iter(keys.values())), war_id)

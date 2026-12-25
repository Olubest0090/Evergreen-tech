"""Find wars that still need an alert."""
import logging
from collections.abc import Awaitable, Callable

from evergreen.api.pw_client import PWClient
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.wars import WarRepository
from evergreen.models.war import War
from evergreen.utils.crypto import SecretBox

log = logging.getLogger("evergreen.war_alerts")
Send = Callable[[int, War], Awaitable[None]]


class WarAlertService:
    def __init__(
        self, api: PWClient, guilds: GuildRepository, wars: WarRepository, box: SecretBox
    ) -> None:
        self._api, self._guilds, self._wars, self._box = api, guilds, wars, box

    async def run(self, send: Send) -> None:
        """Check every linked alliance. One failure never stops the others."""
        for row in await self._guilds.all_credentials():
            try:
                await self._check(row["guild_id"], row["alliance_id"], row["api_key_enc"], send)
            except Exception:
                log.exception(
                    "War check failed: guild %s, alliance %s", row["guild_id"], row["alliance_id"]
                )

    async def _check(self, guild_id: int, alliance_id: int, key_enc: str, send: Send) -> None:
        channels = await self._guilds.channels(guild_id)
        for war in await self._api.active_wars(self._box.decrypt(key_enc), alliance_id):
            channel_id = channels.get(f"{war.side}_alerts")
            if not channel_id or await self._wars.was_sent(guild_id, war.war_id, war.side):
                continue
            await send(channel_id, war)
            # Recorded only after posting, so a failed post is retried
            await self._wars.mark_sent(guild_id, alliance_id, war.war_id, war.side)

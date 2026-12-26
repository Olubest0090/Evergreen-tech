"""Notice members who lost spies."""
import logging
from collections.abc import Awaitable, Callable

from evergreen.api.spies import SpyApi
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.spies import SpyRepository
from evergreen.models.spy import SpyCount, SpyLoss
from evergreen.utils.crypto import SecretBox

log = logging.getLogger("evergreen.spy_alerts")
CHANNEL = "spy_alerts"
Send = Callable[[int, SpyLoss], Awaitable[None]]


def loss_of(count: SpyCount, before: int | None) -> SpyLoss | None:
    """The first reading is only a starting point."""
    if before is None or count.spies >= before:
        return None
    return SpyLoss(count.nation_id, count.name, before, count.spies)


class SpyAlertService:
    def __init__(
        self, api: SpyApi, guilds: GuildRepository, spies: SpyRepository, box: SecretBox
    ) -> None:
        self._api, self._guilds, self._spies, self._box = api, guilds, spies, box

    async def run(self, send: Send) -> None:
        """One failure never stops the other servers."""
        for row in await self._guilds.all_credentials():
            try:
                await self._check(row, send)
            except Exception:
                log.exception(
                    "Spy check failed: guild %s, alliance %s", row["guild_id"], row["alliance_id"]
                )

    async def _check(self, row: dict, send: Send) -> None:
        guild_id, alliance_id = row["guild_id"], row["alliance_id"]
        channel_id = (await self._guilds.channels(guild_id)).get(CHANNEL)
        if not channel_id:
            return
        known = await self._spies.baselines(guild_id)
        key = self._box.decrypt(row["api_key_enc"])
        for count in await self._api.spy_counts(key, alliance_id):
            before = known.get(count.nation_id)
            if before == count.spies:
                continue
            if loss := loss_of(count, before):
                await send(channel_id, loss)
            # Saved only after posting, so a failed post is retried
            await self._spies.save(guild_id, alliance_id, count.nation_id, count.spies)

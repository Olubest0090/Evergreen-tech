"""Find counters for an enemy nation."""
from datetime import datetime, timezone

from evergreen.api.pw_client import PWClient
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.errors import UserError
from evergreen.models.fighter import Fighter
from evergreen.models.nation import Nation
from evergreen.services.counter_rules import rank
from evergreen.services.linking import parse_search
from evergreen.services.server import server_keys
from evergreen.utils.crypto import SecretBox

SHOWN = 15
FEATURE = "counter_dms"


class CounterService:
    def __init__(
        self, api: PWClient, guilds: GuildRepository, members: MemberRepository, box: SecretBox
    ) -> None:
        self._api, self._guilds, self._members, self._box = api, guilds, members, box

    async def find(
        self, guild_id: int, search: str, limit: int = SHOWN
    ) -> tuple[Nation, int, list[tuple[Fighter, int | None]]]:
        """(enemy, how many qualify, the strongest ones with their Discord ids)."""
        keys = await server_keys(self._guilds, self._box, guild_id)
        enemy = await self._api.find_nation(next(iter(keys.values())), parse_search(search))
        if not enemy:
            raise UserError("Nation not found.")
        fighters: list[Fighter] = []
        for alliance_id, key in keys.items():  # main alliance and extensions
            fighters += await self._api.fighters(key, alliance_id)
        ranked = rank(fighters, enemy.nation_id, enemy.score, datetime.now(timezone.utc))
        top = [(f, await self._members.user_of(f.nation_id)) for f in ranked[:limit]]
        return enemy, len(ranked), top

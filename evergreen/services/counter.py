"""Find counters for an enemy nation."""
from datetime import datetime, timezone

from evergreen.api.pw_client import PWClient
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.models.fighter import Fighter
from evergreen.models.nation import Nation
from evergreen.services.counter_rules import rank
from evergreen.services.linking import LinkError, parse_search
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
        rows = await self._guilds.credentials(guild_id)
        if not rows:
            raise LinkError("An administrator needs to run /setup first.")
        key = self._box.decrypt(rows[0]["api_key_enc"])
        enemy = await self._api.find_nation(key, parse_search(search))
        if not enemy:
            raise LinkError("Nation not found.")
        fighters: list[Fighter] = []
        for row in rows:  # main alliance and extensions
            own_key = self._box.decrypt(row["api_key_enc"])
            fighters += await self._api.fighters(own_key, row["alliance_id"])
        ranked = rank(fighters, enemy.nation_id, enemy.score, datetime.now(timezone.utc))
        top = [(f, await self._members.user_of(f.nation_id)) for f in ranked[:limit]]
        return enemy, len(ranked), top

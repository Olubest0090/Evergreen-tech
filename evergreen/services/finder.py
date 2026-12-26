"""Raid and war target search."""
from datetime import datetime, timezone

from evergreen.api.targets import TargetApi
from evergreen.db.repositories.coalitions import CoalitionRepository
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.models.target import Target
from evergreen.services.dnr_rules import is_protected
from evergreen.services.linking import LinkError
from evergreen.services.target_rules import rank
from evergreen.utils.crypto import SecretBox


class FinderService:
    def __init__(
        self,
        api: TargetApi,
        guilds: GuildRepository,
        members: MemberRepository,
        coalitions: CoalitionRepository,
        box: SecretBox,
    ) -> None:
        self._api, self._guilds, self._members = api, guilds, members
        self._coalitions, self._box = coalitions, box

    async def _start(self, guild_id: int, user_id: int):
        """(api key, own alliance ids, lowest score, highest score)."""
        rows = await self._guilds.credentials(guild_id)
        if not rows:
            raise LinkError("An administrator needs to run /setup first.")
        key = self._box.decrypt(rows[0]["api_key_enc"])
        nation_id = await self._members.nation_of(user_id)
        if not nation_id:
            raise LinkError("Link your nation first with /link.")
        me = await self._api.find_nation(key, nation_id)
        if not me:
            raise LinkError("Your nation could not be loaded.")
        own = {row["alliance_id"] for row in rows}
        return key, own, me.score * 0.75, me.score * 2.5

    async def raids(self, guild_id: int, user_id: int, days: int) -> tuple[list[Target], bool]:
        key, own, low, high = await self._start(guild_id, user_id)
        targets, complete = await self._api.search(key, low, high)
        blocs: dict[int, set[str]] = {}
        for row in await self._coalitions.all(guild_id):
            blocs.setdefault(row["alliance_id"], set()).add(row["bloc_type"])
        # Any failure here stops the search, so protected nations never slip through
        top_x = await self._coalitions.top_x(guild_id)
        top = await self._api.top_alliance_ids(key, top_x) if top_x else set()
        allowed = [
            t
            for t in targets
            if not is_protected(
                t.alliance_id, t.position, own, blocs.get(t.alliance_id, set()), top
            )
        ]
        return rank(allowed, datetime.now(timezone.utc), days), complete

    async def enemies(self, guild_id: int, user_id: int) -> tuple[list[Target], bool]:
        key, own, low, high = await self._start(guild_id, user_id)
        rows = await self._coalitions.all(guild_id)
        enemy_ids = sorted(
            {r["alliance_id"] for r in rows if r["bloc_type"] == "ENEMIES"} - own
        )
        if not enemy_ids:
            raise LinkError("Add an enemy first with /coalition add.")
        targets, complete = await self._api.search(key, low, high, enemy_ids)
        return rank(targets, datetime.now(timezone.utc)), complete

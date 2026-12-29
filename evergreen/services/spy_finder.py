"""Best enemy targets for a member's spies."""
from datetime import datetime, timezone

from evergreen.api.spy_targets import SpyTargetApi
from evergreen.db.repositories.coalitions import CoalitionRepository
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.errors import UserError
from evergreen.models.spy_target import SpyTarget
from evergreen.services import spy_math
from evergreen.services.server import server_keys
from evergreen.services.target_rules import idle_days
from evergreen.utils.crypto import SecretBox

# button -> (operations tried, how results are ranked)
GOALS = {
    "spies": (("spies",), "expected_value"),
    "aircraft": (("aircraft",), "expected_value"),
    "tanks": (("tanks",), "expected_value"),
    "ships": (("ships",), "expected_value"),
    "missiles": (("missiles",), "expected_value"),
    "nukes": (("nukes",), "expected_value"),
    "damage": (tuple(spy_math.OPERATIONS), "net_value"),
    "kills": (tuple(spy_math.OPERATIONS), "expected_value"),
}
Result = tuple[SpyTarget, spy_math.Plan]


def rank(
    goal: str, spies: int, satellite: bool, targets: list[SpyTarget], now: datetime
) -> list[Result]:
    operations, order = GOALS[goal]
    max_days = 2 if goal in ("missiles", "nukes") else 1
    results = []
    for target in targets:
        if not target.available or not target.last_active:
            continue
        if idle_days(target.last_active, now) >= max_days:
            continue
        plans = [
            p
            for name in operations
            if (p := spy_math.plan(spies, target, spy_math.OPERATIONS[name], satellite))
        ]
        if plans:
            results.append((target, max(plans, key=lambda p: getattr(p, order))))
    return sorted(results, key=lambda r: getattr(r[1], order), reverse=True)


class SpyFinderService:
    def __init__(
        self,
        api: SpyTargetApi,
        guilds: GuildRepository,
        members: MemberRepository,
        coalitions: CoalitionRepository,
        box: SecretBox,
    ) -> None:
        self._api, self._guilds, self._members = api, guilds, members
        self._coalitions, self._box = coalitions, box

    async def find(self, guild_id: int, user_id: int, goal: str) -> tuple[int, list[Result]]:
        """(the member's spies, ranked targets)."""
        keys = await server_keys(self._guilds, self._box, guild_id)
        nation_id = await self._members.nation_of(user_id)
        if not nation_id:
            raise UserError("Link your nation first with /link.")
        me = None
        for key in keys.values():  # spies are visible only to the member's own alliance
            me = await self._api.nation(key, nation_id)
            if me.spies is not None:
                break
        if me.spies is None:
            raise UserError("I can't see your spy count with the alliance's API key.")
        if me.spies == 0:
            raise UserError("You have no spies.")
        rows = await self._coalitions.all(guild_id)
        enemy_ids = sorted(
            {r["alliance_id"] for r in rows if r["bloc_type"] == "ENEMIES"} - set(keys)
        )
        if not enemy_ids:
            raise UserError("Add an enemy first with /coalition add.")
        low, high = (me.score * limit for limit in spy_math.RANGE)
        targets = await self._api.enemies(next(iter(keys.values())), enemy_ids, low, high)
        ranked = rank(goal, me.spies, me.spy_satellite, targets, datetime.now(timezone.utc))
        return me.spies, ranked

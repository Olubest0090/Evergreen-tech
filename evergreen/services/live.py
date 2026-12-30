"""Answer questions about live game data. No AI model, so nothing is made up."""
import re

from evergreen.api.game import GameApi
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.errors import UserError
from evergreen.models.nation import Nation
from evergreen.services import live_text
from evergreen.services.server import server_keys
from evergreen.utils.crypto import SecretBox

_WARS = re.compile(
    r"\b(what|show|list|check|how many)\b.{0,30}\bmy (current |active )?wars?\b"
    r"|\bwars? am i (in|fighting)\b",
    re.I,
)
_MINE = re.compile(
    r"\b(what|show|check|how)\b.{0,30}\bmy (nation|stats|score|city count|cities)\b", re.I
)
_OTHER = re.compile(r"nation/id=(\d+)|\bnation #?(\d{3,9})\b", re.I)
_COUNT = re.compile(
    r"\bhow many (?:members|nations|players|people)\b(?:\s+(?:are|is))?(?:\s+there)?"
    r"\s+(?:in|does)\s+(.+?)(?:\s+alliance)?(?:\s+have)?\s*[?.!]*$",
    re.I,
)
_OURS = {"our", "us", "we", "this", "my"}
NATION_URL = "https://politicsandwar.com/nation/id="


def alliance_asked(question: str) -> str | None:
    """The alliance in 'how many members are in X?', or '' for our own."""
    match = _COUNT.search(question.strip())
    if not match:
        return None
    name = match.group(1).strip()
    return "" if name.lower() in _OURS else name


def intent(question: str) -> tuple[str, int] | None:
    """('wars', 0), ('mine', 0), ('nation', id) or None."""
    if match := _OTHER.search(question):
        return "nation", int(match.group(1) or match.group(2))
    if _WARS.search(question):
        return "wars", 0
    if _MINE.search(question):
        return "mine", 0
    return None


def describe(nation: Nation) -> str:
    return (
        f"**{nation.name}** ({nation.leader})\n"
        f"Alliance: {nation.alliance_name}\n"
        f"Cities: {nation.cities} | Score: {nation.score:,.2f}\n"
        f"<{NATION_URL}{nation.nation_id}>"
    )


class LiveService:
    def __init__(
        self, api: GameApi, guilds: GuildRepository, members: MemberRepository, box: SecretBox
    ) -> None:
        self._api, self._guilds, self._members, self._box = api, guilds, members, box

    async def answer(self, guild_id: int, user_id: int, question: str) -> str | None:
        """None if the question is not about live data."""
        if (name := alliance_asked(question)) is not None:
            return await self._headcount(guild_id, name)
        if (general := await self._general(guild_id, question)) is not None:
            return general
        found = intent(question)
        if not found:
            return None
        kind, nation_id = found
        try:
            keys = await server_keys(self._guilds, self._box, guild_id)
            if kind != "nation":
                nation_id = await self._members.nation_of(user_id)
                if not nation_id:
                    return "Link your nation first with /link, then ask me again."
            if kind == "wars":
                return await self._wars(keys, nation_id)
            nation = await self._api.find_nation(next(iter(keys.values())), nation_id)
            return describe(nation) if nation else "I couldn't find that nation."
        except UserError as error:
            return str(error)

    async def _general(self, guild_id: int, question: str) -> str | None:
        """Prices, rankings, alliance profiles and nations by name."""
        resource = live_text.price_asked(question)
        top = live_text.top_asked(question)
        alliance = live_text.alliance_profile_asked(question)
        nation = live_text.nation_name_asked(question)
        if resource is None and top is None and not alliance and not nation:
            return None
        try:
            keys = await server_keys(self._guilds, self._box, guild_id)
        except UserError as error:
            return str(error)
        key = next(iter(keys.values()))
        if resource is not None:
            return live_text.price_reply(await self._api.prices(key), resource)
        if top is not None:
            return live_text.top_reply(await self._api.top(key, top))
        if alliance:
            found = await self._api.find_alliance(key, alliance)
            if not found:
                return "I couldn't find an alliance with that exact name."
            return live_text.profile_reply(await self._api.profile(key, found[0]))
        result = await self._api.find_nation(key, nation)
        return describe(result) if result else "I couldn't find a nation with that exact name."

    async def _headcount(self, guild_id: int, name: str) -> str | None:
        """None if no alliance has that name, so ordinary questions go on to chat."""
        try:
            keys = await server_keys(self._guilds, self._box, guild_id)
        except UserError as error:
            return str(error)
        own_id, key = next(iter(keys.items()))
        found = await self._api.find_alliance(key, name) if name else (own_id, "Our alliance")
        if not found and name.lower().startswith("the "):
            found = await self._api.find_alliance(key, name[4:])
        if not found:
            return None
        members, away, applicants = await self._api.headcount(key, found[0])
        return (
            f"**{found[1]}** has {members} members right now, "
            f"{away} of them in vacation mode, plus {applicants} applicants."
        )

    async def _wars(self, keys: dict[int, str], nation_id: int) -> str:
        lines = []
        for alliance_id, key in keys.items():
            for war in await self._api.active_wars(key, alliance_id):
                attacking = war.side == "offense"
                if nation_id != (war.attacker_id if attacking else war.defender_id):
                    continue
                enemy_id = war.defender_id if attacking else war.attacker_id
                enemy = war.defender_name if attacking else war.attacker_name
                lines.append(
                    f"{'⚔️ Attacking' if attacking else '🛡️ Defending'} "
                    f"[{enemy}](<{NATION_URL}{enemy_id}>), {war.turns_left} turns left"
                )
        return "\n".join(lines) or "You have no active wars in this alliance right now."

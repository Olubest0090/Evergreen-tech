"""Manage coalitions and check Do-Not-Raid."""
from evergreen.api.pw_client import PWClient
from evergreen.db.repositories.coalitions import CoalitionRepository
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.models.nation import Nation
from evergreen.services.dnr_rules import is_protected
from evergreen.services.linking import LinkError, parse_search
from evergreen.utils.crypto import SecretBox


class CoalitionService:
    def __init__(
        self,
        api: PWClient,
        guilds: GuildRepository,
        coalitions: CoalitionRepository,
        box: SecretBox,
    ) -> None:
        self._api, self._guilds, self._coalitions, self._box = api, guilds, coalitions, box

    async def _server(self, guild_id: int) -> tuple[str, set[int]]:
        """An API key and the server's own alliance ids."""
        rows = await self._guilds.credentials(guild_id)
        if not rows:
            raise LinkError("An administrator needs to run /setup first.")
        return self._box.decrypt(rows[0]["api_key_enc"]), {row["alliance_id"] for row in rows}

    async def add(self, guild_id: int, alliance: str, bloc: str) -> str:
        key, _ = await self._server(guild_id)
        found = await self._api.find_alliance(key, parse_search_alliance(alliance))
        if not found:
            raise LinkError("Alliance not found.")
        await self._coalitions.add(guild_id, found[0], found[1], bloc)
        return found[1]

    async def remove(self, guild_id: int, alliance: str, bloc: str) -> str:
        """Matches the saved list, so deleted alliances can still be removed."""
        wanted = alliance.strip().lower()
        for row in await self._coalitions.all(guild_id):
            names = (str(row["alliance_id"]), row["alliance_name"].lower())
            if row["bloc_type"] == bloc and wanted in names:
                await self._coalitions.remove(guild_id, row["alliance_id"], bloc)
                return row["alliance_name"]
        raise LinkError("That alliance is not on this list.")

    async def lists(self, guild_id: int) -> dict[str, list[str]]:
        grouped: dict[str, list[str]] = {}
        for row in await self._coalitions.all(guild_id):
            grouped.setdefault(row["bloc_type"], []).append(row["alliance_name"])
        return grouped

    async def set_top_x(self, guild_id: int, guild_name: str, top_x: int) -> None:
        await self._guilds.ensure(guild_id, guild_name)
        await self._coalitions.set_top_x(guild_id, top_x)

    async def check(self, guild_id: int, search: str) -> tuple[Nation, bool]:
        key, own = await self._server(guild_id)
        nation = await self._api.find_nation(key, parse_search(search))
        if not nation:
            raise LinkError("Nation not found.")
        rows = await self._coalitions.all(guild_id)
        blocs = {r["bloc_type"] for r in rows if r["alliance_id"] == nation.alliance_id}
        top_x = await self._coalitions.top_x(guild_id)
        top = await self._api.top_alliance_ids(key, top_x) if top_x else set()
        return nation, is_protected(nation.alliance_id, nation.position, own, blocs, top)


def parse_search_alliance(text: str) -> int | str:
    """An alliance id, otherwise the name."""
    text = text.strip()
    return int(text) if text.isdigit() else text

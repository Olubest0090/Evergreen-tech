"""Politics & War GraphQL API. Each call uses the caller's own key."""
import aiohttp

from evergreen.models.nation import Nation
from evergreen.models.war import War

API_URL = "https://api.politicsandwar.com/graphql"

_WAR = """id war_type turns_left
  attacker { id nation_name } defender { id nation_name }"""

_ALLIANCE_WARS = f"""query($id: [Int]) {{
  alliances(id: $id, first: 1) {{ data {{ nations {{
    alliance_position
    offensive_wars {{ {_WAR} }}
    defensive_wars {{ {_WAR} }}
  }} }} }}
}}"""

_KEY_OWNER = "query { me { nation { alliance_id alliance_position alliance { name } } } }"

_NATION = """query($id: [Int], $name: [String]) {
  nations(id: $id, nation_name: $name, first: 1) { data {
    id nation_name leader_name discord alliance_id score num_cities alliance { name }
  } }
}"""


class PWApiError(Exception):
    """The API failed. Messages never include the API key."""


class PWClient:
    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def _query(self, api_key: str, query: str, variables: dict | None = None) -> dict:
        try:
            async with self._session.post(
                API_URL,
                params={"api_key": api_key},
                json={"query": query, "variables": variables or {}},
            ) as response:
                body = await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            # 'from None': the original error can contain the URL with the key
            raise PWApiError(f"Request failed: {type(error).__name__}") from None
        if body.get("errors") or not body.get("data"):
            raise PWApiError("The API rejected the request (check the key or rate limit)")
        return body["data"]

    async def key_owner(self, api_key: str) -> dict:
        """The alliance and position of the nation that owns this key."""
        data = await self._query(api_key, _KEY_OWNER)
        return data["me"]["nation"]

    async def find_nation(self, api_key: str, search: int | str) -> Nation | None:
        """Look up a nation by id (int) or exact name (str)."""
        variables = {"id": [search]} if isinstance(search, int) else {"name": [search]}
        data = await self._query(api_key, _NATION, variables)
        rows = data["nations"]["data"]
        if not rows:
            return None
        raw = rows[0]
        return Nation(
            nation_id=int(raw["id"]),
            name=raw["nation_name"],
            leader=raw["leader_name"],
            discord=raw.get("discord") or "",
            alliance_id=int(raw.get("alliance_id") or 0),
            alliance_name=(raw.get("alliance") or {}).get("name") or "None",
            score=float(raw.get("score") or 0),
            cities=int(raw.get("num_cities") or 0),
        )

    async def active_wars(self, api_key: str, alliance_id: int) -> list[War]:
        data = await self._query(api_key, _ALLIANCE_WARS, {"id": [alliance_id]})
        alliances = data["alliances"]["data"]
        if not alliances:
            # An empty answer is not the same as "no wars"
            raise PWApiError(f"No data for alliance {alliance_id}")
        return parse_wars(alliances[0]["nations"])


def parse_wars(nations: list[dict]) -> list[War]:
    """Active wars of full members (applicants are skipped)."""
    wars: dict[tuple[int, str], War] = {}
    for nation in nations:
        if nation.get("alliance_position") == "APPLICANT":
            continue
        for side, field in (("offense", "offensive_wars"), ("defense", "defensive_wars")):
            for raw in nation.get(field) or []:
                if (raw.get("turns_left") or 0) <= 0:
                    continue
                attacker, defender = raw.get("attacker") or {}, raw.get("defender") or {}
                war = War(
                    war_id=int(raw["id"]),
                    side=side,
                    war_type=raw.get("war_type") or "?",
                    turns_left=int(raw["turns_left"]),
                    attacker_id=int(attacker.get("id") or 0),
                    attacker_name=attacker.get("nation_name") or "Unknown",
                    defender_id=int(defender.get("id") or 0),
                    defender_name=defender.get("nation_name") or "Unknown",
                )
                wars[(war.war_id, side)] = war
    return list(wars.values())

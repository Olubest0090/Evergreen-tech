"""Politics & War GraphQL API. Each call uses the caller's own key."""
import aiohttp

from evergreen.models.fighter import Fighter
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
    id nation_name leader_name discord alliance_id alliance_position score num_cities
    alliance { name }
  } }
}"""

_ALLIANCE = """query($id: [Int], $name: [String]) {
  alliances(id: $id, name: $name, first: 1) { data { id name } }
}"""

_TOP = """query($limit: Int) {
  alliances(first: $limit, orderBy: [{column: SCORE, order: DESC}]) { data { id } }
}"""

_FIGHTERS = """query($id: [Int]) {
  alliances(id: $id, first: 1) { data { nations {
    id nation_name alliance_position score soldiers tanks aircraft ships last_active
    pirate_economy advanced_pirate_economy offensive_wars { turns_left }
  } } }
}"""

_HEADCOUNT = """query($id: [Int]) {
  alliances(id: $id, first: 1) { data { nations { alliance_position vacation_mode_turns } } }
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
            position=raw.get("alliance_position") or "",
        )

    async def find_alliance(self, api_key: str, search: int | str) -> tuple[int, str] | None:
        """(id, name) of an alliance, by id (int) or exact name (str)."""
        variables = {"id": [search]} if isinstance(search, int) else {"name": [search]}
        rows = (await self._query(api_key, _ALLIANCE, variables))["alliances"]["data"]
        return (int(rows[0]["id"]), rows[0]["name"]) if rows else None

    async def headcount(self, api_key: str, alliance_id: int) -> tuple[int, int, int]:
        """(members, of them in vacation mode, applicants)."""
        rows = (await self._query(api_key, _HEADCOUNT, {"id": [alliance_id]}))["alliances"]["data"]
        if not rows:
            raise PWApiError(f"No data for alliance {alliance_id}")
        nations = rows[0]["nations"]
        members = [n for n in nations if n.get("alliance_position") != "APPLICANT"]
        away = sum(1 for n in members if n.get("vacation_mode_turns"))
        return len(members), away, len(nations) - len(members)

    async def top_alliance_ids(self, api_key: str, limit: int) -> set[int]:
        rows = (await self._query(api_key, _TOP, {"limit": limit}))["alliances"]["data"]
        if not rows:
            raise PWApiError("No alliance ranking returned")
        return {int(row["id"]) for row in rows}

    async def fighters(self, api_key: str, alliance_id: int) -> list[Fighter]:
        data = await self._query(api_key, _FIGHTERS, {"id": [alliance_id]})
        alliances = data["alliances"]["data"]
        if not alliances:
            raise PWApiError(f"No data for alliance {alliance_id}")
        return [parse_fighter(raw) for raw in alliances[0]["nations"]]

    async def active_wars(self, api_key: str, alliance_id: int) -> list[War]:
        data = await self._query(api_key, _ALLIANCE_WARS, {"id": [alliance_id]})
        alliances = data["alliances"]["data"]
        if not alliances:
            # An empty answer is not the same as "no wars"
            raise PWApiError(f"No data for alliance {alliance_id}")
        return parse_wars(alliances[0]["nations"])


def parse_fighter(raw: dict) -> Fighter:
    wars = raw.get("offensive_wars") or []
    if raw.get("advanced_pirate_economy"):
        max_wars = 7
    else:
        max_wars = 6 if raw.get("pirate_economy") else 5
    return Fighter(
        nation_id=int(raw["id"]),
        name=raw["nation_name"],
        position=raw.get("alliance_position") or "",
        score=float(raw.get("score") or 0),
        soldiers=raw.get("soldiers") or 0,
        tanks=raw.get("tanks") or 0,
        aircraft=raw.get("aircraft") or 0,
        ships=raw.get("ships") or 0,
        offensive_wars=sum(1 for war in wars if (war.get("turns_left") or 0) > 0),
        max_wars=max_wars,
        last_active=raw.get("last_active") or "",
    )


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

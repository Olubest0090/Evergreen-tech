"""Nation data for spy operations."""
from evergreen.api.pw_client import PWApiError, PWClient
from evergreen.models.spy_target import SpyTarget

MAX_PAGES = 10

_FIELDS = """id nation_name alliance { name } alliance_position score last_active war_policy
  espionage_available soldiers tanks aircraft ships missiles nukes spies
  spy_satellite surveillance_network central_intelligence_agency"""

_ONE = f"query($id: [Int]) {{ nations(id: $id, first: 1) {{ data {{ {_FIELDS} }} }} }}"

_MANY = f"""query($alliances: [Int], $min: Float, $max: Float, $page: Int) {{
  nations(alliance_id: $alliances, min_score: $min, max_score: $max,
          vmode: false, first: 500, page: $page) {{
    paginatorInfo {{ hasMorePages }}
    data {{ {_FIELDS} }}
  }}
}}"""


class SpyTargetApi(PWClient):
    async def nation(self, api_key: str, nation_id: int) -> SpyTarget:
        rows = (await self._query(api_key, _ONE, {"id": [nation_id]}))["nations"]["data"]
        if not rows:
            raise PWApiError(f"No data for nation {nation_id}")
        return parse_nation(rows[0])

    async def enemies(
        self, api_key: str, alliances: list[int], low: float, high: float
    ) -> list[SpyTarget]:
        found: list[SpyTarget] = []
        variables = {"alliances": alliances, "min": low, "max": high}
        for page in range(1, MAX_PAGES + 1):
            data = (await self._query(api_key, _MANY, {**variables, "page": page}))["nations"]
            found += [
                parse_nation(n) for n in data["data"] if n.get("alliance_position") != "APPLICANT"
            ]
            if not data["paginatorInfo"]["hasMorePages"]:
                return found
        raise PWApiError("Too many enemy nations to search")


def parse_nation(raw: dict) -> SpyTarget:
    return SpyTarget(
        nation_id=int(raw["id"]),
        name=raw["nation_name"],
        alliance=(raw.get("alliance") or {}).get("name") or "None",
        score=float(raw.get("score") or 0),
        last_active=raw.get("last_active") or "",
        policy=raw.get("war_policy") or "",
        available=raw.get("espionage_available") is not False,
        soldiers=raw.get("soldiers") or 0,
        tanks=raw.get("tanks") or 0,
        aircraft=raw.get("aircraft") or 0,
        ships=raw.get("ships") or 0,
        missiles=raw.get("missiles") or 0,
        nukes=raw.get("nukes") or 0,
        spies=raw.get("spies"),
        spy_satellite=bool(raw.get("spy_satellite")),
        surveillance_network=bool(raw.get("surveillance_network")),
        intelligence_agency=bool(raw.get("central_intelligence_agency")),
    )

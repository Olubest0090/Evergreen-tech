"""Search nations by score range."""
from evergreen.api.pw_client import PWClient
from evergreen.models.target import Target

MAX_PAGES = 10

_SEARCH = """query($min: Float, $max: Float, $alliances: [Int], $page: Int) {
  nations(min_score: $min, max_score: $max, alliance_id: $alliances,
          vmode: false, first: 500, page: $page) {
    paginatorInfo { hasMorePages }
    data {
      id nation_name alliance_id alliance_position alliance { name } score num_cities
      soldiers tanks aircraft ships beige_turns vacation_mode_turns last_active
      defensive_wars { turns_left }
    }
  }
}"""


class TargetApi(PWClient):
    async def search(
        self, api_key: str, low: float, high: float, alliances: list[int] | None = None
    ) -> tuple[list[Target], bool]:
        """(targets, complete). complete is False if the page limit was reached."""
        targets: list[Target] = []
        variables = {"min": low, "max": high}
        if alliances:
            variables["alliances"] = alliances
        for page in range(1, MAX_PAGES + 1):
            data = await self._query(api_key, _SEARCH, {**variables, "page": page})
            targets += [parse_target(raw) for raw in data["nations"]["data"]]
            if not data["nations"]["paginatorInfo"]["hasMorePages"]:
                return targets, True
        return targets, False


def parse_target(raw: dict) -> Target:
    wars = raw.get("defensive_wars") or []
    return Target(
        nation_id=int(raw["id"]),
        name=raw["nation_name"],
        alliance_id=int(raw.get("alliance_id") or 0),
        alliance_name=(raw.get("alliance") or {}).get("name") or "None",
        position=raw.get("alliance_position") or "",
        score=float(raw.get("score") or 0),
        cities=int(raw.get("num_cities") or 0),
        soldiers=raw.get("soldiers") or 0,
        tanks=raw.get("tanks") or 0,
        aircraft=raw.get("aircraft") or 0,
        ships=raw.get("ships") or 0,
        defensive_wars=sum(1 for war in wars if (war.get("turns_left") or 0) > 0),
        beige_turns=raw.get("beige_turns") or 0,
        vacation_turns=raw.get("vacation_mode_turns") or 0,
        last_active=raw.get("last_active") or "",
    )

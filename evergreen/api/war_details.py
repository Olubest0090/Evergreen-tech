"""Full data for one war."""
from evergreen.api.pw_client import PWApiError, PWClient
from evergreen.models.war_detail import Side, WarDetail

_NATION = """id nation_name alliance { name } alliance_position last_active score num_cities
  cities { infrastructure } war_policy soldiers tanks aircraft ships spies
  offensive_wars_count defensive_wars_count"""

_WAR = f"""query($id: [Int]) {{
  wars(id: $id, active: false, first: 1) {{ data {{
    id war_type turns_left reason date ground_control air_superiority naval_blockade
    att_resistance def_resistance att_points def_points att_peace def_peace
    attacker {{ {_NATION} }}
    defender {{ {_NATION} }}
  }} }}
}}"""


class WarDetailsApi(PWClient):
    async def war(self, api_key: str, war_id: int) -> WarDetail:
        rows = (await self._query(api_key, _WAR, {"id": [war_id]}))["wars"]["data"]
        if not rows:
            raise PWApiError(f"War {war_id} not found")
        return parse_war(rows[0])


def _side(raw: dict, war: dict, prefix: str) -> Side:
    return Side(
        nation_id=int(raw["id"]),
        name=raw["nation_name"],
        alliance=(raw.get("alliance") or {}).get("name") or "No alliance",
        position=raw.get("alliance_position") or "",
        last_active=raw.get("last_active") or "",
        score=float(raw.get("score") or 0),
        cities=int(raw.get("num_cities") or 0),
        infrastructure=sum(c.get("infrastructure") or 0 for c in raw.get("cities") or []),
        policy=raw.get("war_policy") or "",
        soldiers=raw.get("soldiers"),
        tanks=raw.get("tanks"),
        aircraft=raw.get("aircraft"),
        ships=raw.get("ships"),
        spies=raw.get("spies"),
        offensive_wars=raw.get("offensive_wars_count") or 0,
        defensive_wars=raw.get("defensive_wars_count") or 0,
        resistance=int(war.get(f"{prefix}_resistance") or 0),
        action_points=int(war.get(f"{prefix}_points") or 0),
        offers_peace=bool(war.get(f"{prefix}_peace")),
    )


def parse_war(raw: dict) -> WarDetail:
    return WarDetail(
        war_id=int(raw["id"]),
        war_type=raw.get("war_type") or "",
        turns_left=int(raw.get("turns_left") or 0),
        reason=raw.get("reason") or "",
        declared=raw.get("date") or "",
        ground_control=int(raw.get("ground_control") or 0),
        air_superiority=int(raw.get("air_superiority") or 0),
        blockade=int(raw.get("naval_blockade") or 0),
        attacker=_side(raw["attacker"], raw, "att"),
        defender=_side(raw["defender"], raw, "def"),
    )

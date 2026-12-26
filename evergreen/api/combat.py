"""Armies and active wars."""
from evergreen.api.pw_client import PWApiError, PWClient
from evergreen.models.combat import Army, WarState

_ARMY = """query($id: [Int]) {
  nations(id: $id, first: 1) { data { id nation_name soldiers tanks aircraft ships } }
}"""

_WARS = """query($id: [Int]) {
  wars(nation_id: $id, active: true, first: 50) { data {
    att_id def_id turns_left att_points def_points att_resistance def_resistance
    air_superiority ground_control naval_blockade
  } }
}"""


class CombatApi(PWClient):
    async def army(self, api_key: str, nation_id: int) -> Army:
        rows = (await self._query(api_key, _ARMY, {"id": [nation_id]}))["nations"]["data"]
        if not rows:
            raise PWApiError(f"No data for nation {nation_id}")
        raw = rows[0]
        return Army(
            int(raw["id"]),
            raw["nation_name"],
            raw.get("soldiers") or 0,
            raw.get("tanks") or 0,
            raw.get("aircraft") or 0,
            raw.get("ships") or 0,
        )

    async def war_between(self, api_key: str, our_id: int, enemy_id: int) -> WarState | None:
        rows = (await self._query(api_key, _WARS, {"id": [our_id]}))["wars"]["data"]
        return find_war(rows, our_id, enemy_id)


def find_war(rows: list[dict], our_id: int, enemy_id: int) -> WarState | None:
    for raw in rows:
        attacker, defender = int(raw["att_id"]), int(raw["def_id"])
        if {attacker, defender} != {our_id, enemy_id} or (raw.get("turns_left") or 0) <= 0:
            continue
        ours, theirs = ("att", "def") if attacker == our_id else ("def", "att")
        return WarState(
            our_points=int(raw.get(f"{ours}_points") or 0),
            their_points=int(raw.get(f"{theirs}_points") or 0),
            our_resistance=int(raw.get(f"{ours}_resistance") or 0),
            their_resistance=int(raw.get(f"{theirs}_resistance") or 0),
            air_superiority=int(raw.get("air_superiority") or 0),
            ground_control=int(raw.get("ground_control") or 0),
            blockade=int(raw.get("naval_blockade") or 0),
        )
    return None

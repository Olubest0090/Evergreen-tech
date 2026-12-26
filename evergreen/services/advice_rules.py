"""What to do next in a war. Pure logic."""
from evergreen.models.combat import Army, WarState
from evergreen.services.battle_math import Odds

AIR_COST = 4
GROUND_COST = 3


def next_move(state: WarState, us: Army, enemy: Army, air: Odds) -> str:
    points = state.our_points
    if state.air_superiority == enemy.nation_id:
        if points >= AIR_COST:
            return "Airstrike enemy aircraft to break their air superiority."
        return f"Wait for {AIR_COST} action points to contest the air."
    if state.air_superiority != us.nation_id and enemy.aircraft > 0:
        if points >= AIR_COST and air.immense >= 0.35:
            return "Airstrike enemy aircraft to take air superiority."
    if points >= GROUND_COST:
        return "Ground attack."
    return f"Wait for {GROUND_COST} action points."

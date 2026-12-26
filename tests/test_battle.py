from evergreen.api.combat import find_war
from evergreen.models.combat import Army, WarState
from evergreen.services.advice_rules import next_move
from evergreen.services.battle_math import battle_odds, round_chance


def test_odds():
    assert abs(round_chance(100, 100) - 0.5) < 1e-9
    assert round_chance(250, 100) == 1
    assert round_chance(100, 250) == 0
    assert abs(sum(battle_odds(130, 100).chances) - 1) < 1e-9
    assert abs(round_chance(130, 100) + round_chance(100, 130) - 1) < 1e-9


def test_find_war_swaps_sides():
    row = {"att_id": "2", "def_id": "1", "turns_left": 9, "att_points": 4, "def_points": 7}
    war = find_war([row], 1, 2)
    assert (war.our_points, war.their_points) == (7, 4)


def test_contest_enemy_air_first():
    us, them = Army(1, "a", 0, 0, 100, 0), Army(2, "b", 0, 0, 100, 0)
    war = WarState(6, 6, 100, 100, 2, 0, 0)
    assert "break their air" in next_move(war, us, them, battle_odds(100, 100))

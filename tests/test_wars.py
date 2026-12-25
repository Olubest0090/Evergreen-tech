from evergreen.api.pw_client import parse_wars


def _war(war_id, turns):
    return {"id": str(war_id), "turns_left": turns, "attacker": {"id": "1"}, "defender": None}


def test_skips_applicants_and_finished_wars():
    nations = [
        {"alliance_position": "MEMBER", "offensive_wars": [_war(10, 5), _war(11, 0)]},
        {"alliance_position": "APPLICANT", "defensive_wars": [_war(12, 5)]},
    ]
    assert [(w.war_id, w.side) for w in parse_wars(nations)] == [(10, "offense")]

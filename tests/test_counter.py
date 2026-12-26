from datetime import datetime, timezone

from evergreen.api.pw_client import parse_fighter
from evergreen.services.counter_rules import is_fresh, rank

NOW = datetime(2027, 1, 10, tzinfo=timezone.utc)


def _fighter(nation_id, **extra):
    raw = {"id": nation_id, "nation_name": "n", "score": 1000, "alliance_position": "MEMBER"}
    return parse_fighter({**raw, **extra})


def test_rank_filters_and_sorts():
    fighters = [
        _fighter(1, aircraft=10),
        _fighter(2, aircraft=20),
        _fighter(3, alliance_position="APPLICANT"),
        _fighter(4, offensive_wars=[{"turns_left": 3}] * 5),
        _fighter(5, last_active="2027-01-01T00:00:00+00:00"),
        _fighter(6, score=100),
    ]
    assert [f.nation_id for f in rank(fighters, 99, 1500, NOW)] == [2, 1]


def test_only_new_wars_are_fresh():
    assert is_fresh(60)
    assert not is_fresh(40)

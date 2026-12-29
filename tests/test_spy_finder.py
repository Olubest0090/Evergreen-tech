from datetime import datetime, timezone

from evergreen.api.spy_targets import parse_nation
from evergreen.services import spy_math
from evergreen.services.spy_finder import rank

NOW = datetime(2027, 1, 10, tzinfo=timezone.utc)


def _target(nation_id=1, **extra):
    raw = {"id": nation_id, "nation_name": "n", "spies": 20, "aircraft": 1000,
           "last_active": "2027-01-09T20:00:00+00:00"}
    return parse_nation({**raw, **extra})


def test_odds_and_spies_needed_agree():
    target = _target()
    for operation in spy_math.OPERATIONS.values():
        needed = spy_math.spies_needed(target, 3, operation)
        assert abs(spy_math.odds(needed, target, 3, operation) - 100) < 1e-6


def test_hidden_spies_are_assumed_full():
    assert spy_math.defending_spies(_target(spies=None)) == 50
    hidden = _target(spies=None, central_intelligence_agency=True)
    assert spy_math.defending_spies(hidden) == 60


def test_plan_and_filters():
    plan = spy_math.plan(60, _target(), spy_math.OPERATIONS["aircraft"], False)
    assert plan.spies <= 60 and plan.kills == 30
    targets = [
        _target(1),
        _target(2, aircraft=2000),
        _target(3, espionage_available=False),
        _target(4, last_active="2027-01-01T00:00:00+00:00"),
    ]
    assert [t.nation_id for t, _ in rank("aircraft", 60, False, targets, NOW)] == [2, 1]

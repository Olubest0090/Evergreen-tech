from datetime import datetime, timezone

from evergreen.api.targets import parse_target
from evergreen.services.target_rules import rank

NOW = datetime(2027, 1, 10, tzinfo=timezone.utc)


def _target(nation_id, **extra):
    raw = {"id": nation_id, "nation_name": "n", "num_cities": 10}
    return parse_target({**raw, "last_active": "2026-12-01T00:00:00+00:00", **extra})


def test_only_open_and_idle_targets():
    targets = [
        _target(1),
        _target(2, num_cities=20),
        _target(3, beige_turns=2),
        _target(4, defensive_wars=[{"turns_left": 3}] * 3),
        _target(5, last_active="2027-01-09T00:00:00+00:00"),
    ]
    assert [t.nation_id for t in rank(targets, NOW, 7)] == [2, 1]

from datetime import datetime, timezone

from evergreen.models.war import War
from evergreen.services.war_room_rules import group_by_enemy, is_expired


def test_one_room_per_enemy():
    wars = [
        War(1, "defense", "RAID", 5, 9, "Foe", 1, "A"),
        War(2, "offense", "RAID", 5, 2, "B", 9, "Foe"),
    ]
    enemies = group_by_enemy(wars)
    assert list(enemies) == [9]
    assert enemies[9].our_nations == {1, 2}


def test_room_expires_after_six_hours():
    now = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
    assert is_expired("2027-01-01T06:00:00+00:00", now)
    assert not is_expired("2027-01-01T07:00:00+00:00", now)

from datetime import datetime, timedelta, timezone

from evergreen.services.outreach_rules import content_hash, find_targets, may_send

NOW = datetime(2027, 1, 10, tzinfo=timezone.utc)


def _sent(hours, digest="a"):
    return {"sent_at": (NOW - timedelta(hours=hours)).isoformat(), "content_hash": digest}


def test_game_limits():
    assert may_send([], "a", NOW)
    assert not may_send([_sent(59, "other")], "a", NOW)
    assert not may_send([_sent(59 * 24)], "a", NOW)
    assert may_send([_sent(61, "other")], "a", NOW)
    assert may_send([_sent(61 * 24)], "a", NOW)
    assert content_hash("x", "y") != content_hash("x", "z")


def test_new_and_left():
    def nation(nation_id, founded_days, active_days=0, **extra):
        return {
            "id": nation_id,
            "date": (NOW - timedelta(days=founded_days)).isoformat(),
            "last_active": (NOW - timedelta(days=active_days)).isoformat(),
            **extra,
        }

    nations = [nation(1, 0), nation(2, 30), nation(3, 30), nation(4, 30, 10), nation(5, 0, 0)]
    nations[4]["vacation_mode_turns"] = 5
    assert find_targets(nations, {3}, NOW) == ([1], [2])
    assert find_targets(nations, None, NOW) == ([1], [])

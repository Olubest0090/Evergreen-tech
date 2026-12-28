from datetime import datetime, timezone

from evergreen.api.war_details import parse_war
from evergreen.services.war_card import meter, status, table, us_and_them

NOW = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)


def _nation(nation_id, **extra):
    return {"id": nation_id, "nation_name": "n", "soldiers": 178708, "spies": None, **extra}


def _war(**extra):
    raw = {"id": 5, "turns_left": 44, "att_resistance": 100, "def_resistance": 89,
           "def_points": 6, "attacker": _nation(1), "defender": _nation(2)}
    return parse_war({**raw, **extra})


def test_card_is_seen_from_our_side():
    us, them = us_and_them(_war(), 2)
    assert (us.nation_id, them.nation_id) == (2, 1)
    assert meter(us) == "▰▰▰▰▰▰▰▰▰▱ 89/100 · 6/12 AP"


def test_table_fits_a_phone_and_shows_hidden_values():
    text = table(*us_and_them(_war(), 2), NOW)
    assert max(len(line) for line in text.split("\n")) <= 29
    assert "?" in text and "178,708" in text


def test_status():
    assert status(_war()) == "Active"
    assert status(_war(turns_left=0)) == "Ended"
    assert status(_war(att_peace=True)) == "Peace offered"

from datetime import datetime, timezone

from evergreen.api.audit import parse_member
from evergreen.services.audit_rules import missing_buildings, readiness, report

NOW = datetime(2027, 1, 10, tzinfo=timezone.utc)
CITY = {"barracks": 5, "factory": 5, "hangar": 5, "drydock": 1}


def test_readiness_and_gaps():
    member = parse_member({"nation_name": "a", "soldiers": 15000, "cities": [CITY]})
    assert readiness(member) == 25
    assert missing_buildings(member) == {"drydock": 2}


def test_vacation_and_applicants_are_left_out():
    members = [
        parse_member({"nation_name": "a", "vacation_mode_turns": 5}),
        parse_member({"nation_name": "b", "alliance_position": "APPLICANT"}),
    ]
    assert "Members checked: 0" in report(members, NOW)

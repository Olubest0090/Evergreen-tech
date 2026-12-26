from evergreen.api.spies import parse_counts
from evergreen.models.spy import SpyCount
from evergreen.services.spy_alerts import loss_of


def test_hidden_and_applicant_counts_are_skipped():
    nations = [
        {"id": "1", "nation_name": "a", "spies": None},
        {"id": "2", "nation_name": "b", "spies": 0, "alliance_position": "MEMBER"},
        {"id": "3", "nation_name": "c", "spies": 5, "alliance_position": "APPLICANT"},
    ]
    assert [c.nation_id for c in parse_counts(nations)] == [2]


def test_only_a_drop_is_a_loss():
    count = SpyCount(1, "a", 40)
    assert loss_of(count, None) is None
    assert loss_of(count, 30) is None
    assert loss_of(count, 50).before == 50

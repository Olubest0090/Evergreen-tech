from evergreen.services.room_rules import category_name, has_left, parse_topic, topic_for


def test_city_brackets():
    assert category_name(0) == category_name(10) == "Members C1-10"
    assert category_name(11) == "Members C11-20"


def test_topic_round_trip():
    assert parse_topic(topic_for(1, 2, 3)) == (1, 2, 3)
    assert parse_topic("general chat") is None


def test_unmanaged_alliances_are_never_removed():
    assert has_left(1, 5, {1}, set())
    assert not has_left(2, 5, {1}, set())
    assert not has_left(1, 5, {1}, {5})

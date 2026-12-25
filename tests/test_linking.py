from evergreen.services.linking import parse_search, tag_matches


def test_parse_search():
    assert parse_search(" 123 ") == 123
    assert parse_search("https://politicsandwar.com/nation/id=456") == 456
    assert parse_search("Green Land") == "Green Land"


def test_tag_matches_username_only():
    assert tag_matches("@Tech#1234", "tech")
    assert not tag_matches("", "tech")
    assert not tag_matches("someone", "tech")

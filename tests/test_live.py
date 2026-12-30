from evergreen.services.live import intent


def test_live_questions():
    assert intent("what wars am I in?") == ("wars", 0)
    assert intent("Show me my stats") == ("mine", 0)
    assert intent("who is https://politicsandwar.com/nation/id=372560") == ("nation", 372560)


def test_ordinary_talk_is_left_to_chat():
    assert intent("my wars are so frustrating") is None
    assert intent("how are you?") is None

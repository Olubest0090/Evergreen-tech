from evergreen.services.live import alliance_asked, intent


def test_live_questions():
    assert intent("what wars am I in?") == ("wars", 0)
    assert intent("Show me my stats") == ("mine", 0)
    assert intent("who is https://politicsandwar.com/nation/id=372560") == ("nation", 372560)


def test_ordinary_talk_is_left_to_chat():
    assert intent("my wars are so frustrating") is None
    assert intent("how are you?") is None


def test_member_count_questions():
    assert alliance_asked("hey how many members are in singularity") == "singularity"
    assert alliance_asked("How many nations does The Knights Radiant have?") == "The Knights Radiant"
    assert alliance_asked("how many members are in our alliance?") == ""
    assert alliance_asked("how many days in a year?") is None

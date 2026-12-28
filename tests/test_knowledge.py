from evergreen.services.knowledge_rules import best_answer, parse_lines

GAME = [
    {"keywords": "mmr, minimum military requirement", "answer": "def"},
    {"keywords": "map, military action point", "answer": "map"},
    {"keywords": "airstrike cost, airstrike map", "answer": "four"},
]


def _ask(question, server=()):
    entry = best_answer(question, list(server), GAME)
    return entry["answer"] if entry else None


def test_most_specific_answer_wins():
    assert _ask("What is MAP?") == "map"
    assert _ask("How many MAPs does an airstrike cost?") == "four"
    assert _ask("What does MMR mean?") == "def"
    assert _ask("What is a minimum military requirement?") == "def"


def test_never_guesses():
    assert _ask("What is a QZX in war?") is None
    assert _ask("What MMR does Evergreen require?") is None
    ours = [{"keywords": "mmr", "answer": "ours"}]
    assert _ask("What MMR does Evergreen require?", ours) == "ours"


def test_import_lines():
    assert parse_lines("# note\nofficers | A, B\nbroken line\n") == ([("officers", "A, B")], 1)

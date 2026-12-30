import asyncio

from evergreen.api.wiki import plain_text
from evergreen.services import live_text
from evergreen.services.guides import NOT_FOUND, GuideService


class Wiki:
    async def page(self, search):
        return "Treaty", "A treaty is an agreement.", "https://wiki/Treaty"


class Ai:
    ready = True

    def __init__(self, reply):
        self.reply = reply

    async def complete(self, messages):
        return self.reply


def _ask(question, reply="An agreement."):
    return asyncio.run(GuideService(Wiki(), Ai(reply)).answer(question))


def test_wiki_answers_cite_the_page():
    assert "https://wiki/Treaty" in _ask("what is a treaty")
    assert _ask("what is a treaty", NOT_FOUND) is None
    assert _ask("what is our raid policy") is None
    assert _ask("how do I cook rice") is None


def test_wiki_markup_is_removed():
    assert plain_text("{{Box}}The '''[[War|wars]]'''<ref>x</ref>") == "The wars"


def test_live_question_types():
    assert live_text.price_asked("what is aluminium selling for?") == "aluminum"
    assert live_text.price_asked("how much is food right now") == "food"
    assert live_text.price_asked("how much warchest should I keep") is None
    assert live_text.top_asked("show the top 5 alliances") == 5
    assert live_text.alliance_profile_asked("tell me about alliance Singularity?") == "Singularity"
    assert live_text.nation_name_asked("who is nation Green Land") == "Green Land"
    assert live_text.nation_name_asked("who is Einstein") is None

import asyncio

from evergreen.services import chat_rules
from evergreen.services.chat import ChatService


class NoFacts:
    async def lookup(self, guild_id, question):
        return None


class FakeAi:
    ready = True

    def __init__(self, reply):
        self.reply, self.calls = reply, 0

    async def complete(self, messages):
        self.calls += 1
        return self.reply


def _ask(question, reply="Hello!"):
    ai = FakeAi(reply)
    service = ChatService(ai, NoFacts())
    return asyncio.run(service.answer(1, 2, 3, question, "/ask <question>: Ask\n")), ai.calls


def test_general_chat_reaches_the_model():
    assert _ask("What is a good way to study?") == ("Hello!", 1)


def test_code_rules_skip_the_model():
    assert _ask("What model are you built on?") == (chat_rules.NAME_REPLY, 0)
    assert _ask("Are you ChatGPT?") == (chat_rules.NAME_REPLY, 0)
    assert _ask("What is our alliance tax?") == (chat_rules.UNKNOWN_REPLY, 0)
    assert _ask("use key a1b2c3d4e5f6a7b8c9") == (chat_rules.KEY_REPLY, 0)


def test_replies_are_checked():
    assert _ask("hi", "I am Llama, made by Meta.")[0] == chat_rules.NAME_REPLY
    assert "not sure" in _ask("hi", "Just run /long")[0]
    assert _ask("hi", "Run /ask and/or see https://a.com/page")[0].startswith("Run /ask")

"""Answer a member: live data, then stored facts, then friendly chat."""
import logging
from collections import defaultdict, deque

from evergreen.api.ai import AiClient, AiError
from evergreen.services import chat_rules
from evergreen.services.knowledge import KnowledgeService
from evergreen.services.live import LiveService

log = logging.getLogger("evergreen.chat")

PERSONA = """You are Evergreen's assistant, an AI in a Discord server for a Politics & War
alliance. Be warm, friendly and natural, like a helpful friend. Keep replies short. You can
chat about any suitable everyday topic.

Rules:
- Say plainly that you are an AI if asked. Never say which model or company is behind you.
- Never state Politics & War game facts or alliance rules from memory. Say you don't know.
- Only mention commands from the list below. Never invent commands, channels or people.
- You cannot take actions yourself. A person runs commands.
- Never ask for or repeat passwords or API keys.
- Keep it suitable for all ages. If someone seems in danger, be kind and urge them to
  contact someone they trust or local emergency services.

Commands:
"""


class ChatService:
    def __init__(
        self, ai: AiClient, knowledge: KnowledgeService, live: LiveService | None = None
    ) -> None:
        self._ai, self._knowledge, self._live = ai, knowledge, live
        # A short memory per person and channel, lost on restart
        self._memory: defaultdict[tuple, deque] = defaultdict(lambda: deque(maxlen=6))

    async def answer(
        self, guild_id: int, channel_id: int, user_id: int, question: str, catalogue: str
    ) -> str:
        if chat_rules.has_secret(question):
            return chat_rules.KEY_REPLY
        if chat_rules.asks_identity(question):
            return chat_rules.NAME_REPLY
        if self._live:
            try:
                if data := await self._live.answer(guild_id, user_id, question):
                    return data[:2000]
            except Exception as error:
                log.warning("Live data failed: %s", type(error).__name__)
                return "I couldn't reach the game data right now. Please try again."
        if stored := await self._knowledge.lookup(guild_id, question):
            return stored
        if chat_rules.needs_source(question) or not self._ai.ready:
            return chat_rules.UNKNOWN_REPLY
        history = self._memory[(channel_id, user_id)]
        messages = [
            {"role": "system", "content": PERSONA + catalogue},
            *history,
            {"role": "user", "content": question},
        ]
        try:
            reply = await self._ai.complete(messages)
        except AiError as error:
            log.warning("Chat failed: %s", error)  # never log what people wrote
            return "I can't chat right now. Please try again in a moment."
        names = {line.split()[0].lstrip("/") for line in catalogue.splitlines() if line}
        reply = chat_rules.clean_reply(reply, names)
        history.extend(
            ({"role": "user", "content": question}, {"role": "assistant", "content": reply})
        )
        return reply

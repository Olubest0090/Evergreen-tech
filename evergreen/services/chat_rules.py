"""Checks around the chat model. Pure logic, enforced in code rather than by prompt."""
import re

NAME_REPLY = (
    "I'm Evergreen's AI assistant. I don't share which model is behind me, "
    "but I'm happy to help."
)
KEY_REPLY = "That looks like a secret key. I won't use it, so please replace it."
UNKNOWN_REPLY = "I don't know. I have no verified answer for that, so please ask government."

_IDENTITY = re.compile(
    r"(what|which)\b.{0,30}\b(model|llm|ai)\b.{0,30}\b(you|built|based|using|use|power)"
    r"|\bare you (chatgpt|gpt|claude|gemini|llama|grok|deepseek|mistral)"
    r"|\bwho (made|trained) you\b",
    re.I,
)
# Facts about these need a stored source
_STRICT = re.compile(
    r"\b(evergreen|our alliance|pnw|politics (and|&) war|mmr|warchest|war chest|beige|infra"
    r"|airstrikes?|blockade|spies|war range|grants?|nation score|resistance)\b",
    re.I,
)
_ABOUT_BOT = re.compile(r"\bcommands?\b|\bbot\b|(?<!\w)/[a-z]", re.I)
_SECRET = re.compile(r"\b(gsk_|sk-|eyJ)[A-Za-z0-9._-]{20,}|\b(?=\d*[a-f])[a-f0-9]{14,}\b")
_SELF_NAME = re.compile(
    r"\bI(?:'m| am)\b[^.\n]{0,60}\b(llama|gpt|openai|chatgpt|claude|anthropic|gemini|mistral"
    r"|groq|qwen|deepseek|meta ai)\b",
    re.I,
)
_SLASH = re.compile(r"(?<![\w/<:.\\-])/([a-z][a-z_-]+)")


def asks_identity(question: str) -> bool:
    return bool(_IDENTITY.search(question))


def has_secret(question: str) -> bool:
    return bool(_SECRET.search(question))


def needs_source(question: str) -> bool:
    return bool(_STRICT.search(question)) and not _ABOUT_BOT.search(question)


def clean_reply(reply: str, commands: set[str]) -> str:
    """Stops the model naming itself or inventing commands."""
    if _SELF_NAME.search(reply):
        return NAME_REPLY
    if any(name not in commands for name in _SLASH.findall(reply)):
        return "I'm not sure of the right command for that. Type / to see the real list."
    return reply[:2000]

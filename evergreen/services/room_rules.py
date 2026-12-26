"""Where member rooms go and which ones to remove. Pure logic."""
import re

TOPIC = "evergreen-room:"
BRACKET = 10
CATEGORY_LIMIT = 50


def category_name(cities: int) -> str:
    low = (max(cities, 1) - 1) // BRACKET * BRACKET + 1
    return f"Members C{low}-{low + BRACKET - 1}"


def topic_for(alliance_id: int, nation_id: int, user_id: int) -> str:
    return f"{TOPIC}{alliance_id}:{nation_id}:{user_id}"


def parse_topic(topic: str | None) -> tuple[int, int, int] | None:
    """(alliance id, nation id, user id) for a member room."""
    match = re.fullmatch(rf"{TOPIC}(\d+):(\d+):(\d+)", topic or "")
    return tuple(int(part) for part in match.groups()) if match else None


def has_left(alliance_id: int, nation_id: int, linked: set[int], members: set[int]) -> bool:
    """Only rooms of alliances this server still manages are ever removed."""
    return alliance_id in linked and nation_id not in members

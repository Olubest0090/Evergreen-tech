"""Recognise live data questions and write the replies. Pure logic."""
import re

from evergreen.api.game import RESOURCES

ALLIANCE_URL = "https://politicsandwar.com/alliance/id="
_RESOURCE = re.compile(rf"\b({'|'.join(RESOURCES)}|aluminium|gas|credits?)\b", re.I)
_PRICE = re.compile(r"\b(price|prices|selling|worth|market|how much is)\b", re.I)
_TOP = re.compile(r"\btop\s+(\d{1,2}\s+)?alliances\b", re.I)
_ALLIANCE = re.compile(
    r"\b(?:tell me about|info on|stats (?:for|of)|score (?:of|for)|rank (?:of|for))\s+"
    r"(?:the\s+)?alliance\s+(.+?)\s*[?.!]*$",
    re.I,
)
_NATION = re.compile(r"\b(?:who is|look ?up|stats (?:for|of))\s+nation\s+(?!\d)(.+?)\s*[?.!]*$", re.I)


def price_asked(question: str) -> str | None:
    """A resource name, '' for all prices, or None."""
    if not _PRICE.search(question):
        return None
    if found := _RESOURCE.search(question):
        name = found.group(1).lower()
        return {"aluminium": "aluminum", "gas": "gasoline", "credit": "credits"}.get(name, name)
    return "" if re.search(r"\b(market|trade|resource) prices?\b", question, re.I) else None


def top_asked(question: str) -> int | None:
    found = _TOP.search(question)
    return min(int(found.group(1) or 10), 25) if found else None


def alliance_profile_asked(question: str) -> str | None:
    found = _ALLIANCE.search(question)
    return found.group(1) if found else None


def nation_name_asked(question: str) -> str | None:
    found = _NATION.search(question)
    return found.group(1) if found else None


def price_reply(row: dict, resource: str) -> str:
    names = [resource] if resource else [*RESOURCES, "credits"]
    lines = [f"{name.title()}: ${float(row[name]):,.0f}" for name in names]
    return "\n".join([f"**Average market price** ({str(row.get('date'))[:10]})", *lines])


def _totals(alliance: dict) -> tuple[int, int]:
    members = [n for n in alliance["nations"] if n.get("alliance_position") != "APPLICANT"]
    return len(members), sum(n.get("num_cities") or 0 for n in members)


def profile_reply(alliance: dict) -> str:
    members, cities = _totals(alliance)
    average = cities / members if members else 0
    return (
        f"**{alliance['name']}** ({alliance.get('acronym') or '-'})\n"
        f"Score: {float(alliance.get('score') or 0):,.0f} | Colour: {alliance.get('color')}\n"
        f"Members: {members} | Cities: {cities} (average {average:.1f})\n"
        f"<{ALLIANCE_URL}{alliance['id']}>"
    )


def top_reply(alliances: list[dict]) -> str:
    lines = [
        f"{rank}. {a['name']}: {float(a.get('score') or 0):,.0f} score, {_totals(a)[0]} members"
        for rank, a in enumerate(alliances, 1)
    ]
    return "\n".join(["**Top alliances by score**", *lines])

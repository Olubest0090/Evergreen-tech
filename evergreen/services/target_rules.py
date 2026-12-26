"""Filter and rank targets. Pure logic."""
from datetime import datetime, timezone

from evergreen.models.target import Target

DEFENSIVE_SLOTS = 3


def idle_days(last_active: str, now: datetime) -> int:
    """Unknown activity counts as active."""
    try:
        seen = datetime.fromisoformat(last_active.replace("Z", "+00:00"))
    except ValueError:
        return 0
    if seen.tzinfo is None:
        seen = seen.replace(tzinfo=timezone.utc)
    return max((now - seen).days, 0)


def is_open(t: Target) -> bool:
    """Can be declared on right now."""
    return t.vacation_turns == 0 and t.beige_turns == 0 and t.defensive_wars < DEFENSIVE_SLOTS


def rank(targets: list[Target], now: datetime, min_idle_days: int = 0) -> list[Target]:
    """Open targets, best first. A rough order, not a loot prediction."""

    def value(t: Target) -> int:
        idle = min(idle_days(t.last_active, now), 150)
        free = DEFENSIVE_SLOTS - t.defensive_wars
        return t.cities * 220_000 + idle * 55_000 + free * 1_500_000

    found = [t for t in targets if is_open(t) and idle_days(t.last_active, now) >= min_idle_days]
    return sorted(found, key=value, reverse=True)

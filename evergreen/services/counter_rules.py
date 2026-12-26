"""Who can counter an enemy. Pure logic."""
from datetime import datetime, timedelta, timezone

from evergreen.models.fighter import Fighter

MAX_IDLE = timedelta(hours=72)
FRESH_TURNS = 57  # wars start with 60 turns


def is_fresh(turns_left: int) -> bool:
    """Only new wars trigger DMs, so a first check does not message everyone."""
    return turns_left >= FRESH_TURNS


def in_range(attacker_score: float, target_score: float) -> bool:
    return attacker_score * 0.75 <= target_score <= attacker_score * 2.5


def is_idle(last_active: str, now: datetime) -> bool:
    """Unknown activity does not count as idle."""
    try:
        seen = datetime.fromisoformat(last_active.replace("Z", "+00:00"))
    except ValueError:
        return False
    if seen.tzinfo is None:
        seen = seen.replace(tzinfo=timezone.utc)
    return now - seen >= MAX_IDLE


def strength(f: Fighter) -> int:
    return f.soldiers + f.tanks * 10 + f.aircraft * 40 + f.ships * 60


def rank(fighters: list[Fighter], enemy_id: int, enemy_score: float, now: datetime) -> list[Fighter]:
    """Eligible members, strongest first."""
    eligible = [
        f
        for f in fighters
        if f.nation_id != enemy_id
        and f.position != "APPLICANT"
        and in_range(f.score, enemy_score)
        and f.offensive_wars < f.max_wars
        and not is_idle(f.last_active, now)
    ]
    return sorted(eligible, key=strength, reverse=True)

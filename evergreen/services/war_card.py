"""Text for the war card. Pure formatting."""
from datetime import datetime, timezone

from evergreen.models.war_detail import Side, WarDetail

MAX_POINTS = 12


def us_and_them(war: WarDetail, our_id: int) -> tuple[Side, Side]:
    if war.defender.nation_id == our_id:
        return war.defender, war.attacker
    return war.attacker, war.defender


def status(war: WarDetail) -> str:
    if war.turns_left <= 0 or min(war.attacker.resistance, war.defender.resistance) <= 0:
        return "Ended"
    if war.attacker.offers_peace or war.defender.offers_peace:
        return "Peace offered"
    return "Active"


def last_seen(text: str, now: datetime) -> str:
    try:
        seen = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return "?"
    if seen.tzinfo is None:
        seen = seen.replace(tzinfo=timezone.utc)
    minutes = max(int((now - seen).total_seconds() // 60), 0)
    if minutes < 15:
        return "now"
    if minutes < 60:
        return f"{minutes}m"
    return f"{minutes // 60}h" if minutes < 48 * 60 else f"{minutes // 1440}d"


def _number(value: float | None) -> str:
    return "?" if value is None else f"{value:,.0f}"


def table(us: Side, them: Side, now: datetime) -> str:
    """One row per stat, our side first. Narrow enough for a phone."""
    rows = [("", "US", "THEM")]
    for label, field in (
        ("Score", "score"),
        ("Cities", "cities"),
        ("Infra", "infrastructure"),
        ("Soldiers", "soldiers"),
        ("Tanks", "tanks"),
        ("Aircraft", "aircraft"),
        ("Ships", "ships"),
        ("Spies", "spies"),
    ):
        rows.append((label, _number(getattr(us, field)), _number(getattr(them, field))))
    rows += [
        ("Off/Def", f"{us.offensive_wars}/{us.defensive_wars}",
         f"{them.offensive_wars}/{them.defensive_wars}"),
        ("Policy", us.policy.title()[:10], them.policy.title()[:10]),
        ("Seen", last_seen(us.last_active, now), last_seen(them.last_active, now)),
    ]
    return "\n".join(f"{label:<8}{ours:>10}{theirs:>11}" for label, ours, theirs in rows)


def meter(side: Side) -> str:
    """Resistance bar and action points."""
    filled = max(0, min(10, round(side.resistance / 10)))
    bar = "▰" * filled + "▱" * (10 - filled)
    return f"{bar} {side.resistance}/100 · {side.action_points}/{MAX_POINTS} AP"


def holder(nation_id: int, us: Side, them: Side) -> str:
    return {us.nation_id: "Us", them.nation_id: "Them"}.get(nation_id, "none")

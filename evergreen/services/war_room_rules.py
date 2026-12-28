"""Which rooms should exist. Pure logic."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from evergreen.models.war import War

KEEP_AFTER_END = timedelta(hours=6)


@dataclass
class Enemy:
    nation_id: int
    name: str
    our_nations: set[int] = field(default_factory=set)
    wars: set[tuple[int, int]] = field(default_factory=set)  # (war id, our nation)


def group_by_enemy(wars: list[War]) -> dict[int, Enemy]:
    """Every member fighting the same enemy shares one room."""
    enemies: dict[int, Enemy] = {}
    for war in wars:
        attacker = (war.attacker_id, war.attacker_name)
        defender = (war.defender_id, war.defender_name)
        theirs, ours = (attacker, defender) if war.side == "defense" else (defender, attacker)
        if theirs[0]:
            enemy = enemies.setdefault(theirs[0], Enemy(*theirs))
            enemy.our_nations.add(ours[0])
            enemy.wars.add((war.war_id, ours[0]))
    return enemies


def is_expired(ended_at: str, now: datetime) -> bool:
    return now - datetime.fromisoformat(ended_at) >= KEEP_AFTER_END

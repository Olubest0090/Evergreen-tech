"""Everything shown on a war card."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Side:
    nation_id: int
    name: str
    alliance: str
    position: str
    last_active: str
    score: float
    cities: int
    infrastructure: float
    policy: str
    soldiers: int | None  # None means the game hides it
    tanks: int | None
    aircraft: int | None
    ships: int | None
    spies: int | None
    offensive_wars: int
    defensive_wars: int
    resistance: int
    action_points: int
    offers_peace: bool


@dataclass(frozen=True)
class WarDetail:
    war_id: int
    war_type: str
    turns_left: int
    reason: str
    declared: str
    ground_control: int  # nation id of the holder, 0 for nobody
    air_superiority: int
    blockade: int
    attacker: Side
    defender: Side

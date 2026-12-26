"""A possible war target."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Target:
    nation_id: int
    name: str
    alliance_id: int
    alliance_name: str
    position: str
    score: float
    cities: int
    soldiers: int
    tanks: int
    aircraft: int
    ships: int
    defensive_wars: int
    beige_turns: int
    vacation_turns: int
    last_active: str

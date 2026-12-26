"""An alliance member who might counter."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Fighter:
    nation_id: int
    name: str
    position: str
    score: float
    soldiers: int
    tanks: int
    aircraft: int
    ships: int
    offensive_wars: int
    max_wars: int
    last_active: str

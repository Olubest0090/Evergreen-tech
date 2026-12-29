"""Nations in a spy operation."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SpyTarget:
    nation_id: int
    name: str
    alliance: str
    score: float
    last_active: str
    policy: str
    available: bool  # can still be spied on
    soldiers: int
    tanks: int
    aircraft: int
    ships: int
    missiles: int
    nukes: int
    spies: int | None  # None: hidden by the game
    spy_satellite: bool
    surveillance_network: bool
    intelligence_agency: bool

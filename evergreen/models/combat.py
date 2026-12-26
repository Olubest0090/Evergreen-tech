"""Armies and war state used by the simulator and advisor."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Army:
    nation_id: int
    name: str
    soldiers: int
    tanks: int
    aircraft: int
    ships: int


@dataclass(frozen=True)
class WarState:
    """One active war, seen from our side."""

    our_points: int
    their_points: int
    our_resistance: int
    their_resistance: int
    air_superiority: int  # nation id of the holder, 0 for nobody
    ground_control: int
    blockade: int

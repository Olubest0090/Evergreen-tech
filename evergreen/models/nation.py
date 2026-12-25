"""A Politics & War nation."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Nation:
    nation_id: int
    name: str
    leader: str
    discord: str
    alliance_id: int
    alliance_name: str
    score: float
    cities: int
    position: str = ""

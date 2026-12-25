"""A war seen from one alliance's side."""
from dataclasses import dataclass


@dataclass(frozen=True)
class War:
    war_id: int
    side: str  # 'offense' or 'defense'
    war_type: str
    turns_left: int
    attacker_id: int
    attacker_name: str
    defender_id: int
    defender_name: str

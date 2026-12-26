"""An alliance member, for member rooms and activity checks."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Member:
    nation_id: int
    alliance_id: int
    name: str
    cities: int
    last_active: str
    user_id: int | None = None

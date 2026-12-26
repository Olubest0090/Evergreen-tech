"""A member as seen by the audit."""
from dataclasses import dataclass


@dataclass(frozen=True)
class AuditMember:
    name: str
    position: str
    vacation_turns: int
    last_active: str
    soldiers: int
    tanks: int
    aircraft: int
    ships: int
    cities: tuple[dict[str, int], ...]  # military buildings per city

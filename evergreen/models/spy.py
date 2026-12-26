"""Spy counts of alliance members."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SpyCount:
    nation_id: int
    name: str
    spies: int


@dataclass(frozen=True)
class SpyLoss:
    nation_id: int
    name: str
    before: int
    after: int

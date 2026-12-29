"""Spy operation formulas. Pure logic. See NOTICE for their origin and license."""
import math
from dataclasses import dataclass

from evergreen.models.spy_target import SpyTarget

RANGE = (0.4, 2.5)  # of the attacker's score


@dataclass(frozen=True)
class Operation:
    name: str
    difficulty: float
    loss_factor: float
    unit_value: float  # purchase cost at typical market prices


OPERATIONS = {
    op.name: op
    for op in (
        Operation("soldiers", 1, 1.249990886, 5),
        Operation("tanks", 1.5, 2.343723796, 2_460),
        Operation("spies", 1.5, 2.812461264, 50_000),
        Operation("aircraft", 2, 4.999927084, 40_000),
        Operation("ships", 3, 8.437383791, 194_000),
        Operation("missiles", 4, 12.49979948, 1_430_000),
        Operation("nukes", 5, 18.74971745, 19_450_000),
    )
}
SAFETY_COST = {1: 5000, 2: 14142.13562373, 3: 25980.76211353}

# Polynomial fits for spies lost on a failed operation, one row per safety level
_LOSSES_DEF_LOWER = (
    (-4.09705066790786e-41, 7.91349892413586e-33, -5.99467105946312e-25,
     2.45013288442541e-17, -8.55274841509053e-10, 4.9315715259354e-02),
    (-1.29028502600168e-41, 3.23242888819472e-33, -3.54948610068505e-25,
     2.35556384837777e-17, -1.14328991822235e-09, 4.78061187628782e-02),
    (-2.83623321494883e-41, 6.82834480966284e-33, -6.9723952927483e-25,
     4.05430130210287e-17, -1.57028904023684e-09, 4.71921401617692e-02),
)
_LOSSES_ATT_LOWER = (
    (-1.54595815194488e-41, 3.77900016173239e-33, -4.07852200903932e-25,
     2.723821852104e-17, -1.39007036035945e-09, 6.39160790760798e-02),
    (-8.40127373030099e-43, 2.48165463473599e-34, -3.62239790740844e-26,
     3.81253293230948e-18, -3.54330939020047e-10, 3.19961095675581e-02),
    (-1.26936184447289e-43, 4.32535099348858e-35, -7.94686583302241e-27,
     1.15694542510054e-18, -1.57900889805333e-10, 2.13329337763071e-02),
)


@dataclass(frozen=True)
class Plan:
    """The best way to run one operation against one nation."""

    operation: str
    safety: int
    spies: int
    odds: float  # 0 to 100
    kills: float  # if it succeeds
    net_value: float

    @property
    def expected_value(self) -> float:
        return self.kills * self.odds / 100 * OPERATIONS[self.operation].unit_value


def defending_spies(target: SpyTarget) -> int:
    """Hidden counts are assumed to be full, so odds are never overstated."""
    if target.spies is not None:
        return target.spies
    return 60 if target.intelligence_agency else 50


def _defence_factor(target: SpyTarget) -> float:
    factor = 1.0
    if target.policy == "ARCANE":
        factor -= 0.15
    if target.policy == "TACTICIAN":
        factor += 0.15
    if target.surveillance_network:
        factor -= 0.1
    return factor


def odds(attacking: int, target: SpyTarget, safety: int, op: Operation) -> float:
    ratio = attacking * 100 / (defending_spies(target) * 3 + 1)
    value = _defence_factor(target) * (safety * 25 + ratio) / op.difficulty
    return min(100.0, max(0.0, value))


def spies_needed(target: SpyTarget, safety: int, op: Operation) -> float:
    """Spies for a certain success."""
    defence = defending_spies(target) * 3 + 1
    return defence * (op.difficulty * 100 / _defence_factor(target) - safety * 25) / 100


def spy_kills(attacking: int, target: SpyTarget) -> float:
    defending = defending_spies(target)
    killed = min(defending, defending * 0.25 + 4, (attacking - defending * 0.4) * 0.335 * 0.95)
    return max(0.0, killed * (0.75 if target.surveillance_network else 1))


def failed_losses(attacking: int, defending: int, op: Operation, safety: int) -> float:
    if not attacking or not defending:
        return 0.0
    if defending < attacking:
        ratio, spies, table = defending / attacking, defending, _LOSSES_DEF_LOWER
    else:
        ratio, spies, table = attacking / defending, attacking, _LOSSES_ATT_LOWER
    x = ratio * 60_000_000
    total = sum(c * x ** (6 - i) for i, c in enumerate(table[safety - 1]))
    return total * ratio * spies / 60_000_000 * op.loss_factor


def kills(attacking: int, target: SpyTarget, op: Operation, satellite: bool) -> float:
    """satellite: whether the attacker has a Spy Satellite."""
    if op.name == "spies":
        return spy_kills(attacking, target)
    if op.name in ("missiles", "nukes"):
        return min(1, getattr(target, op.name))
    factor = (0.75 if target.surveillance_network else 1) * (1.5 if satellite else 1)
    return getattr(target, op.name) * 0.03 * factor


def plan(spies: int, target: SpyTarget, op: Operation, satellite: bool) -> Plan | None:
    """The safety level with the best net value. Weak odds are only tried at safety 3."""
    have = target.spies if op.name == "spies" else getattr(target, op.name)
    if have == 0 or spies <= 0:
        return None
    options = []
    for safety in (1, 2, 3):
        used = spies
        if op.name != "spies":
            used = max(1, min(spies, math.ceil(spies_needed(target, safety, op))))
        chance = odds(used, target, safety, op)
        if chance < 90 and safety < 3:
            continue
        success = chance / 100
        killed = kills(used, target, op, satellite)
        spies_killed = killed * success if op.name == "spies" else 0
        lost = failed_losses(used, defending_spies(target), op, safety) * (1 - success)
        net_spies = (spies_killed - lost) * (1.5 if target.spy_satellite else 1)
        net = net_spies * OPERATIONS["spies"].unit_value - SAFETY_COST[safety] * used
        if op.name != "spies":
            net += killed * success * op.unit_value
        options.append(Plan(op.name, safety, used, chance, killed, net))
    return max(options, key=lambda p: p.net_value, default=None)

"""Battle odds. A battle has three rounds; each side rolls 40% to 100% of its strength."""
from dataclasses import dataclass

from evergreen.models.combat import Army

LOWEST_ROLL = 0.40
OUTCOMES = ("Utter Failure", "Pyrrhic Victory", "Moderate Success", "Immense Triumph")


@dataclass(frozen=True)
class Odds:
    chances: tuple[float, float, float, float]  # same order as OUTCOMES, sums to 1

    @property
    def win(self) -> float:
        return 1 - self.chances[0]

    @property
    def immense(self) -> float:
        return self.chances[3]


def round_chance(attack: float, defence: float) -> float:
    """Exact chance that the attacker wins one round."""
    if attack <= 0:
        return 0.0
    if defence <= 0:
        return 1.0
    if attack < defence:
        return 1 - round_chance(defence, attack)
    ratio, low, width = attack / defence, LOWEST_ROLL, 1 - LOWEST_ROLL
    if ratio >= 1 / low:
        return 1.0
    sure = 1 / ratio  # attacker rolls above this always win
    part = (ratio * (sure**2 - low**2) / 2 - low * (sure - low)) / width
    return (part + 1 - sure) / width


def battle_odds(attack: float, defence: float) -> Odds:
    p = round_chance(attack, defence)
    q = 1 - p
    return Odds((q**3, 3 * p * q * q, 3 * p * p * q, p**3))


def ground_strength(army: Army, munitions: bool, enemy_has_air: bool) -> float:
    """Enemy air superiority halves tank strength."""
    soldiers = army.soldiers * (1.75 if munitions else 1.0)
    return soldiers + army.tanks * (20 if enemy_has_air else 40)


def all_odds(
    attacker: Army, defender: Army, air_holder: int = 0, munitions: bool = True
) -> dict[str, Odds]:
    """Ground, air and naval odds for one attack."""
    attack = ground_strength(attacker, munitions, air_holder == defender.nation_id)
    defence = ground_strength(defender, True, air_holder == attacker.nation_id)
    return {
        "Ground": battle_odds(attack, defence),
        "Air": battle_odds(attacker.aircraft, defender.aircraft),
        "Naval": battle_odds(attacker.ships, defender.ships),
    }

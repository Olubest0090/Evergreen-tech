"""Alliance compliance checks. Pure logic."""
from datetime import datetime

from evergreen.models.audit import AuditMember
from evergreen.services.target_rules import idle_days

INACTIVE_DAYS = 7
# building: (required per city, unit it houses, units per building)
MILITARY = {
    "barracks": (5, "soldiers", 3000),
    "factory": (5, "tanks", 250),
    "hangar": (5, "aircraft", 15),
    "drydock": (3, "ships", 5),
}


def missing_buildings(member: AuditMember) -> dict[str, int]:
    gaps = {
        name: sum(max(0, need - (city.get(name) or 0)) for city in member.cities)
        for name, (need, _, _) in MILITARY.items()
    }
    return {name: count for name, count in gaps.items() if count}


def readiness(member: AuditMember) -> int:
    """Average percent of the largest possible army, rounded down."""
    if not member.cities:
        return 100
    shares = [
        min(1.0, getattr(member, unit) / (len(member.cities) * need * size))
        for need, unit, size in MILITARY.values()
    ]
    return int(sum(shares) / len(shares) * 100)


def report(members: list[AuditMember], now: datetime) -> str:
    """Applicants and vacation mode are left out."""
    active = [m for m in members if m.position != "APPLICANT" and not m.vacation_turns]
    idle = [
        f"{m.name}: {idle_days(m.last_active, now)} days"
        for m in active
        if idle_days(m.last_active, now) >= INACTIVE_DAYS
    ]
    weak = [
        f"{m.name}: {readiness(m)}%" for m in sorted(active, key=readiness) if readiness(m) < 100
    ]
    gaps = [
        f"{m.name}: " + ", ".join(f"{n} {b}" for b, n in missing_buildings(m).items())
        for m in active
        if missing_buildings(m)
    ]
    sections = (
        (f"Inactive {INACTIVE_DAYS}+ days", idle),
        ("Below full military", weak),
        ("Missing military buildings", gaps),
    )
    text = [f"Members checked: {len(active)}"]
    for title, lines in sections:
        text += ["", f"{title} ({len(lines)})", *(lines or ["None"])]
    return "\n".join(text)

"""Which recruit roles a member should have. Pure logic."""
from evergreen.services.room_rules import category_name


def tier_roles(cities: int, settings: dict) -> tuple[int, int | None]:
    """(role to give, role to take away)."""
    member, senior = settings["member_role_id"], settings.get("senior_role_id")
    if senior and cities >= settings["senior_cities"]:
        return senior, member
    return member, senior


def city_role_name(cities: int) -> str:
    """'C1-10', 'C11-20' and so on."""
    return category_name(cities).removeprefix("Members ")

"""Do-Not-Raid rules. Pure logic, no database or API."""

PROTECTED_BLOCS = ("ALLIES", "EXTENSION", "DNR")


def is_protected(
    alliance_id: int, position: str, own: set[int], blocs: set[str], top: set[int]
) -> bool:
    """blocs: the lists this alliance is on. top: ids of the top X alliances."""
    if not alliance_id:
        return False
    if alliance_id in own:
        return True
    # Members only: applicants stay raidable, whatever the other lists say
    if "DNR_MEMBERS" in blocs:
        return position.upper() != "APPLICANT"
    return bool(blocs.intersection(PROTECTED_BLOCS)) or alliance_id in top

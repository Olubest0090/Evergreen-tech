"""Read durations such as '2d 3h 15m'."""
import re
from datetime import timedelta

_UNITS = {"d": "days", "h": "hours", "m": "minutes"}
LONGEST = timedelta(days=365)


def parse_duration(text: str) -> timedelta | None:
    """None if the text is not a duration between one minute and one year."""
    compact = text.lower().replace(" ", "")
    if not re.fullmatch(r"(\d{1,6}[dhm])+", compact):
        return None
    total = timedelta()
    for number, unit in re.findall(r"(\d+)([dhm])", compact):
        total += timedelta(**{_UNITS[unit]: int(number)})
    return total if timedelta() < total <= LONGEST else None

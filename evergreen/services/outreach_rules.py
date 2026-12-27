"""Who may be messaged, following the game's recruiting limits. Pure logic."""
import hashlib
from datetime import datetime, timedelta, timezone

KINDS = ("new", "left", "applicant")
SAME_MESSAGE_GAP = timedelta(days=60)
ANY_MESSAGE_GAP = timedelta(hours=60)
NEW_WITHIN = timedelta(hours=24)
ACTIVE_WITHIN = timedelta(days=3)


def content_hash(subject: str, body: str) -> str:
    return hashlib.sha256(f"{subject}\n{body}".encode()).hexdigest()


def _time(text: str) -> datetime:
    moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def may_send(history: list[dict], digest: str, now: datetime) -> bool:
    """history: everything this server has sent to the nation."""
    for row in history:
        age = now - _time(row["sent_at"])
        if age < ANY_MESSAGE_GAP:
            return False
        if row.get("content_hash") == digest and age < SAME_MESSAGE_GAP:
            return False
    return True


def find_targets(
    nations: list[dict], previous: set[int] | None, now: datetime
) -> tuple[list[int], list[int]]:
    """(newly created, just left an alliance) among active unaligned nations.

    previous is the unaligned set of the last check. Without one, nobody counts as 'left'.
    """
    new, left = [], []
    for nation in nations:
        if nation.get("vacation_mode_turns") or not nation.get("last_active"):
            continue
        if now - _time(nation["last_active"]) > ACTIVE_WITHIN:
            continue
        nation_id = int(nation["id"])
        if nation.get("date") and now - _time(nation["date"]) <= NEW_WITHIN:
            new.append(nation_id)
        elif previous is not None and nation_id not in previous:
            left.append(nation_id)
    return new, left

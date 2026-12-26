"""Member data for audits."""
from evergreen.api.pw_client import PWApiError, PWClient
from evergreen.models.audit import AuditMember

_MEMBERS = """query($id: [Int]) {
  alliances(id: $id, first: 1) { data { nations {
    nation_name alliance_position vacation_mode_turns last_active
    soldiers tanks aircraft ships cities { barracks factory hangar drydock }
  } } }
}"""


class AuditApi(PWClient):
    async def audit_members(self, api_key: str, alliance_id: int) -> list[AuditMember]:
        rows = (await self._query(api_key, _MEMBERS, {"id": [alliance_id]}))["alliances"]["data"]
        if not rows:
            raise PWApiError(f"No data for alliance {alliance_id}")
        return [parse_member(raw) for raw in rows[0]["nations"]]


def parse_member(raw: dict) -> AuditMember:
    return AuditMember(
        name=raw["nation_name"],
        position=raw.get("alliance_position") or "",
        vacation_turns=raw.get("vacation_mode_turns") or 0,
        last_active=raw.get("last_active") or "",
        soldiers=raw.get("soldiers") or 0,
        tanks=raw.get("tanks") or 0,
        aircraft=raw.get("aircraft") or 0,
        ships=raw.get("ships") or 0,
        cities=tuple(raw.get("cities") or []),
    )

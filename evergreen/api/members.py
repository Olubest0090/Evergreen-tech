"""Alliance member list."""
from evergreen.api.pw_client import PWApiError, PWClient
from evergreen.models.member import Member

_MEMBERS = """query($id: [Int]) {
  alliances(id: $id, first: 1) { data { nations {
    id nation_name num_cities last_active alliance_position
  } } }
}"""


class MemberApi(PWClient):
    async def members(self, api_key: str, alliance_id: int) -> list[Member]:
        rows = (await self._query(api_key, _MEMBERS, {"id": [alliance_id]}))["alliances"]["data"]
        if not rows or not rows[0]["nations"]:
            # An empty list must never look like "everyone left"
            raise PWApiError(f"No members returned for alliance {alliance_id}")
        return [
            Member(
                int(n["id"]),
                alliance_id,
                n["nation_name"],
                n.get("num_cities") or 0,
                n.get("last_active") or "",
            )
            for n in rows[0]["nations"]
            if n.get("alliance_position") != "APPLICANT"
        ]

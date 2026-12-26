"""Member spy counts."""
from evergreen.api.pw_client import PWApiError, PWClient
from evergreen.models.spy import SpyCount

_SPIES = """query($id: [Int]) {
  alliances(id: $id, first: 1) { data { nations {
    id nation_name alliance_position spies
  } } }
}"""


class SpyApi(PWClient):
    async def spy_counts(self, api_key: str, alliance_id: int) -> list[SpyCount]:
        alliances = (await self._query(api_key, _SPIES, {"id": [alliance_id]}))["alliances"]
        if not alliances["data"]:
            raise PWApiError(f"No data for alliance {alliance_id}")
        return parse_counts(alliances["data"][0]["nations"])


def parse_counts(nations: list[dict]) -> list[SpyCount]:
    """Skips applicants and hidden counts. Hidden is not the same as zero."""
    return [
        SpyCount(int(n["id"]), n["nation_name"], int(n["spies"]))
        for n in nations
        if n.get("spies") is not None and n.get("alliance_position") != "APPLICANT"
    ]

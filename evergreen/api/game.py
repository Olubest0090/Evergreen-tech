"""Market prices and alliance information."""
from evergreen.api.pw_client import PWApiError, PWClient

RESOURCES = (
    "food", "coal", "oil", "uranium", "iron", "bauxite", "lead",
    "gasoline", "munitions", "steel", "aluminum",
)

_PRICES = f"""query {{ tradeprices(first: 1) {{ data {{ date credits {" ".join(RESOURCES)} }} }} }}"""

_ALLIANCE_FIELDS = "id name acronym score color nations { alliance_position num_cities }"

_PROFILE = f"""query($id: [Int]) {{
  alliances(id: $id, first: 1) {{ data {{ {_ALLIANCE_FIELDS} }} }}
}}"""

_TOP = f"""query($limit: Int) {{
  alliances(first: $limit, orderBy: [{{column: SCORE, order: DESC}}]) {{
    data {{ {_ALLIANCE_FIELDS} }}
  }}
}}"""


class GameApi(PWClient):
    async def prices(self, api_key: str) -> dict:
        rows = (await self._query(api_key, _PRICES))["tradeprices"]["data"]
        if not rows:
            raise PWApiError("No prices returned")
        return rows[0]

    async def profile(self, api_key: str, alliance_id: int) -> dict:
        rows = (await self._query(api_key, _PROFILE, {"id": [alliance_id]}))["alliances"]["data"]
        if not rows:
            raise PWApiError(f"No data for alliance {alliance_id}")
        return rows[0]

    async def top(self, api_key: str, limit: int) -> list[dict]:
        return (await self._query(api_key, _TOP, {"limit": limit}))["alliances"]["data"]

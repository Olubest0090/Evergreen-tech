"""In-game messages, and the nations who may receive them."""
import aiohttp

from evergreen.api.pw_client import PWApiError, PWClient

SEND_URL = "https://politicsandwar.com/api/send-message/"
MAX_PAGES = 40

_UNALIGNED = """query($page: Int) {
  nations(alliance_id: [0], first: 500, page: $page) {
    paginatorInfo { hasMorePages }
    data { id date last_active vacation_mode_turns }
  }
}"""

_APPLICANTS = """query($id: [Int]) {
  alliances(id: $id, first: 1) { data { nations { id alliance_position } } }
}"""


class MessagingApi(PWClient):
    async def unaligned(self, api_key: str) -> list[dict]:
        """Every nation without an alliance. Raises rather than return a partial list."""
        nations: list[dict] = []
        for page in range(1, MAX_PAGES + 1):
            data = (await self._query(api_key, _UNALIGNED, {"page": page}))["nations"]
            nations += data["data"]
            if not data["paginatorInfo"]["hasMorePages"]:
                return nations
        raise PWApiError("Too many pages of unaligned nations")

    async def applicants(self, api_key: str, alliance_id: int) -> list[int]:
        rows = (await self._query(api_key, _APPLICANTS, {"id": [alliance_id]}))["alliances"]["data"]
        if not rows:
            raise PWApiError(f"No data for alliance {alliance_id}")
        return [int(n["id"]) for n in rows[0]["nations"] if n["alliance_position"] == "APPLICANT"]

    async def send(self, api_key: str, nation_id: int, subject: str, body: str) -> None:
        """HTML is allowed in the body."""
        form = {"key": api_key, "to": str(nation_id), "subject": subject, "message": body}
        try:
            async with self._session.post(SEND_URL, data=form) as response:
                result = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            raise PWApiError(f"Send failed: {type(error).__name__}") from None
        if not result.get("success"):
            raise PWApiError("The game rejected the message")

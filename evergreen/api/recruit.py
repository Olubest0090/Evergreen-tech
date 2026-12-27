"""Accept applicants in game."""
import aiohttp

from evergreen.api.pw_client import API_URL, PWApiError, PWClient


class RecruitApi(PWClient):
    def __init__(self, session: aiohttp.ClientSession, bot_key: str) -> None:
        super().__init__(session)
        self._bot_key = bot_key

    async def accept(self, api_key: str, nation_id: int) -> None:
        """Changes need a Politics & War verified bot key as well as the API key."""
        if not self._bot_key:
            raise PWApiError("No bot key is configured")
        query = (
            "mutation { assignAlliancePosition("
            f"id: {int(nation_id)}, default_position: MEMBER) {{ id }} }}"
        )
        try:
            async with self._session.post(
                API_URL,
                params={"api_key": api_key},
                headers={"X-Api-Key": api_key, "X-Bot-Key": self._bot_key},
                json={"query": query},
            ) as response:
                body = await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            raise PWApiError(f"Request failed: {type(error).__name__}") from None
        if body.get("errors"):
            raise PWApiError("The game refused the accept")

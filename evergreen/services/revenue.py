"""Work out a linked member's revenue with the server's own API key."""
import aiohttp

from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.errors import UserError
from evergreen.revenue.adapter import API_KEY, compute_revenue_locutus
from evergreen.services.server import server_keys
from evergreen.utils.crypto import SecretBox


class RevenueService:
    def __init__(
        self,
        session: aiohttp.ClientSession,
        guilds: GuildRepository,
        members: MemberRepository,
        box: SecretBox,
    ) -> None:
        self._session, self._guilds, self._members, self._box = session, guilds, members, box

    async def for_user(self, guild_id: int, user_id: int) -> tuple[int, dict]:
        """(nation id, revenue per day)."""
        keys = await server_keys(self._guilds, self._box, guild_id)
        nation_id = await self._members.nation_of(user_id)
        if not nation_id:
            raise UserError("That member has not linked a nation.")
        API_KEY.set(next(iter(keys.values())))
        try:
            result = await compute_revenue_locutus({"id": nation_id}, self._session)
        except Exception as error:
            # 'from None': the original error can contain the URL with the key
            raise RuntimeError(f"Revenue failed: {type(error).__name__}") from None
        return nation_id, result

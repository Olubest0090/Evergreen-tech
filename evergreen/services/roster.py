"""Discord accounts of the server's alliance members."""
from evergreen.api.pw_client import PWClient
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.services.server import server_keys
from evergreen.utils.crypto import SecretBox


class RosterService:
    def __init__(
        self, api: PWClient, guilds: GuildRepository, members: MemberRepository, box: SecretBox
    ) -> None:
        self._api, self._guilds, self._members, self._box = api, guilds, members, box

    async def linked_users(self, guild_id: int) -> list[int]:
        """Linked members of our alliances. Applicants are left out."""
        keys = await server_keys(self._guilds, self._box, guild_id)
        users = []
        for alliance_id, key in keys.items():
            for nation in await self._api.fighters(key, alliance_id):
                if nation.position == "APPLICANT":
                    continue
                if user := await self._members.user_of(nation.nation_id):
                    users.append(user)
        return users

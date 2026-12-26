"""Member list with Discord links."""
from dataclasses import replace

from evergreen.api.members import MemberApi
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.db.repositories.roles import RoleRepository
from evergreen.models.member import Member
from evergreen.services.server import server_keys
from evergreen.utils.crypto import SecretBox


class MemberRoomService:
    def __init__(
        self,
        api: MemberApi,
        guilds: GuildRepository,
        links: MemberRepository,
        roles: RoleRepository,
        box: SecretBox,
    ) -> None:
        self._api, self._guilds, self._links = api, guilds, links
        self._roles, self._box = roles, box

    async def roster(self, guild_id: int) -> tuple[set[int], list[Member]]:
        """(linked alliance ids, members). Raises if any alliance fails."""
        keys = await server_keys(self._guilds, self._box, guild_id)
        members = []
        for alliance_id, key in keys.items():
            for member in await self._api.members(key, alliance_id):
                user_id = await self._links.user_of(member.nation_id)
                members.append(replace(member, user_id=user_id))
        return set(keys), members

    async def staff_role_id(self, guild_id: int) -> int | None:
        return (await self._roles.all(guild_id)).get("IA")

    async def server_ids(self) -> set[int]:
        return {row["guild_id"] for row in await self._guilds.all_credentials()}

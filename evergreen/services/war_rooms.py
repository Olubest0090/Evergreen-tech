"""Gather what the war room task needs for each server."""
from evergreen.api.pw_client import PWClient
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.db.repositories.roles import RoleRepository
from evergreen.services.war_room_rules import Enemy, group_by_enemy
from evergreen.utils.crypto import SecretBox

CATEGORY = "war_room_category"


class WarRoomService:
    def __init__(
        self,
        api: PWClient,
        guilds: GuildRepository,
        members: MemberRepository,
        roles: RoleRepository,
        box: SecretBox,
    ) -> None:
        self._api, self._guilds, self._members = api, guilds, members
        self._roles, self._box = roles, box

    async def servers(self) -> dict[int, list[dict]]:
        """Credential rows grouped by server."""
        grouped: dict[int, list[dict]] = {}
        for row in await self._guilds.all_credentials():
            grouped.setdefault(row["guild_id"], []).append(row)
        return grouped

    async def category_id(self, guild_id: int) -> int | None:
        return (await self._guilds.channels(guild_id)).get(CATEGORY)

    async def enemies(self, rows: list[dict]) -> dict[int, Enemy]:
        """Raises if any alliance fails, so partial data never closes a room."""
        wars = []
        for row in rows:
            key = self._box.decrypt(row["api_key_enc"])
            wars += await self._api.active_wars(key, row["alliance_id"])
        return group_by_enemy(wars)

    async def military_role_id(self, guild_id: int) -> int | None:
        return (await self._roles.all(guild_id)).get("MA")

    async def user_ids(self, nation_ids: set[int]) -> list[int]:
        users = [await self._members.user_of(nation_id) for nation_id in nation_ids]
        return [user for user in users if user]

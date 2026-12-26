"""Battle simulator and war advice."""
from evergreen.api.combat import CombatApi
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.db.repositories.war_rooms import WarRoomRepository
from evergreen.errors import UserError
from evergreen.models.combat import Army, WarState
from evergreen.services.linking import parse_search
from evergreen.services.server import server_keys
from evergreen.utils.crypto import SecretBox


class AdvisorService:
    def __init__(
        self,
        api: CombatApi,
        guilds: GuildRepository,
        members: MemberRepository,
        rooms: WarRoomRepository,
        box: SecretBox,
    ) -> None:
        self._api, self._guilds, self._members = api, guilds, members
        self._rooms, self._box = rooms, box

    async def _key(self, guild_id: int) -> str:
        keys = await server_keys(self._guilds, self._box, guild_id)
        return next(iter(keys.values()))

    async def _army(self, key: str, search: str) -> Army:
        found = parse_search(search)
        if isinstance(found, str):
            nation = await self._api.find_nation(key, found)
            if not nation:
                raise UserError(f"Nation not found: {found}")
            found = nation.nation_id
        return await self._api.army(key, found)

    async def armies(self, guild_id: int, attacker: str, defender: str) -> tuple[Army, Army]:
        key = await self._key(guild_id)
        return await self._army(key, attacker), await self._army(key, defender)

    async def situation(
        self, guild_id: int, user_id: int, channel_id: int, enemy: str | None
    ) -> tuple[Army, Army, WarState]:
        """(us, enemy, our war). In a war room the enemy can be left out."""
        key = await self._key(guild_id)
        nation_id = await self._members.nation_of(user_id)
        if not nation_id:
            raise UserError("Link your nation first with /link.")
        if not enemy:
            rooms = await self._rooms.all(guild_id)
            enemy = next(
                (str(r["enemy_id"]) for r in rooms if r["channel_id"] == channel_id), None
            )
        if not enemy:
            raise UserError("Name the enemy, or use this in a war room.")
        them = await self._army(key, enemy)
        war = await self._api.war_between(key, nation_id, them.nation_id)
        if not war:
            raise UserError(f"You have no active war with {them.name}.")
        return await self._api.army(key, nation_id), them, war

"""Link Discord users to nations."""
import re

from evergreen.api.pw_client import PWClient
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.errors import UserError
from evergreen.models.nation import Nation
from evergreen.services.server import server_keys
from evergreen.utils.crypto import SecretBox


def parse_search(text: str) -> int | str:
    """A nation id from an id or nation URL, otherwise the name."""
    text = text.strip()
    match = re.search(r"nation/id=(\d+)", text)
    if match:
        return int(match.group(1))
    return int(text) if text.isdigit() else text


def tag_matches(tag: str, username: str) -> bool:
    """Compare with the unique username only. Display names can be copied."""
    clean = tag.strip().lower().lstrip("@").split("#")[0]
    return bool(clean) and clean == username.lower()


class LinkingService:
    def __init__(
        self, api: PWClient, guilds: GuildRepository, members: MemberRepository, box: SecretBox
    ) -> None:
        self._api, self._guilds, self._members, self._box = api, guilds, members, box

    async def _find(self, guild_id: int, search: int | str) -> tuple[Nation, set[int]]:
        keys = await server_keys(self._guilds, self._box, guild_id)
        nation = await self._api.find_nation(next(iter(keys.values())), search)
        if not nation:
            raise UserError("Nation not found.")
        return nation, set(keys)

    async def link(
        self, guild_id: int, user_id: int, username: str, text: str, by_staff: bool
    ) -> Nation:
        """by_staff: an admin or MA is linking someone else."""
        nation, ours = await self._find(guild_id, parse_search(text))
        owner = await self._members.user_of(nation.nation_id)
        if owner and owner != user_id:
            raise UserError("That nation is already linked to another account.")
        if by_staff:
            # Links are shared by all servers, so staff powers are limited
            if nation.alliance_id not in ours:
                raise UserError("You can only link nations in your own alliance.")
            current = await self._members.nation_of(user_id)
            if current and current != nation.nation_id:
                raise UserError("That member is already linked. They can run /unlink.")
        elif not tag_matches(nation.discord, username):
            raise UserError(f"Set the Discord field on your nation page to: {username}")
        await self._members.save(user_id, nation.nation_id)
        return nation

    async def unlink(self, guild_id: int, user_id: int, by_staff: bool) -> None:
        current = await self._members.nation_of(user_id)
        if not current:
            raise UserError("No nation is linked.")
        if by_staff:
            nation, ours = await self._find(guild_id, current)
            if nation.alliance_id not in ours:
                raise UserError("That member's nation is outside your alliance.")
        await self._members.delete(user_id)

    async def whois(self, guild_id: int, user_id: int) -> Nation:
        current = await self._members.nation_of(user_id)
        if not current:
            raise UserError("That member has not linked a nation.")
        nation, _ = await self._find(guild_id, current)
        return nation

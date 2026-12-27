"""Accept applicants."""
from evergreen.api.pw_client import PWApiError
from evergreen.api.recruit import RecruitApi
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.errors import UserError
from evergreen.models.member import Member
from evergreen.services.server import server_keys
from evergreen.utils.crypto import SecretBox


class RecruitingService:
    def __init__(
        self, api: RecruitApi, guilds: GuildRepository, members: MemberRepository, box: SecretBox
    ) -> None:
        self._api, self._guilds, self._members, self._box = api, guilds, members, box

    async def accept(self, guild_id: int, user_id: int) -> Member:
        """Make a linked applicant a member of the alliance they applied to."""
        keys = await server_keys(self._guilds, self._box, guild_id)
        nation_id = await self._members.nation_of(user_id)
        if not nation_id:
            raise UserError("They need to /link their nation first.")
        nation = await self._api.find_nation(next(iter(keys.values())), nation_id)
        if not nation or nation.alliance_id not in keys:
            raise UserError("They need to apply to the alliance in game first.")
        if nation.position == "APPLICANT":
            try:
                await self._api.accept(keys[nation.alliance_id], nation_id)
            except PWApiError:
                raise UserError(
                    "I couldn't accept them in game. Accept them there, then run /accept again."
                ) from None
        return Member(nation_id, nation.alliance_id, nation.name, nation.cities, "", user_id)

"""Run an audit across a server's alliances."""
from datetime import datetime, timezone

from evergreen.api.audit import AuditApi
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.services.audit_rules import report
from evergreen.services.server import server_keys
from evergreen.utils.crypto import SecretBox


class AuditService:
    def __init__(self, api: AuditApi, guilds: GuildRepository, box: SecretBox) -> None:
        self._api, self._guilds, self._box = api, guilds, box

    async def run(self, guild_id: int) -> str:
        keys = await server_keys(self._guilds, self._box, guild_id)
        members = []
        for alliance_id, key in keys.items():
            members += await self._api.audit_members(key, alliance_id)
        return report(members, datetime.now(timezone.utc))

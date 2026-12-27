"""Queue and send in-game recruiting messages."""
import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta, timezone

from evergreen.api.messaging import MessagingApi
from evergreen.api.pw_client import PWApiError
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.outreach import OutreachRepository
from evergreen.services.outreach_rules import content_hash, find_targets, may_send
from evergreen.services.server import server_keys
from evergreen.utils.crypto import SecretBox

log = logging.getLogger("evergreen.outreach")
BATCH = 40  # messages per server per run
PAUSE_SECONDS = 2
Report = Callable[[int, str], Awaitable[None]]


class OutreachService:
    def __init__(
        self,
        api: MessagingApi,
        guilds: GuildRepository,
        repo: OutreachRepository,
        box: SecretBox,
    ) -> None:
        self._api, self._guilds, self._repo, self._box = api, guilds, repo, box
        self._unaligned: set[int] | None = None  # rebuilt after a restart

    async def _servers(self) -> list[int]:
        return sorted({row["guild_id"] for row in await self._guilds.all_credentials()})

    async def _queue(self, guild_id: int, kind: str, nation_ids: list[int], message: dict) -> None:
        now = datetime.now(timezone.utc)
        digest = content_hash(message["subject"], message["body"])
        due = now + timedelta(minutes=message["delay_minutes"])
        waiting = {row["nation_id"] for row in await self._repo.queued(guild_id)}
        for nation_id in nation_ids:
            if nation_id not in waiting and may_send(
                await self._repo.history(guild_id, nation_id), digest, now
            ):
                await self._repo.save_entry(
                    {
                        "guild_id": guild_id,
                        "nation_id": nation_id,
                        "kind": kind,
                        "due_at": due.isoformat(),
                        "status": "queued",
                    }
                )

    async def detect(self) -> None:
        """Find who should be messaged and add them to the queue."""
        configured = {}
        for guild_id in await self._servers():
            if messages := await self._repo.messages(guild_id):
                configured[guild_id] = messages
        if not configured:
            return
        keys = await server_keys(self._guilds, self._box, next(iter(configured)))
        nations = await self._api.unaligned(next(iter(keys.values())))
        new, left = find_targets(nations, self._unaligned, datetime.now(timezone.utc))
        self._unaligned = {int(n["id"]) for n in nations}
        for guild_id, messages in configured.items():
            try:
                if "new" in messages:
                    await self._queue(guild_id, "new", new, messages["new"])
                if "left" in messages:
                    await self._queue(guild_id, "left", left, messages["left"])
                if "applicant" in messages:
                    own = await server_keys(self._guilds, self._box, guild_id)
                    for alliance_id, key in own.items():
                        found = await self._api.applicants(key, alliance_id)
                        await self._queue(guild_id, "applicant", found, messages["applicant"])
            except Exception:
                log.exception("Could not queue messages for guild %s", guild_id)

    async def send_due(self, report: Report) -> None:
        for guild_id in await self._servers():
            try:
                await self._send_guild(guild_id, report)
            except Exception:
                log.exception("Sending failed for guild %s", guild_id)

    async def _send_guild(self, guild_id: int, report: Report) -> None:
        now = datetime.now(timezone.utc)
        due = [
            row
            for row in await self._repo.queued(guild_id)
            if datetime.fromisoformat(row["due_at"]) <= now
        ]
        if not due:
            return
        messages = await self._repo.messages(guild_id)
        keys = await server_keys(self._guilds, self._box, guild_id)
        channel_id = (await self._guilds.channels(guild_id)).get("recruit_log")
        for row in due[:BATCH]:
            message = messages.get(row["kind"])
            nation = await self._api.find_nation(next(iter(keys.values())), row["nation_id"])
            key = self._key_for(row["kind"], nation, keys)
            if not message or not key:
                await self._repo.save_entry({**row, "status": "skipped"})
                continue
            digest = content_hash(message["subject"], message["body"])
            if not may_send(await self._repo.history(guild_id, row["nation_id"]), digest, now):
                await self._repo.save_entry({**row, "status": "skipped"})
                continue
            # Recorded first: a crash must never cause the same message twice
            await self._repo.record_sent(guild_id, row["nation_id"], digest, now.isoformat())
            await self._repo.save_entry({**row, "status": "sent"})
            try:
                await self._api.send(key, row["nation_id"], message["subject"], message["body"])
                text = f"Sent the '{row['kind']}' message to"
            except PWApiError as error:
                await self._repo.save_entry({**row, "status": "failed"})
                text = f"Could not send ({error}) to"
            if channel_id:
                url = f"https://politicsandwar.com/nation/id={row['nation_id']}"
                await report(channel_id, f"{text} [{nation.name}](<{url}>)")
            await asyncio.sleep(PAUSE_SECONDS)

    @staticmethod
    def _key_for(kind: str, nation, keys: dict[int, str]) -> str | None:
        """The key to send with, or None if the nation no longer qualifies."""
        if not nation:
            return None
        if kind == "applicant":
            return keys.get(nation.alliance_id) if nation.position == "APPLICANT" else None
        return None if nation.alliance_id else next(iter(keys.values()))

    async def send_test(self, guild_id: int, kind: str, nation_id: int) -> None:
        message = (await self._repo.messages(guild_id)).get(kind)
        if not message:
            raise LookupError(kind)
        keys = await server_keys(self._guilds, self._box, guild_id)
        key = next(iter(keys.values()))
        await self._api.send(key, nation_id, message["subject"], message["body"])

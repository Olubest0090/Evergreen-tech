"""Deliver due reminders every minute."""
import logging
from datetime import datetime, timezone

import discord
from discord.ext import commands, tasks

log = logging.getLogger("evergreen.reminders")


class ReminderDelivery(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.deliver.start()

    async def cog_unload(self) -> None:
        self.deliver.cancel()

    async def _send(self, row: dict) -> None:
        channel = self.bot.get_channel(row["channel_id"]) or await self.bot.fetch_channel(
            row["channel_id"]
        )
        user = discord.Object(row["user_id"])
        await channel.send(
            f"<@{row['user_id']}> reminder: {row['message']}",
            allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=[user]),
        )

    @tasks.loop(minutes=1)
    async def deliver(self) -> None:
        try:
            rows = await self.bot.reminders.all()
        except Exception:
            log.exception("Could not load reminders")
            return
        now = datetime.now(timezone.utc)
        for row in rows:
            if datetime.fromisoformat(row["due_at"]) > now:
                continue
            try:
                try:
                    await self._send(row)
                except (discord.Forbidden, discord.NotFound):
                    log.warning("Dropping reminder %s: channel unavailable", row["id"])
                await self.bot.reminders.delete(row["id"])
            except Exception:
                log.exception("Reminder %s failed", row["id"])  # retried next minute

    @deliver.before_loop
    async def before_deliver(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ReminderDelivery(bot))

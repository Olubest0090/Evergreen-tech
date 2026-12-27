"""Send queued messages every five minutes; look for new targets every thirty."""
import logging

import discord
from discord.ext import commands, tasks

log = logging.getLogger("evergreen.outreach")
DETECT_EVERY = 6  # runs


class Outreach(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._runs = 0
        self.cycle.start()

    async def cog_unload(self) -> None:
        self.cycle.cancel()

    async def _report(self, channel_id: int, text: str) -> None:
        try:
            channel = self.bot.get_channel(channel_id) or await self.bot.fetch_channel(channel_id)
            await channel.send(text, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            log.warning("Could not post to the recruiting channel %s", channel_id)

    @tasks.loop(minutes=5)
    async def cycle(self) -> None:
        try:
            if self._runs % DETECT_EVERY == 0:
                await self.bot.outreach.detect()
        except Exception:
            log.exception("Looking for recruits failed")
        self._runs += 1
        try:
            await self.bot.outreach.send_due(self._report)
        except Exception:
            log.exception("Recruiting messages failed")

    @cycle.before_loop
    async def before_cycle(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Outreach(bot))

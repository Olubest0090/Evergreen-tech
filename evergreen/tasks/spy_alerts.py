"""Check for lost spies every ten minutes."""
import logging

from discord.ext import commands, tasks

from evergreen.models.spy import SpyLoss

log = logging.getLogger("evergreen.spy_alerts")


class SpyAlerts(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.check.start()

    async def cog_unload(self) -> None:
        self.check.cancel()

    async def _send(self, channel_id: int, loss: SpyLoss) -> None:
        channel = self.bot.get_channel(channel_id) or await self.bot.fetch_channel(channel_id)
        await channel.send(
            f"**Spies lost:** [{loss.name}]"
            f"(<https://politicsandwar.com/nation/id={loss.nation_id}>) "
            f"went from {loss.before} to {loss.after}."
        )

    @tasks.loop(minutes=10)
    async def check(self) -> None:
        try:
            await self.bot.spy_alerts.run(self._send)
        except Exception:
            log.exception("Spy alert cycle failed")

    @check.before_loop
    async def before_check(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SpyAlerts(bot))

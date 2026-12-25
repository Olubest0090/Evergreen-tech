"""Post new war alerts every two minutes."""
import logging

import discord
from discord.ext import commands, tasks

from evergreen.models.war import War

log = logging.getLogger("evergreen.war_alerts")
NATION_URL = "https://politicsandwar.com/nation/id="


def war_embed(war: War) -> discord.Embed:
    defensive = war.side == "defense"
    return discord.Embed(
        title="Defensive war" if defensive else "Offensive war",
        description=(
            f"[{war.attacker_name}]({NATION_URL}{war.attacker_id}) attacked "
            f"[{war.defender_name}]({NATION_URL}{war.defender_id})\n"
            f"Type: {war.war_type} | Turns left: {war.turns_left}"
        ),
        color=discord.Color.red() if defensive else discord.Color.green(),
    )


class WarAlerts(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.check.start()

    async def cog_unload(self) -> None:
        self.check.cancel()

    async def _send(self, channel_id: int, war: War) -> None:
        channel = self.bot.get_channel(channel_id) or await self.bot.fetch_channel(channel_id)
        await channel.send(embed=war_embed(war))

    @tasks.loop(minutes=2)
    async def check(self) -> None:
        try:
            await self.bot.war_alerts.run(self._send)
        except Exception:
            log.exception("War alert cycle failed")

    @check.before_loop
    async def before_check(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(WarAlerts(bot))

"""Post new war alerts every two minutes."""
import logging

import discord
from discord.ext import commands, tasks

from evergreen.commands.war_card import build_card
from evergreen.models.war import War
from evergreen.services.counter import FEATURE
from evergreen.services.counter_rules import is_fresh
from evergreen.utils.dm import send_dms

log = logging.getLogger("evergreen.war_alerts")
NATION_URL = "https://politicsandwar.com/nation/id="
COUNTERS_ASKED = 5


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
        our_id = war.defender_id if war.side == "defense" else war.attacker_id
        try:
            embed, view = await build_card(self.bot, channel.guild.id, war.war_id, our_id)
        except Exception:
            # The alert matters more than the detail
            log.exception("Could not load war %s", war.war_id)
            await channel.send(embed=war_embed(war))
        else:
            await channel.send(embed=embed, view=view)
        if war.side == "defense" and is_fresh(war.turns_left):
            try:
                await self._ask_counters(channel.guild, war)
            except Exception:
                # The alert is posted; a DM problem must not repost it
                log.exception("Counter DMs failed for war %s", war.war_id)

    async def _ask_counters(self, guild: discord.Guild, war: War) -> None:
        if not await self.bot.features.is_on(guild.id, FEATURE):
            return
        _, _, top = await self.bot.counters.find(guild.id, str(war.attacker_id), COUNTERS_ASKED)
        text = (
            f"Counter needed: **{war.attacker_name}** attacked {war.defender_name}.\n"
            f"{NATION_URL}{war.attacker_id}\nCheck with MA before declaring."
        )
        await send_dms(guild, [user_id for _, user_id in top if user_id], text)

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

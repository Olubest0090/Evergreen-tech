"""/order and /counterdm (admins and MA)."""
import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import is_staff, reply
from evergreen.services.counter import FEATURE
from evergreen.services.linking import LinkError
from evergreen.utils.dm import send_dms

MAX_RECIPIENTS = 25


async def _require_ma(interaction: discord.Interaction) -> None:
    if not await is_staff(interaction, "MA"):
        raise LinkError("Only admins or MA can use this.")


class Orders(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(description="DM members who can attack a target")
    @app_commands.describe(nation="Target nation ID, URL or exact name", note="Instructions")
    @app_commands.guild_only()
    async def order(
        self,
        interaction: discord.Interaction,
        nation: str,
        note: app_commands.Range[str, 1, 1000],
    ) -> None:
        async def action() -> str:
            await _require_ma(interaction)
            target, total, top = await self.bot.counters.find(
                interaction.guild_id, nation, MAX_RECIPIENTS
            )
            text = (
                f"War order from {interaction.guild.name}: **{target.name}**\n"
                f"https://politicsandwar.com/nation/id={target.nation_id}\n{note}"
            )
            users = [user_id for _, user_id in top if user_id]
            sent, failed = await send_dms(interaction.guild, users, text)
            return f"{total} qualify. Sent {sent} DMs, {failed} failed."

        await reply(interaction, action)

    @app_commands.command(description="Turn automatic counter DMs on or off")
    @app_commands.guild_only()
    async def counterdm(self, interaction: discord.Interaction, enabled: bool) -> None:
        async def action() -> str:
            await _require_ma(interaction)
            await self.bot.guild_repo.ensure(interaction.guild_id, interaction.guild.name)
            await self.bot.features.set(interaction.guild_id, FEATURE, enabled)
            return f"Automatic counter DMs are {'on' if enabled else 'off'}."

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Orders(bot))

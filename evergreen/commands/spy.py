"""/spyalerts: turn spy loss alerts on or off (admins and MA)."""
import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import is_staff, reply
from evergreen.errors import UserError
from evergreen.services.spy_alerts import CHANNEL


async def _require_ma(interaction: discord.Interaction) -> None:
    if not await is_staff(interaction, "MA"):
        raise UserError("Only admins or MA can change this.")


class Spy(commands.GroupCog, group_name="spyalerts"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.guild_id is not None

    @app_commands.command(description="Post spy losses in this channel")
    async def enable(
        self, interaction: discord.Interaction, channel: discord.TextChannel
    ) -> None:
        async def action() -> str:
            await _require_ma(interaction)
            await self.bot.guild_repo.ensure(interaction.guild_id, interaction.guild.name)
            await self.bot.guild_repo.set_channel(interaction.guild_id, CHANNEL, channel.id)
            return f"Spy alerts are on, in {channel.mention}."

        await reply(interaction, action)

    @app_commands.command(description="Turn spy alerts off")
    async def disable(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            await _require_ma(interaction)
            await self.bot.guild_repo.remove_channel(interaction.guild_id, CHANNEL)
            # Old counts would cause false alerts if turned on again later
            await self.bot.spy_repo.clear(interaction.guild_id)
            return "Spy alerts are off."

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Spy(bot))

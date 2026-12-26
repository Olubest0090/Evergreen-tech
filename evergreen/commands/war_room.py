"""/warroom: turn automatic war rooms on or off (admins and MA)."""
import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import is_staff, reply
from evergreen.services.linking import LinkError
from evergreen.services.war_rooms import CATEGORY


async def _require_ma(interaction: discord.Interaction) -> None:
    if not await is_staff(interaction, "MA"):
        raise LinkError("Only admins or MA can change this.")


class WarRoom(commands.GroupCog, group_name="warroom"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.guild_id is not None

    @app_commands.command(description="Create war rooms in this category")
    async def enable(
        self, interaction: discord.Interaction, category: discord.CategoryChannel
    ) -> None:
        async def action() -> str:
            await _require_ma(interaction)
            await self.bot.guild_repo.ensure(interaction.guild_id, interaction.guild.name)
            await self.bot.guild_repo.set_channel(interaction.guild_id, CATEGORY, category.id)
            return f"War rooms are on, in {category.name}."

        await reply(interaction, action)

    @app_commands.command(description="Stop managing war rooms")
    async def disable(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            await _require_ma(interaction)
            await self.bot.guild_repo.remove_channel(interaction.guild_id, CATEGORY)
            return "War rooms are off. Existing rooms stay."

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(WarRoom(bot))

"""/govrole: which Discord role is which government position."""
import discord
from discord import app_commands
from discord.ext import commands

POSITIONS = {
    "MA": "Military Affairs",
    "EA": "Economic Affairs",
    "FA": "Foreign Affairs",
    "IA": "Internal Affairs",
}


class GovRole(commands.GroupCog, group_name="govrole"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(name="set", description="Set the role for a position")
    @app_commands.choices(
        position=[app_commands.Choice(name=name, value=key) for key, name in POSITIONS.items()]
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def set_role(
        self,
        interaction: discord.Interaction,
        position: app_commands.Choice[str],
        role: discord.Role,
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        await self.bot.guild_repo.ensure(interaction.guild_id, interaction.guild.name)
        await self.bot.roles.set(interaction.guild_id, position.value, role.id)
        await interaction.followup.send(f"{position.name} is now {role.mention}.", ephemeral=True)

    @app_commands.command(name="list", description="Show the government roles")
    async def list_roles(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        roles = await self.bot.roles.all(interaction.guild_id)
        lines = [
            f"{name}: " + (f"<@&{roles[key]}>" if key in roles else "not set")
            for key, name in POSITIONS.items()
        ]
        await interaction.followup.send("\n".join(lines), ephemeral=True)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.guild_id is not None


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(GovRole(bot))

"""/link, /unlink and /whois."""
import logging

import discord
from discord import app_commands
from discord.ext import commands

from evergreen.services.linking import LinkError

log = logging.getLogger("evergreen.link")


async def _is_staff(interaction: discord.Interaction) -> bool:
    """Server administrator, or holder of the Military Affairs role."""
    if interaction.permissions.administrator:
        return True
    roles = await interaction.client.roles.all(interaction.guild_id)
    return any(role.id == roles.get("MA") for role in interaction.user.roles)


async def _reply(interaction: discord.Interaction, action) -> None:
    """Run an action and show its result privately."""
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        message = await action()
    except LinkError as error:
        message = str(error)
    except Exception:
        log.exception("Command failed in guild %s", interaction.guild_id)
        message = "Something went wrong. Please try again."
    await interaction.followup.send(message, ephemeral=True)


class Linking(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(description="Link a member to their nation")
    @app_commands.describe(nation="Nation ID, URL or exact name", member="Staff only")
    @app_commands.guild_only()
    async def link(
        self,
        interaction: discord.Interaction,
        nation: str,
        member: discord.Member | None = None,
    ) -> None:
        async def action() -> str:
            target = member or interaction.user
            by_staff = target.id != interaction.user.id
            if by_staff and not await _is_staff(interaction):
                raise LinkError("Only admins or MA can link other members.")
            found = await self.bot.linking.link(
                interaction.guild_id, target.id, target.name, nation, by_staff
            )
            return f"Linked {target.mention} to {found.name}."

        await _reply(interaction, action)

    @app_commands.command(description="Remove a nation link")
    @app_commands.describe(member="Staff only")
    @app_commands.guild_only()
    async def unlink(
        self, interaction: discord.Interaction, member: discord.Member | None = None
    ) -> None:
        async def action() -> str:
            target = member or interaction.user
            by_staff = target.id != interaction.user.id
            if by_staff and not await _is_staff(interaction):
                raise LinkError("Only admins or MA can unlink other members.")
            await self.bot.linking.unlink(interaction.guild_id, target.id, by_staff)
            return f"Unlinked {target.mention}."

        await _reply(interaction, action)

    @app_commands.command(description="Show a member's nation")
    @app_commands.guild_only()
    async def whois(
        self, interaction: discord.Interaction, member: discord.Member | None = None
    ) -> None:
        async def action() -> str:
            target = member or interaction.user
            nation = await self.bot.linking.whois(interaction.guild_id, target.id)
            return (
                f"**{nation.name}** ({nation.leader})\n"
                f"Alliance: {nation.alliance_name}\n"
                f"Cities: {nation.cities} | Score: {nation.score:,.2f}\n"
                f"https://politicsandwar.com/nation/id={nation.nation_id}"
            )

        await _reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Linking(bot))

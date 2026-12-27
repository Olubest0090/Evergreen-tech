"""/server: link a milcom server to the main server (administrators only)."""
import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import reply
from evergreen.errors import UserError


def _require_admin(interaction: discord.Interaction) -> None:
    if not interaction.permissions.administrator:
        raise UserError("Only administrators can link servers.")


class Server(commands.GroupCog, group_name="server"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.guild_id is not None

    @app_commands.command(description="On the main server: get a code for the milcom server")
    async def code(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            _require_admin(interaction)
            code = await self.bot.server_links.new_code(interaction.guild_id)
            return (
                f"On your milcom server, run /server link with this code: `{code}`\n"
                "It works once and expires in 15 minutes."
            )

        await reply(interaction, action)

    @app_commands.command(description="On the milcom server: join the main alliance")
    async def link(
        self,
        interaction: discord.Interaction,
        code: str,
        defense_channel: discord.TextChannel,
        offense_channel: discord.TextChannel,
    ) -> None:
        async def action() -> str:
            _require_admin(interaction)
            await self.bot.server_links.join(
                interaction.guild_id,
                interaction.guild.name,
                code,
                defense_channel.id,
                offense_channel.id,
            )
            return "Linked. War alerts are on, and alliance lists are shared with the main server."

        await reply(interaction, action)

    @app_commands.command(description="Remove the milcom link")
    async def unlink(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            _require_admin(interaction)
            await self.bot.server_links.unlink(interaction.guild_id)
            return "Unlinked. The milcom server no longer uses the alliance's key."

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Server(bot))

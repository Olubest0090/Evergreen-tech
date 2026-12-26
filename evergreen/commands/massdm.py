"""/massdm: message every linked alliance member (admins and IA)."""
import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import is_staff, reply
from evergreen.errors import UserError
from evergreen.utils.dm import send_dms


class MassDM(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(description="DM all linked alliance members")
    @app_commands.describe(message="Type \\n for a new line")
    @app_commands.guild_only()
    @app_commands.checks.cooldown(1, 300, key=lambda i: i.guild_id)
    async def massdm(
        self, interaction: discord.Interaction, message: app_commands.Range[str, 1, 1800]
    ) -> None:
        async def action() -> str:
            if not await is_staff(interaction, "IA"):
                raise UserError("Only admins or IA can use this.")
            users = await self.bot.roster.linked_users(interaction.guild_id)
            body = message.replace("\\n", "\n")
            text = f"From {interaction.guild.name} ({interaction.user.display_name}):\n{body}"
            sent, failed = await send_dms(interaction.guild, users, text[:2000])
            return f"Sent {sent} DMs, {failed} failed."

        await reply(interaction, action)

    async def cog_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:
        if isinstance(error, app_commands.CommandOnCooldown):
            await interaction.response.send_message(
                f"Try again in {error.retry_after:.0f} seconds.", ephemeral=True
            )
        else:
            raise error


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(MassDM(bot))

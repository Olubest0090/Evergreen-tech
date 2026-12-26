"""/audit: check alliance members (admins and MA)."""
import io

import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import is_staff, reply
from evergreen.errors import UserError


class Audit(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(description="Report inactivity and military readiness")
    @app_commands.guild_only()
    async def audit(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            if not await is_staff(interaction, "MA"):
                raise UserError("Only admins or MA can run audits.")
            text = await self.bot.audits.run(interaction.guild_id)
            file = discord.File(io.BytesIO(text.encode()), filename="audit.txt")
            await interaction.followup.send(file=file, ephemeral=True)
            return "Audit complete."

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Audit(bot))

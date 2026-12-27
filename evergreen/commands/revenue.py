"""/revenue and /source."""
import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import reply

SOURCE_URL = "https://github.com/Olubest0090/evergreen-tech"


class Revenue(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(description="A nation's estimated daily revenue")
    @app_commands.guild_only()
    async def revenue(
        self, interaction: discord.Interaction, member: discord.Member | None = None
    ) -> None:
        async def action() -> str:
            target = member or interaction.user
            nation_id, result = await self.bot.revenue.for_user(interaction.guild_id, target.id)
            lines = [
                f"**Daily revenue** (nation {nation_id})",
                f"Money: ${result['net_money']:,.0f}",
                *(f"{k.title()}: {v:,.1f}" for k, v in result["net"].items() if v),
                f"Total at market prices: ${result['converted_total']:,.0f}",
                *result["notes"],
            ]
            return "\n".join(lines)

        await reply(interaction, action)

    @app_commands.command(description="Get this bot's source code and license")
    async def source(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            f"Source code (AGPL-3.0, see LICENSE and NOTICE): {SOURCE_URL}", ephemeral=True
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Revenue(bot))

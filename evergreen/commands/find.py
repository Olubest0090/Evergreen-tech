"""/raid and /warfind: targets in your war range."""
import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import reply
from evergreen.models.target import Target

SHOWN = 10


def _message(title: str, targets: list[Target], complete: bool) -> str:
    lines = [f"**{title}**: {len(targets)} open targets"]
    for t in targets[:SHOWN]:
        lines.append(
            f"[{t.name}](<https://politicsandwar.com/nation/id={t.nation_id}>) "
            f"({t.alliance_name}) | {t.cities} cities | {t.soldiers:,} sol, {t.tanks:,} tk, "
            f"{t.aircraft:,} air, {t.ships:,} sh | wars {t.defensive_wars}/3"
        )
    if not complete:
        lines.append("The search hit its page limit, so some nations were not checked.")
    return "\n".join(lines)


class Find(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(description="Find inactive raid targets (respects Do-Not-Raid)")
    @app_commands.describe(inactive_days="Minimum days inactive")
    @app_commands.guild_only()
    async def raid(
        self,
        interaction: discord.Interaction,
        inactive_days: app_commands.Range[int, 0, 365] = 7,
    ) -> None:
        async def action() -> str:
            found, complete = await self.bot.finder.raids(
                interaction.guild_id, interaction.user.id, inactive_days
            )
            return _message("Raid targets", found, complete)

        await reply(interaction, action)

    @app_commands.command(description="Find enemies in your war range")
    @app_commands.guild_only()
    async def warfind(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            found, complete = await self.bot.finder.enemies(
                interaction.guild_id, interaction.user.id
            )
            return _message("Enemy targets", found, complete)

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Find(bot))

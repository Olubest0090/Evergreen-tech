"""/spyfinder: a panel of buttons that find spy targets."""
import logging

import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import is_staff, reply
from evergreen.errors import UserError
from evergreen.services.spy_finder import GOALS, Result
from evergreen.services.spy_math import defending_spies

log = logging.getLogger("evergreen.spy_finder")
SHOWN = 8
SAFETY = {1: "Quick", 2: "Normal", 3: "Covert"}
PANEL = (
    "Pick what you want to hit. Your results are private.\n\n"
    "**Spies, Aircraft, Tanks, Ships, Missiles, Nukes** find the best target for that unit.\n"
    "**Damage** ranks by value destroyed after your costs.\n"
    "**Kills** ranks by value destroyed before costs."
)


def message(goal: str, spies: int, results: list[Result]) -> str:
    lines = [f"**{goal.title()}** targets for your {spies} spies"]
    for target, plan in results[:SHOWN]:
        hidden = " (assumed)" if target.spies is None else ""
        lines.append(
            f"[{target.name}](<https://politicsandwar.com/nation/id={target.nation_id}>) "
            f"({target.alliance})\n"
            f"↳ {plan.operation}: {plan.spies} spies, {SAFETY[plan.safety]}, "
            f"{plan.odds:.0f}% odds, ~{plan.kills:.0f} kills, "
            f"net ${plan.net_value / 1e6:,.1f}M · "
            f"their spies {defending_spies(target)}{hidden}"
        )
    if not results:
        lines.append("No enemy in your range qualifies right now.")
    return "\n".join(lines)


class GoalButton(discord.ui.Button):
    def __init__(self, goal: str, row: int) -> None:
        super().__init__(label=goal.title(), custom_id=f"evergreen:spy:{goal}", row=row)
        self.goal = goal

    async def callback(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            spies, results = await interaction.client.spy_finder.find(
                interaction.guild_id, interaction.user.id, self.goal
            )
            return message(self.goal, spies, results)

        await reply(interaction, action)


class Panel(discord.ui.View):
    """Persistent: keeps working after a restart."""

    def __init__(self) -> None:
        super().__init__(timeout=None)
        for index, goal in enumerate(GOALS):
            self.add_item(GoalButton(goal, index // 4))


class SpyFinder(commands.GroupCog, group_name="spyfinder"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_view(Panel())

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.guild_id is not None

    @app_commands.command(description="Post the spy target panel")
    async def setup(
        self, interaction: discord.Interaction, channel: discord.TextChannel
    ) -> None:
        async def action() -> str:
            if not await is_staff(interaction, "MA"):
                raise UserError("Only admins or MA can post the panel.")
            embed = discord.Embed(
                title="🕵️ Spy target finder", description=PANEL, color=discord.Color.dark_teal()
            )
            await channel.send(embed=embed, view=Panel())
            return f"Posted in {channel.mention}."

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SpyFinder(bot))

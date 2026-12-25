"""/coalition and /dnr (Foreign Affairs)."""
import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import is_staff, reply
from evergreen.services.linking import LinkError

BLOCS = [
    app_commands.Choice(name=name, value=value)
    for name, value in (
        ("Allies", "ALLIES"),
        ("Extensions", "EXTENSION"),
        ("Do-Not-Raid", "DNR"),
        ("Do-Not-Raid (members only)", "DNR_MEMBERS"),
        ("Enemies", "ENEMIES"),
    )
]


async def _require_fa(interaction: discord.Interaction) -> None:
    if not await is_staff(interaction, "FA"):
        raise LinkError("Only admins or FA can change this.")


class Coalition(commands.Cog):
    coalition = app_commands.Group(
        name="coalition", description="Alliance lists", guild_only=True
    )
    dnr = app_commands.Group(name="dnr", description="Do-Not-Raid", guild_only=True)

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @coalition.command(name="add", description="Add an alliance to a list")
    @app_commands.describe(alliance="Alliance ID or exact name")
    @app_commands.choices(bloc=BLOCS)
    async def add(
        self, interaction: discord.Interaction, alliance: str, bloc: app_commands.Choice[str]
    ) -> None:
        async def action() -> str:
            await _require_fa(interaction)
            name = await self.bot.coalitions.add(interaction.guild_id, alliance, bloc.value)
            return f"Added {name} to {bloc.name}."

        await reply(interaction, action)

    @coalition.command(name="remove", description="Remove an alliance from a list")
    @app_commands.choices(bloc=BLOCS)
    async def remove(
        self, interaction: discord.Interaction, alliance: str, bloc: app_commands.Choice[str]
    ) -> None:
        async def action() -> str:
            await _require_fa(interaction)
            name = await self.bot.coalitions.remove(interaction.guild_id, alliance, bloc.value)
            return f"Removed {name} from {bloc.name}."

        await reply(interaction, action)

    @coalition.command(name="list", description="Show the alliance lists")
    async def show(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            grouped = await self.bot.coalitions.lists(interaction.guild_id)
            lines = [
                f"**{choice.name}:** {', '.join(grouped[choice.value])}"
                for choice in BLOCS
                if choice.value in grouped
            ]
            return "\n".join(lines) or "All lists are empty."

        await reply(interaction, action)

    @dnr.command(name="top", description="Protect the top X alliances (0 turns it off)")
    async def top(
        self, interaction: discord.Interaction, count: app_commands.Range[int, 0, 100]
    ) -> None:
        async def action() -> str:
            await _require_fa(interaction)
            await self.bot.coalitions.set_top_x(
                interaction.guild_id, interaction.guild.name, count
            )
            return f"The top {count} alliances are now protected." if count else "Turned off."

        await reply(interaction, action)

    @dnr.command(name="check", description="Can we raid this nation?")
    @app_commands.describe(nation="Nation ID, URL or exact name")
    async def check(self, interaction: discord.Interaction, nation: str) -> None:
        async def action() -> str:
            found, protected = await self.bot.coalitions.check(interaction.guild_id, nation)
            verdict = "is protected. Do not declare." if protected else "is not protected."
            return f"**{found.name}** ({found.alliance_name}) {verdict}"

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Coalition(bot))

"""/counter: who can attack this nation?"""
import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import reply


class Counter(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(description="List members who can counter a nation")
    @app_commands.describe(nation="Enemy nation ID, URL or exact name")
    @app_commands.guild_only()
    async def counter(self, interaction: discord.Interaction, nation: str) -> None:
        async def action() -> str:
            enemy, total, top = await self.bot.counters.find(interaction.guild_id, nation)
            lines = [f"**Counters for {enemy.name}** (score {enemy.score:,.0f}): {total} qualify"]
            for fighter, user_id in top:
                who = f"<@{user_id}>" if user_id else "not linked"
                lines.append(
                    f"**{fighter.name}** ({who}) | {fighter.soldiers:,} sol, {fighter.tanks:,} tk, "
                    f"{fighter.aircraft:,} air, {fighter.ships:,} sh | "
                    f"slots {fighter.max_wars - fighter.offensive_wars}"
                )
            if total > len(top):
                lines.append(f"...and {total - len(top)} more")
            return "\n".join(lines)

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Counter(bot))

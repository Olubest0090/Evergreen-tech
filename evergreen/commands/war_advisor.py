"""/simulate and /waradvice."""
import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import reply
from evergreen.models.combat import Army
from evergreen.services.advice_rules import next_move
from evergreen.services.battle_math import Odds, all_odds


def _army(a: Army) -> str:
    return (
        f"**{a.name}**: {a.soldiers:,} sol, {a.tanks:,} tk, "
        f"{a.aircraft:,} air, {a.ships:,} sh"
    )


def _odds(odds: dict[str, Odds]) -> str:
    return "\n".join(
        f"{name}: {o.win:.0%} win, {o.immense:.0%} immense" for name, o in odds.items()
    )


class WarAdvisor(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(description="Battle odds between two nations")
    @app_commands.describe(
        attacker="Nation ID, URL or exact name", defender="Nation ID, URL or exact name"
    )
    @app_commands.guild_only()
    async def simulate(
        self, interaction: discord.Interaction, attacker: str, defender: str
    ) -> None:
        async def action() -> str:
            a, d = await self.bot.advisor.armies(interaction.guild_id, attacker, defender)
            return "\n".join(
                [_army(a), _army(d), "", _odds(all_odds(a, d)),
                 "Assumes munitions and no air superiority."]
            )

        await reply(interaction, action)

    @app_commands.command(description="What to do next in your war")
    @app_commands.describe(enemy="Not needed inside a war room")
    @app_commands.guild_only()
    async def waradvice(
        self, interaction: discord.Interaction, enemy: str | None = None
    ) -> None:
        async def action() -> str:
            us, them, war = await self.bot.advisor.situation(
                interaction.guild_id, interaction.user.id, interaction.channel_id, enemy
            )
            odds = all_odds(us, them, war.air_superiority)
            holders = {us.nation_id: "you", them.nation_id: "enemy"}
            return "\n".join(
                [
                    f"**{next_move(war, us, them, odds['Air'])}**",
                    f"Action points {war.our_points} vs {war.their_points} | "
                    f"Resistance {war.our_resistance} vs {war.their_resistance}",
                    f"Air: {holders.get(war.air_superiority, 'nobody')} | "
                    f"Ground: {holders.get(war.ground_control, 'nobody')} | "
                    f"Blockade: {holders.get(war.blockade, 'nobody')}",
                    _army(us),
                    _army(them),
                    _odds(odds),
                ]
            )

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(WarAdvisor(bot))

"""The war card and its Refresh button."""
import logging
import re
from datetime import datetime, timezone

import discord
from discord.ext import commands

from evergreen.services.war_card import holder, meter, status, table, us_and_them

log = logging.getLogger("evergreen.war_card")
NATION_URL = "https://politicsandwar.com/nation/id="
WAR_URL = "https://politicsandwar.com/nation/war/timeline/war="


async def build_card(bot: commands.Bot, guild_id: int, war_id: int, our_id: int):
    """(embed, view) for a war, seen from our_id's side."""
    war = await bot.war_details.load(guild_id, war_id)
    us, them = us_and_them(war, our_id)
    defending = war.defender.nation_id == us.nation_id
    now = datetime.now(timezone.utc)
    state = status(war)
    lines = [f"**{war.war_type.title()}** war · {state} · {war.turns_left} turns left"]
    if war.reason:
        lines.append(f"Reason: {discord.utils.escape_markdown(war.reason)}")
    for label, side in (("Us", us), ("Them", them)):
        role = f" · {side.position.title()}" if side.position else ""
        lines += [
            "",
            f"**{label}:** [{side.name}]({NATION_URL}{side.nation_id}) · {side.alliance}{role}",
            meter(side),
        ]
    lines += [
        f"```\n{table(us, them, now)}\n```",
        f"Ground: **{holder(war.ground_control, us, them)}** · "
        f"Air: **{holder(war.air_superiority, us, them)}** · "
        f"Blockade: **{holder(war.blockade, us, them)}**",
    ]
    colour = discord.Color.red() if defending else discord.Color.green()
    embed = discord.Embed(
        title=f"{'🛡️ Defending' if defending else '⚔️ Attacking'}: {us.name} vs {them.name}"[:256],
        url=f"{WAR_URL}{war.war_id}",
        description="\n".join(lines)[:4096],
        color=discord.Color.light_grey() if state == "Ended" else colour,
        timestamp=now,
    )
    embed.set_footer(text=f"War {war.war_id} · declared {war.declared[:16]} · updated")
    view = discord.ui.View(timeout=None)
    view.add_item(RefreshButton(war.war_id, us.nation_id))
    return embed, view


class RefreshButton(
    discord.ui.DynamicItem[discord.ui.Button],
    template=r"evergreen:war:(?P<war>\d+):(?P<us>\d+)",
):
    """Keeps working after a restart, because the ids are in the button."""

    def __init__(self, war_id: int, our_id: int) -> None:
        super().__init__(
            discord.ui.Button(
                label="Refresh", emoji="🔄", custom_id=f"evergreen:war:{war_id}:{our_id}"
            )
        )
        self.war_id, self.our_id = war_id, our_id

    @classmethod
    async def from_custom_id(
        cls, interaction: discord.Interaction, item: discord.ui.Button, match: re.Match
    ):
        return cls(int(match["war"]), int(match["us"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        try:
            embed, view = await build_card(
                interaction.client, interaction.guild_id, self.war_id, self.our_id
            )
            await interaction.edit_original_response(embed=embed, view=view)
        except Exception:
            log.exception("Could not refresh war %s", self.war_id)
            await interaction.followup.send("Couldn't refresh. Try again soon.", ephemeral=True)


class WarCards(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(RefreshButton)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(WarCards(bot))

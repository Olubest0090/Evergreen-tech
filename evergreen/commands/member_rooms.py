"""/memberrooms and /activity (admins and IA)."""
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import is_staff, reply
from evergreen.errors import UserError
from evergreen.services.target_rules import idle_days


async def _require_ia(interaction: discord.Interaction) -> None:
    if not await is_staff(interaction, "IA"):
        raise UserError("Only admins or IA can use this.")


class MemberCommands(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(description="Create and tidy member rooms")
    @app_commands.describe(preview="Only show what would change")
    @app_commands.guild_only()
    async def memberrooms(
        self, interaction: discord.Interaction, preview: bool = True
    ) -> None:
        async def action() -> str:
            await _require_ia(interaction)
            return await self.bot.get_cog("MemberRooms").sync(interaction.guild, preview)

        await reply(interaction, action)

    @app_commands.command(description="Ping members who have not logged in to the game")
    @app_commands.guild_only()
    async def activity(
        self, interaction: discord.Interaction, days: app_commands.Range[int, 1, 90] = 5
    ) -> None:
        async def action() -> str:
            await _require_ia(interaction)
            _, members = await self.bot.member_rooms.roster(interaction.guild_id)
            now = datetime.now(timezone.utc)
            idle = [m for m in members if idle_days(m.last_active, now) >= days]
            if not idle:
                return f"Nobody has been inactive for {days} days."
            pings = [f"<@{m.user_id}>" for m in idle if m.user_id]
            if pings:  # 50 per message stays within Discord's length limit
                for start in range(0, len(pings), 50):
                    await interaction.channel.send(
                        f"Please log in to Politics & War ({days}+ days inactive): "
                        + " ".join(pings[start : start + 50]),
                        allowed_mentions=discord.AllowedMentions(
                            everyone=False, roles=False, users=True
                        ),
                    )
            unlinked = ", ".join(m.name for m in idle if not m.user_id)
            return f"Pinged {len(pings)}. Not linked: {unlinked or 'none'}"

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(MemberCommands(bot))

"""/remind add, list and cancel."""
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import reply
from evergreen.errors import UserError
from evergreen.utils.duration import parse_duration

LIMIT = 20


class Reminders(commands.GroupCog, group_name="remind"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.guild_id is not None

    @app_commands.command(description="Remind me later")
    @app_commands.describe(when="Like 2d 3h 15m", message="What to remind you about")
    async def add(
        self,
        interaction: discord.Interaction,
        when: str,
        message: app_commands.Range[str, 1, 1000],
    ) -> None:
        async def action() -> str:
            delay = parse_duration(when)
            if not delay:
                raise UserError("Use a time like 2d 3h 15m, up to one year.")
            repo = self.bot.reminders
            if len(await repo.for_user(interaction.guild_id, interaction.user.id)) >= LIMIT:
                raise UserError(f"You already have {LIMIT} reminders.")
            due = datetime.now(timezone.utc) + delay
            await repo.add(
                interaction.guild_id,
                interaction.user.id,
                interaction.channel_id,
                message,
                due.isoformat(),
            )
            return f"I'll remind you <t:{int(due.timestamp())}:R>."

        await reply(interaction, action)

    @app_commands.command(name="list", description="Show my reminders")
    async def show(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            rows = await self.bot.reminders.for_user(interaction.guild_id, interaction.user.id)
            lines = [
                f"`{r['id']}` <t:{int(datetime.fromisoformat(r['due_at']).timestamp())}:R> "
                f"{r['message'][:60]}"
                for r in sorted(rows, key=lambda r: r["due_at"])
            ]
            return "\n".join(lines) or "You have no reminders."

        await reply(interaction, action)

    @app_commands.command(description="Cancel one of my reminders")
    @app_commands.describe(number="The number shown by /remind list")
    async def cancel(self, interaction: discord.Interaction, number: int) -> None:
        async def action() -> str:
            rows = await self.bot.reminders.for_user(interaction.guild_id, interaction.user.id)
            if number not in {r["id"] for r in rows}:
                raise UserError("You have no reminder with that number.")
            await self.bot.reminders.delete(number)
            return "Cancelled."

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Reminders(bot))

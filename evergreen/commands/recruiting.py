"""/recruiting: automatic in-game messages (admins and IA)."""
import logging

import discord
from discord import app_commands
from discord.ext import commands

from evergreen.api.pw_client import PWApiError
from evergreen.commands.common import is_staff, reply
from evergreen.errors import UserError
from evergreen.utils.duration import parse_duration

log = logging.getLogger("evergreen.recruiting_messages")
TYPES = [
    app_commands.Choice(name="Newly created nation", value="new"),
    app_commands.Choice(name="Just left an alliance", value="left"),
    app_commands.Choice(name="Applied to our alliance", value="applicant"),
]


async def _require_ia(interaction: discord.Interaction) -> None:
    if not await is_staff(interaction, "IA"):
        raise UserError("Only admins or IA can use this.")
    if await interaction.client.guild_repo.main_of(interaction.guild_id):
        raise UserError("Manage recruiting messages on the main server.")


class MessageModal(discord.ui.Modal, title="Recruiting message"):
    subject = discord.ui.TextInput(label="Title", max_length=50)
    body = discord.ui.TextInput(
        label="Message (HTML allowed)", style=discord.TextStyle.paragraph, max_length=4000
    )

    def __init__(self, kind: str, delay_minutes: int) -> None:
        super().__init__()
        self.kind, self.delay_minutes = kind, delay_minutes

    async def on_submit(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            await _require_ia(interaction)
            await interaction.client.guild_repo.ensure(
                interaction.guild_id, interaction.guild.name
            )
            await interaction.client.outreach_repo.save_message(
                {
                    "guild_id": interaction.guild_id,
                    "kind": self.kind,
                    "subject": self.subject.value,
                    "body": self.body.value,
                    "delay_minutes": self.delay_minutes,
                }
            )
            return "Saved and switched on. Use /recruiting test to preview it in game."

        await reply(interaction, action)


class RecruitingMessages(commands.GroupCog, group_name="recruiting"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.guild_id is not None

    @app_commands.command(description="Write a message and turn it on")
    @app_commands.describe(timer="Wait before sending, like 30m or 2h. 0 sends at once")
    @app_commands.choices(kind=TYPES)
    async def setup(
        self,
        interaction: discord.Interaction,
        kind: app_commands.Choice[str],
        timer: str = "0",
    ) -> None:
        delay = None if timer.strip() == "0" else parse_duration(timer)
        if timer.strip() != "0" and not delay:
            await interaction.response.send_message(
                "Use a timer like 30m, 2h or 1d.", ephemeral=True
            )
            return
        minutes = int(delay.total_seconds() // 60) if delay else 0
        await interaction.response.send_modal(MessageModal(kind.value, minutes))

    @app_commands.command(description="Choose where sent messages are reported")
    async def output(
        self, interaction: discord.Interaction, channel: discord.TextChannel
    ) -> None:
        async def action() -> str:
            await _require_ia(interaction)
            await self.bot.guild_repo.ensure(interaction.guild_id, interaction.guild.name)
            await self.bot.guild_repo.set_channel(interaction.guild_id, "recruit_log", channel.id)
            return f"Sent messages will be reported in {channel.mention}."

        await reply(interaction, action)

    @app_commands.command(name="list", description="Show the active messages")
    async def show(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            await _require_ia(interaction)
            saved = await self.bot.outreach_repo.messages(interaction.guild_id)
            lines = [
                f"**{t.name}:** {saved[t.value]['subject']} "
                f"(after {saved[t.value]['delay_minutes']} min)"
                for t in TYPES
                if t.value in saved
            ]
            return "\n".join(lines) or "No recruiting messages are on."

        await reply(interaction, action)

    @app_commands.command(description="Turn a message off")
    @app_commands.choices(kind=TYPES)
    async def stop(
        self, interaction: discord.Interaction, kind: app_commands.Choice[str]
    ) -> None:
        async def action() -> str:
            await _require_ia(interaction)
            await self.bot.outreach_repo.delete_message(interaction.guild_id, kind.value)
            return f"Stopped: {kind.name}."

        await reply(interaction, action)

    @app_commands.command(description="Send a saved message to your own nation")
    @app_commands.choices(kind=TYPES)
    async def test(
        self, interaction: discord.Interaction, kind: app_commands.Choice[str]
    ) -> None:
        async def action() -> str:
            await _require_ia(interaction)
            nation = await self.bot.linking.whois(interaction.guild_id, interaction.user.id)
            try:
                await self.bot.outreach.send_test(
                    interaction.guild_id, kind.value, nation.nation_id
                )
            except LookupError:
                raise UserError("Set up that message first.") from None
            except PWApiError:
                raise UserError(
                    "The game rejected it. It can't send to the API key owner's own nation."
                ) from None
            return "Sent. Check your in-game inbox."

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(RecruitingMessages(bot))

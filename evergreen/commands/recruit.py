"""/newmember setup and /accept."""
import logging

import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import is_staff, reply
from evergreen.commands.tickets import TOPIC as TICKET_TOPIC
from evergreen.errors import UserError
from evergreen.services.role_rules import has_staff_powers

log = logging.getLogger("evergreen.recruit")
WELCOME = "Welcome to the alliance! This is your private room."


def _check_role(interaction: discord.Interaction, role: discord.Role) -> None:
    if role.is_default() or role.managed or has_staff_powers(role.permissions):
        raise UserError(f"{role.name} can't be a recruit role.")
    if role >= interaction.guild.me.top_role:
        raise UserError(f"Move my role above {role.name} first.")


class Recruit(commands.Cog):
    newmember = app_commands.Group(
        name="newmember", description="New member roles and welcome", guild_only=True
    )

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @newmember.command(name="setup", description="Choose the roles new members get")
    @app_commands.describe(senior_role="Given instead from a city count")
    async def configure(
        self,
        interaction: discord.Interaction,
        member_role: discord.Role,
        senior_role: discord.Role | None = None,
        senior_cities: app_commands.Range[int, 1, 100] = 20,
        welcome: app_commands.Range[str, 1, 1800] = WELCOME,
    ) -> None:
        async def action() -> str:
            if not interaction.permissions.administrator:
                raise UserError("Only administrators can set this up.")
            for role in filter(None, (member_role, senior_role)):
                _check_role(interaction, role)
            await self.bot.guild_repo.ensure(interaction.guild_id, interaction.guild.name)
            await self.bot.recruits.save_settings(
                {
                    "guild_id": interaction.guild_id,
                    "member_role_id": member_role.id,
                    "senior_role_id": senior_role.id if senior_role else None,
                    "senior_cities": senior_cities,
                    "welcome": welcome.replace("\\n", "\n"),
                }
            )
            return "Saved. City roles such as C1-10 are used if they exist."

        await reply(interaction, action)

    @app_commands.command(description="Accept an applicant into the alliance")
    @app_commands.describe(applicant="Not needed inside their ticket")
    @app_commands.guild_only()
    async def accept(
        self, interaction: discord.Interaction, applicant: discord.Member | None = None
    ) -> None:
        finished: list[discord.TextChannel] = []  # tickets to close after replying

        async def action() -> str:
            if not await is_staff(interaction, "IA"):
                raise UserError("Only admins or IA can accept applicants.")
            settings = await self.bot.recruits.settings(interaction.guild_id)
            if not settings:
                raise UserError("Run /newmember setup first.")
            topic = getattr(interaction.channel, "topic", None) or ""
            ticket = interaction.channel if topic.startswith(TICKET_TOPIC) else None
            target = applicant
            if not target and ticket:
                try:
                    target = await interaction.guild.fetch_member(
                        int(topic.removeprefix(TICKET_TOPIC))
                    )
                except (ValueError, discord.NotFound):
                    raise UserError("The ticket owner is no longer here.") from None
            if not target:
                raise UserError("Name the applicant, or use this in their ticket.")
            message = await self._welcome(interaction.guild, target, settings)
            # Close only the accepted person's ticket, and only when all went well
            if ticket and topic == f"{TICKET_TOPIC}{target.id}" and "couldn't" not in message:
                finished.append(ticket)
            return message

        await reply(interaction, action)
        for channel in finished:
            try:
                await channel.delete(reason="Applicant accepted")
            except discord.HTTPException:
                log.warning("Could not delete the ticket in guild %s", interaction.guild_id)

    async def _welcome(self, guild, target, settings) -> str:
        member = await self.bot.recruiting.accept(guild.id, target.id)
        await self.bot.recruits.add(guild.id, target.id, member.nation_id)
        problems = []
        try:
            await self.bot.get_cog("Recruiting").apply_roles(target, member.cities, settings)
        except discord.HTTPException:
            problems.append("roles")
        try:
            room = await self.bot.get_cog("MemberRooms").ensure_room(guild, member, target)
            await room.send(f"{target.mention}\n{settings['welcome']}")
        except discord.HTTPException:
            problems.append("member room")
        if problems:
            return f"Accepted {member.name}, but I couldn't set up: {', '.join(problems)}."
        return f"Accepted {member.name}."


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Recruit(bot))

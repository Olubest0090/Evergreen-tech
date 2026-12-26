"""/ticket: a button that opens a private interview channel."""
import logging

import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import reply
from evergreen.errors import UserError

log = logging.getLogger("evergreen.tickets")
TOPIC = "evergreen-ticket:"
WELCOME = "Welcome! Tell us your nation link and a staff member will be with you."
ACCESS = discord.PermissionOverwrite(view_channel=True, send_messages=True)


class TicketButton(discord.ui.View):
    """Persistent: keeps working after a restart."""

    def __init__(self, bot: commands.Bot) -> None:
        super().__init__(timeout=None)
        self.bot = bot
        self._opening: set[tuple[int, int]] = set()  # stops double clicks

    @discord.ui.button(label="Create Ticket", custom_id="evergreen:ticket")
    async def create(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        async def action() -> str:
            who = (interaction.guild_id, interaction.user.id)
            if who in self._opening:
                raise UserError("Your ticket is being created.")
            self._opening.add(who)
            try:
                return await self._open(interaction.guild, interaction.user)
            finally:
                self._opening.discard(who)

        await reply(interaction, action)

    async def _open(self, guild: discord.Guild, user: discord.Member) -> str:
        topic = f"{TOPIC}{user.id}"
        if existing := discord.utils.get(guild.text_channels, topic=topic):
            return f"You already have a ticket: {existing.mention}"
        settings = await self.bot.tickets.settings(guild.id)
        role = guild.get_role(settings["staff_role_id"]) if settings else None
        category = guild.get_channel(settings["category_id"]) if settings else None
        if not role or not isinstance(category, discord.CategoryChannel):
            raise UserError("Tickets are not set up properly. Tell an administrator.")
        channel = await guild.create_text_channel(
            f"interview-{user.name}"[:100],
            category=category,
            topic=topic,
            overwrites={
                guild.default_role: discord.PermissionOverwrite(view_channel=False),
                guild.me: ACCESS,
                role: ACCESS,
                user: ACCESS,
            },
        )
        await channel.send(
            f"{user.mention} {role.mention}\n{settings['welcome']}",
            allowed_mentions=discord.AllowedMentions(everyone=False, users=[user], roles=[role]),
        )
        return f"Your ticket is ready: {channel.mention}"


class Tickets(commands.GroupCog, group_name="ticket"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_view(TicketButton(self.bot))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.guild_id is not None

    @app_commands.command(description="Post the Create Ticket button")
    @app_commands.describe(welcome="Message in each new ticket. Type \\n for a new line")
    async def setup(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        staff_role: discord.Role,
        category: discord.CategoryChannel,
        welcome: app_commands.Range[str, 1, 1800] = WELCOME,
    ) -> None:
        async def action() -> str:
            if not interaction.permissions.administrator:
                raise UserError("Only administrators can set up tickets.")
            await self.bot.guild_repo.ensure(interaction.guild_id, interaction.guild.name)
            await self.bot.tickets.save(
                interaction.guild_id, staff_role.id, category.id, welcome.replace("\\n", "\n")
            )
            await channel.send("Want to join? Open a ticket.", view=TicketButton(self.bot))
            return f"Tickets are ready in {channel.mention}. Delete a ticket channel to close it."

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Tickets(bot))

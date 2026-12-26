"""/selfrole: members react to a message to get a role."""
import logging

import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import reply
from evergreen.errors import UserError
from evergreen.services.role_rules import has_staff_powers

log = logging.getLogger("evergreen.selfrole")


def _check_role(interaction: discord.Interaction, role: discord.Role) -> None:
    if not interaction.permissions.administrator:
        raise UserError("Only administrators can set up self-roles.")
    if role.is_default() or role.managed or has_staff_powers(role.permissions):
        raise UserError("That role can't be self-assigned.")
    if role >= interaction.guild.me.top_role:
        raise UserError("Move my role above that one first.")
    if interaction.user.id != interaction.guild.owner_id and role >= interaction.user.top_role:
        raise UserError("You can only offer roles below your own.")


class SelfRole(commands.GroupCog, group_name="selfrole"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.guild_id is not None

    async def _attach(self, message: discord.Message, emoji: str, role: discord.Role) -> None:
        try:
            await message.add_reaction(emoji)
        except discord.HTTPException:
            raise UserError("I couldn't add that emoji.") from None
        await self.bot.selfroles.add(message.guild.id, message.id, emoji, role.id)

    @app_commands.command(description="Post a new self-role message")
    async def create(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        text: app_commands.Range[str, 1, 1500],
        emoji: str,
        role: discord.Role,
    ) -> None:
        async def action() -> str:
            _check_role(interaction, role)
            message = await channel.send(text, allowed_mentions=discord.AllowedMentions.none())
            await self._attach(message, emoji.strip(), role)
            return f"Posted. Message ID: {message.id}"

        await reply(interaction, action)

    @app_commands.command(description="Add another role to a self-role message")
    async def add(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        message_id: str,
        emoji: str,
        role: discord.Role,
    ) -> None:
        async def action() -> str:
            _check_role(interaction, role)
            try:
                message = await channel.fetch_message(int(message_id))
            except (ValueError, discord.NotFound):
                raise UserError("Message not found in that channel.") from None
            if message.author.id != self.bot.user.id:
                raise UserError("Pick a message that I posted.")
            await self._attach(message, emoji.strip(), role)
            return "Role added."

        await reply(interaction, action)

    async def _change(self, payload: discord.RawReactionActionEvent, give: bool) -> None:
        guild = self.bot.get_guild(payload.guild_id or 0)
        if not guild or payload.user_id == self.bot.user.id:
            return
        try:
            role_id = await self.bot.selfroles.role_for(payload.message_id, str(payload.emoji))
            role = guild.get_role(role_id) if role_id else None
            if not role or has_staff_powers(role.permissions):  # may have changed since setup
                return
            member = payload.member or await guild.fetch_member(payload.user_id)
            await (member.add_roles if give else member.remove_roles)(role)
        except Exception:
            log.exception("Self-role change failed in guild %s", guild.id)

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent) -> None:
        await self._change(payload, True)

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent) -> None:
        await self._change(payload, False)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SelfRole(bot))

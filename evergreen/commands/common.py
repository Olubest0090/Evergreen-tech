"""Helpers shared by the slash commands."""
import logging
from collections.abc import Awaitable, Callable

import discord

from evergreen.services.linking import LinkError

log = logging.getLogger("evergreen.commands")


async def is_staff(interaction: discord.Interaction, position: str) -> bool:
    """Server administrator, or holder of the given government role."""
    if interaction.permissions.administrator:
        return True
    roles = await interaction.client.roles.all(interaction.guild_id)
    return any(role.id == roles.get(position) for role in interaction.user.roles)


async def reply(interaction: discord.Interaction, action: Callable[[], Awaitable[str]]) -> None:
    """Run an action and show its result privately."""
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        message = await action()
    except LinkError as error:
        message = str(error)
    except Exception:
        log.exception("Command failed in guild %s", interaction.guild_id)
        message = "Something went wrong. Please try again."
    await interaction.followup.send(message[:2000], ephemeral=True)

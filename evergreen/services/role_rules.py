"""Which roles are safe to hand out by reaction."""
import discord

DANGEROUS = discord.Permissions(
    administrator=True,
    manage_guild=True,
    manage_roles=True,
    manage_channels=True,
    manage_messages=True,
    manage_webhooks=True,
    kick_members=True,
    ban_members=True,
    moderate_members=True,
    mention_everyone=True,
)


def has_staff_powers(permissions: discord.Permissions) -> bool:
    return bool(permissions.value & DANGEROUS.value)

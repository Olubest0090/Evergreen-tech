"""/setup: link this server to an alliance (server administrators only)."""
import logging

import discord
from discord import app_commands
from discord.ext import commands

from evergreen.services.setup import SetupError

log = logging.getLogger("evergreen.setup")


class ApiKeyModal(discord.ui.Modal, title="Alliance API key"):
    api_key = discord.ui.TextInput(label="Politics & War API key", max_length=100)

    def __init__(self, alliance_id: int, defense_id: int, offense_id: int) -> None:
        super().__init__()
        self.ids = (alliance_id, defense_id, offense_id)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        alliance_id, defense_id, offense_id = self.ids
        try:
            name = await interaction.client.setup_service.link(
                interaction.guild_id,
                interaction.guild.name,
                alliance_id,
                self.api_key.value.strip(),
                defense_id,
                offense_id,
            )
            message = f"Linked to {name}. War alerts are on."
        except SetupError as error:
            message = str(error)
        except Exception:
            log.exception("Setup failed for guild %s", interaction.guild_id)
            message = "Setup failed. Check the key and try again."
        await interaction.followup.send(message, ephemeral=True)


class Setup(commands.Cog):
    @app_commands.command(name="setup", description="Link this server to your alliance")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    @app_commands.checks.has_permissions(administrator=True)
    async def setup_alliance(
        self,
        interaction: discord.Interaction,
        alliance_id: int,
        defense_channel: discord.TextChannel,
        offense_channel: discord.TextChannel,
    ) -> None:
        await interaction.response.send_modal(
            ApiKeyModal(alliance_id, defense_channel.id, offense_channel.id)
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Setup())

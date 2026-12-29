"""/ask and /knowledge."""
import discord
from discord import app_commands
from discord.ext import commands

from evergreen.commands.common import is_staff, reply
from evergreen.errors import UserError
from evergreen.services.knowledge_rules import parse_lines
from evergreen.utils.catalogue import command_catalogue

MAX_BYTES = 100_000


async def _require_ia(interaction: discord.Interaction) -> None:
    if not await is_staff(interaction, "IA"):
        raise UserError("Only admins or IA can change the answers.")


class Knowledge(commands.Cog):
    knowledge = app_commands.Group(
        name="knowledge", description="The alliance's verified answers", guild_only=True
    )

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(description="Ask me something")
    @app_commands.guild_only()
    async def ask(
        self, interaction: discord.Interaction, question: app_commands.Range[str, 2, 300]
    ) -> None:
        async def action() -> str:
            return await self.bot.chat.answer(
                interaction.guild_id,
                interaction.channel_id,
                interaction.user.id,
                question,
                command_catalogue(self.bot.tree),
            )

        await reply(interaction, action)

    async def _save(
        self, interaction: discord.Interaction, entries: list[tuple[str, str]]
    ) -> None:
        await self.bot.guild_repo.ensure(interaction.guild_id, interaction.guild.name)
        owner = await self.bot.knowledge.owner(interaction.guild_id)
        for keywords, answer in entries:
            await self.bot.knowledge_repo.save(owner, keywords, answer, "")

    @knowledge.command(name="add", description="Add or replace one answer")
    @app_commands.describe(keywords="Words that trigger it, separated by commas")
    async def add(
        self,
        interaction: discord.Interaction,
        keywords: app_commands.Range[str, 2, 200],
        answer: app_commands.Range[str, 1, 1500],
    ) -> None:
        async def action() -> str:
            await _require_ia(interaction)
            entries, _ = parse_lines(f"{keywords} | {answer}")
            if not entries:
                raise UserError("Give at least one keyword and an answer.")
            await self._save(interaction, entries)
            return "Saved."

        await reply(interaction, action)

    @knowledge.command(name="import", description="Add answers from a text file")
    @app_commands.describe(file="One per line: keywords | answer")
    async def load(self, interaction: discord.Interaction, file: discord.Attachment) -> None:
        async def action() -> str:
            await _require_ia(interaction)
            if file.size > MAX_BYTES:
                raise UserError("That file is too large.")
            try:
                text = (await file.read()).decode("utf-8-sig")
            except UnicodeDecodeError:
                raise UserError("Send a plain text file.") from None
            entries, bad = parse_lines(text)
            await self._save(interaction, entries)
            return f"Saved {len(entries)} answers. {bad} lines could not be read."

        await reply(interaction, action)

    @knowledge.command(name="list", description="Show this server's keywords")
    async def show(self, interaction: discord.Interaction) -> None:
        async def action() -> str:
            await _require_ia(interaction)
            owner = await self.bot.knowledge.owner(interaction.guild_id)
            rows = await self.bot.knowledge_repo.entries(owner)
            return "\n".join(f"• {r['keywords']}" for r in rows) or "Nothing added yet."

        await reply(interaction, action)

    @knowledge.command(name="remove", description="Remove one answer")
    @app_commands.describe(keywords="Exactly as shown by /knowledge list")
    async def remove(self, interaction: discord.Interaction, keywords: str) -> None:
        async def action() -> str:
            await _require_ia(interaction)
            owner = await self.bot.knowledge.owner(interaction.guild_id)
            await self.bot.knowledge_repo.delete(owner, keywords.strip().lower())
            return "Removed, if it was there."

        await reply(interaction, action)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Knowledge(bot))

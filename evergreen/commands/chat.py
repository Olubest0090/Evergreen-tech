"""Chat by mentioning the bot or replying to it."""
import discord
from discord.ext import commands

from evergreen.utils.catalogue import command_catalogue


class Chat(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._cooldown = commands.CooldownMapping.from_cooldown(
            3, 30, commands.BucketType.user
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        # Discord shows message text to the bot only when it is mentioned
        if message.author.bot or not message.guild or self.bot.user not in message.mentions:
            return
        text = message.content
        for mention in (f"<@{self.bot.user.id}>", f"<@!{self.bot.user.id}>"):
            text = text.replace(mention, "")
        text = text.strip()[:1000]
        if self._cooldown.get_bucket(message).update_rate_limit():
            return
        if not text:
            await message.reply("Hi! Ask me anything.", mention_author=False)
            return
        async with message.channel.typing():
            answer = await self.bot.chat.answer(
                message.guild.id,
                message.channel.id,
                message.author.id,
                text,
                command_catalogue(self.bot.tree),
            )
        await message.reply(answer, allowed_mentions=discord.AllowedMentions.none())


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Chat(bot))

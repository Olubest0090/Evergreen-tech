"""Start the bot."""
import logging

import discord
from discord.ext import commands

from evergreen.config import load_config

log = logging.getLogger("evergreen")


class EvergreenBot(commands.Bot):
    def __init__(self) -> None:
        super().__init__(command_prefix="!", intents=discord.Intents.default())

    async def setup_hook(self) -> None:
        await self.tree.sync()  # global, so every server gets the commands

    async def on_ready(self) -> None:
        log.info("Logged in as %s", self.user)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    config = load_config()
    EvergreenBot().run(config.discord_token, log_handler=None)


if __name__ == "__main__":
    main()

"""Answer from stored knowledge only."""
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.knowledge import KnowledgeRepository
from evergreen.services.knowledge_rules import best_answer

GAME = 0  # entries every server shares


class KnowledgeService:
    def __init__(self, repo: KnowledgeRepository, guilds: GuildRepository) -> None:
        self._repo, self._guilds = repo, guilds

    async def owner(self, guild_id: int) -> int:
        """A milcom server shares its main server's answers."""
        return await self._guilds.main_of(guild_id) or guild_id

    async def ask(self, guild_id: int, question: str) -> str:
        server = await self._repo.entries(await self.owner(guild_id))
        entry = best_answer(question, server, await self._repo.entries(GAME))
        if not entry:
            return "I don't know. I have no verified answer for that, so please ask government."
        source = f"\nSource: <{entry['source']}>" if entry["source"] else ""
        return f"{entry['answer']}{source}"

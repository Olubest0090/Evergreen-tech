"""A server's alliances and their API keys."""
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.errors import UserError
from evergreen.utils.crypto import SecretBox


async def server_keys(guilds: GuildRepository, box: SecretBox, guild_id: int) -> dict[int, str]:
    """{alliance id: API key}. Raises if the server is not set up."""
    rows = await guilds.credentials(guild_id)
    if not rows:
        raise UserError("An administrator needs to run /setup first.")
    return {row["alliance_id"]: box.decrypt(row["api_key_enc"]) for row in rows}

"""Direct messages to members of one server."""
import discord


async def send_dms(guild: discord.Guild, user_ids: list[int], text: str) -> tuple[int, int]:
    """(sent, failed). People outside this server are never messaged."""
    sent = failed = 0
    for user_id in user_ids:
        try:
            member = await guild.fetch_member(user_id)
            await member.send(text)
            sent += 1
        except discord.HTTPException:
            failed += 1  # left the server, or DMs are closed
    return sent, failed

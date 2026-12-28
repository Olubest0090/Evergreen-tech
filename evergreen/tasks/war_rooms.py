"""Open, update and close war rooms every five minutes."""
import logging
from datetime import datetime, timezone

import discord
from discord.ext import commands, tasks

from evergreen.commands.war_card import build_card
from evergreen.services.war_room_rules import Enemy, is_expired

log = logging.getLogger("evergreen.war_rooms")
ACCESS = discord.PermissionOverwrite(view_channel=True, send_messages=True)


class WarRooms(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.sync.start()

    async def cog_unload(self) -> None:
        self.sync.cancel()

    @tasks.loop(minutes=5)
    async def sync(self) -> None:
        try:
            servers = await self.bot.war_rooms.servers()
        except Exception:
            log.exception("Could not list servers")
            return
        for guild_id, rows in servers.items():
            try:
                await self._sync_guild(guild_id, rows)
            except Exception:
                log.exception("War room sync failed for guild %s", guild_id)

    @sync.before_loop
    async def before_sync(self) -> None:
        await self.bot.wait_until_ready()

    async def _sync_guild(self, guild_id: int, rows: list[dict]) -> None:
        guild = self.bot.get_guild(guild_id)
        category_id = await self.bot.war_rooms.category_id(guild_id)
        category = guild.get_channel(category_id) if guild and category_id else None
        if not isinstance(category, discord.CategoryChannel):
            return
        enemies = await self.bot.war_rooms.enemies(rows)
        rooms = {r["enemy_id"]: r for r in await self.bot.war_room_repo.all(guild_id)}
        for enemy_id, enemy in enemies.items():
            await self._open(guild, category, enemy, rooms.get(enemy_id))
        for enemy_id, room in rooms.items():
            if enemy_id not in enemies:
                await self._close(guild, room)

    async def _overwrites(self, guild: discord.Guild, enemy: Enemy) -> dict:
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            guild.me: ACCESS,
        }
        role_id = await self.bot.war_rooms.military_role_id(guild.id)
        if role_id and (role := guild.get_role(role_id)):
            overwrites[role] = ACCESS
        for user_id in await self.bot.war_rooms.user_ids(enemy.our_nations):
            try:
                overwrites[await guild.fetch_member(user_id)] = ACCESS
            except discord.NotFound:
                continue  # linked, but not in this server
        return overwrites

    async def _open(self, guild, category, enemy: Enemy, room: dict | None) -> None:
        overwrites = await self._overwrites(guild, enemy)
        channel = guild.get_channel(room["channel_id"]) if room else None
        if channel is None:
            channel = await guild.create_text_channel(
                f"war-{enemy.name}"[:100], category=category, overwrites=overwrites
            )
            await self.bot.war_room_repo.save(guild.id, enemy.nation_id, channel.id)
            await channel.send(
                f"War room for **{enemy.name}**\n"
                f"https://politicsandwar.com/nation/id={enemy.nation_id}"
            )
            await self._post_cards(channel, enemy)
            return
        if {t.id for t in channel.overwrites} != {t.id for t in overwrites}:
            await channel.edit(overwrites=overwrites)
        if room["ended_at"]:  # fighting again
            await self.bot.war_room_repo.save(guild.id, enemy.nation_id, channel.id)

    async def _post_cards(self, channel: discord.TextChannel, enemy: Enemy) -> None:
        for war_id, our_id in sorted(enemy.wars):
            try:
                embed, view = await build_card(self.bot, channel.guild.id, war_id, our_id)
                await channel.send(embed=embed, view=view)
            except Exception:
                log.exception("Could not post war %s in its room", war_id)

    async def _close(self, guild: discord.Guild, room: dict) -> None:
        now = datetime.now(timezone.utc)
        channel = guild.get_channel(room["channel_id"])
        if channel and not room["ended_at"]:
            await self.bot.war_room_repo.save(
                guild.id, room["enemy_id"], channel.id, now.isoformat()
            )
            await channel.send("All wars here have ended. This room closes in 6 hours.")
        elif channel is None or is_expired(room["ended_at"], now):
            if channel:
                await channel.delete(reason="War over")
            await self.bot.war_room_repo.delete(guild.id, room["enemy_id"])


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(WarRooms(bot))

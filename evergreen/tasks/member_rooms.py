"""Create, move and remove member rooms."""
import asyncio
import logging
from collections import defaultdict

import discord
from discord.ext import commands, tasks

from evergreen.models.member import Member
from evergreen.services.room_rules import (
    CATEGORY_LIMIT,
    category_name,
    has_left,
    parse_topic,
    topic_for,
)

log = logging.getLogger("evergreen.member_rooms")
ACCESS = discord.PermissionOverwrite(view_channel=True, send_messages=True)


def _rooms(guild: discord.Guild) -> list[tuple[discord.TextChannel, tuple[int, int, int]]]:
    return [(c, parsed) for c in guild.text_channels if (parsed := parse_topic(c.topic))]


async def _in_server(guild: discord.Guild, user_id: int) -> discord.Member | None:
    try:
        return await guild.fetch_member(user_id)
    except discord.NotFound:
        return None


class MemberRooms(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._locks: defaultdict[int, asyncio.Lock] = defaultdict(asyncio.Lock)
        self.sweep.start()

    async def cog_unload(self) -> None:
        self.sweep.cancel()

    async def ensure_room(
        self, guild: discord.Guild, member: Member, user: discord.Member
    ) -> discord.TextChannel:
        """The member's room, created if it does not exist yet."""
        async with self._locks[guild.id]:
            for channel, (_, nation_id, _) in _rooms(guild):
                if nation_id == member.nation_id:
                    return channel
            return await self._create(guild, member, user)

    async def sync(self, guild: discord.Guild, preview: bool) -> str:
        """Create and move rooms, and remove those no longer needed."""
        async with self._locks[guild.id]:
            linked, members = await self.bot.member_rooms.roster(guild.id)
            removed = await self._remove(guild, linked, members, preview)
            existing = {nation: c for c, (_, nation, _) in _rooms(guild)}
            created = moved = skipped = 0
            for member in members:
                channel = existing.get(member.nation_id)
                if channel:
                    moved += await self._move(channel, member, preview)
                elif member.user_id and (user := await _in_server(guild, member.user_id)):
                    if not preview:
                        await self._create(guild, member, user)
                    created += 1
                else:
                    skipped += 1
        verb = "Would create" if preview else "Created"
        return (
            f"{verb} {created}, move {moved}, remove {removed}. "
            f"{skipped} skipped (not linked or not in this server)."
        )

    async def _remove(self, guild, linked: set[int], members: list[Member], preview: bool) -> int:
        nations = {m.nation_id for m in members}
        removed = 0
        for channel, (alliance_id, nation_id, user_id) in _rooms(guild):
            if alliance_id not in linked:
                continue
            gone = has_left(alliance_id, nation_id, linked, nations)
            if gone or not await _in_server(guild, user_id):
                if not preview:
                    await channel.delete(reason="Member left")
                removed += 1
        return removed

    async def _category(self, guild: discord.Guild, name: str) -> discord.CategoryChannel:
        number = 1
        while True:
            full_name = name if number == 1 else f"{name} {number}"
            category = discord.utils.get(guild.categories, name=full_name)
            if not category:
                hidden = discord.PermissionOverwrite(view_channel=False)
                return await guild.create_category(
                    full_name, overwrites={guild.default_role: hidden, guild.me: ACCESS}
                )
            if len(category.channels) < CATEGORY_LIMIT:
                return category
            number += 1

    async def _move(self, channel, member: Member, preview: bool) -> int:
        wanted = category_name(member.cities)
        current = channel.category.name if channel.category else ""
        if current == wanted or current.startswith(f"{wanted} "):
            return 0
        if not preview:
            await channel.edit(category=await self._category(channel.guild, wanted))
        return 1

    async def _create(
        self, guild, member: Member, user: discord.Member
    ) -> discord.TextChannel:
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            guild.me: ACCESS,
            user: ACCESS,
        }
        role_id = await self.bot.member_rooms.staff_role_id(guild.id)
        if role_id and (role := guild.get_role(role_id)):
            overwrites[role] = ACCESS
        return await guild.create_text_channel(
            member.name[:100],
            category=await self._category(guild, category_name(member.cities)),
            topic=topic_for(member.alliance_id, member.nation_id, user.id),
            overwrites=overwrites,
        )

    @tasks.loop(minutes=30)
    async def sweep(self) -> None:
        """Automatic clean-up only; new rooms are made by /memberrooms sync."""
        try:
            server_ids = await self.bot.member_rooms.server_ids()
        except Exception:
            log.exception("Could not list servers")
            return
        for guild_id in server_ids:
            guild = self.bot.get_guild(guild_id)
            if not guild or not _rooms(guild):
                continue
            try:
                async with self._locks[guild.id]:
                    linked, members = await self.bot.member_rooms.roster(guild.id)
                    await self._remove(guild, linked, members, preview=False)
            except Exception:
                log.exception("Room clean-up failed for guild %s", guild_id)

    @sweep.before_loop
    async def before_sweep(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(MemberRooms(bot))

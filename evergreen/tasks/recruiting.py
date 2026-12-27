"""Keep recruit roles up to date."""
import logging

import discord
from discord.ext import commands, tasks

from evergreen.services.recruit_rules import city_role_name, tier_roles
from evergreen.services.role_rules import has_staff_powers

log = logging.getLogger("evergreen.recruiting")


def _city_roles(guild: discord.Guild) -> dict[str, discord.Role]:
    names = {city_role_name(n) for n in range(1, 101, 10)}
    return {r.name: r for r in guild.roles if r.name in names}


class Recruiting(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.sweep.start()

    async def cog_unload(self) -> None:
        self.sweep.cancel()

    async def apply_roles(self, member: discord.Member, cities: int, settings: dict) -> None:
        give, take = tier_roles(cities, settings)
        by_city = _city_roles(member.guild)
        wanted = [member.guild.get_role(give), by_city.get(city_role_name(cities))]
        unwanted = [member.guild.get_role(take)] if take else []
        unwanted += [r for name, r in by_city.items() if name != city_role_name(cities)]
        held = set(member.roles)
        add = [r for r in wanted if r and r not in held and not has_staff_powers(r.permissions)]
        remove = [r for r in unwanted if r and r in held]
        if add:
            await member.add_roles(*add, reason="Recruit roles")
        if remove:
            await member.remove_roles(*remove, reason="Recruit roles")

    async def _remove_roles(self, member: discord.Member, settings: dict) -> None:
        ids = {settings["member_role_id"], settings.get("senior_role_id")}
        cities = set(_city_roles(member.guild).values())
        held = [r for r in member.roles if r.id in ids or r in cities]
        if held:
            await member.remove_roles(*held, reason="Left the alliance")

    async def _sweep_guild(self, guild: discord.Guild, settings: dict) -> None:
        _, members = await self.bot.member_rooms.roster(guild.id)  # raises on partial data
        recruits = {r["user_id"]: r["nation_id"] for r in await self.bot.recruits.all(guild.id)}
        current = {m.nation_id: m for m in members}
        linked = {m.user_id: m for m in members if m.user_id}
        for user_id in set(recruits) | set(linked):
            entry = linked.get(user_id) or current.get(recruits.get(user_id))
            try:
                try:
                    member = await guild.fetch_member(user_id)
                except discord.NotFound:
                    await self.bot.recruits.remove(guild.id, user_id)
                    continue
                if entry:
                    await self.apply_roles(member, entry.cities, settings)
                    await self.bot.recruits.add(guild.id, user_id, entry.nation_id)
                else:
                    await self._remove_roles(member, settings)
                    await self.bot.recruits.remove(guild.id, user_id)
            except discord.HTTPException:
                log.warning("Could not update roles for %s in guild %s", user_id, guild.id)

    @tasks.loop(minutes=30)
    async def sweep(self) -> None:
        try:
            server_ids = await self.bot.member_rooms.server_ids()
        except Exception:
            log.exception("Could not list servers")
            return
        for guild_id in server_ids:
            try:
                guild = self.bot.get_guild(guild_id)
                if guild and (settings := await self.bot.recruits.settings(guild_id)):
                    await self._sweep_guild(guild, settings)
            except Exception:
                log.exception("Recruit sweep failed for guild %s", guild_id)

    @sweep.before_loop
    async def before_sweep(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Recruiting(bot))

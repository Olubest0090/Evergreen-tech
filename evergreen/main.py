"""Start the bot."""
import logging

import aiohttp
import discord
from discord.ext import commands

from evergreen.api.ai import AiClient
from evergreen.api.audit import AuditApi
from evergreen.api.combat import CombatApi
from evergreen.api.game import GameApi
from evergreen.api.members import MemberApi
from evergreen.api.messaging import MessagingApi
from evergreen.api.pw_client import PWClient
from evergreen.api.recruit import RecruitApi
from evergreen.api.spies import SpyApi
from evergreen.api.spy_targets import SpyTargetApi
from evergreen.api.targets import TargetApi
from evergreen.api.war_details import WarDetailsApi
from evergreen.api.wiki import WikiClient
from evergreen.config import Config, load_config
from evergreen.db.client import Database
from evergreen.db.repositories.coalitions import CoalitionRepository
from evergreen.db.repositories.features import FeatureRepository
from evergreen.db.repositories.guilds import GuildRepository
from evergreen.db.repositories.knowledge import KnowledgeRepository
from evergreen.db.repositories.members import MemberRepository
from evergreen.db.repositories.outreach import OutreachRepository
from evergreen.db.repositories.recruits import RecruitRepository
from evergreen.db.repositories.reminders import ReminderRepository
from evergreen.db.repositories.roles import RoleRepository
from evergreen.db.repositories.selfroles import SelfRoleRepository
from evergreen.db.repositories.spies import SpyRepository
from evergreen.db.repositories.tickets import TicketRepository
from evergreen.db.repositories.war_rooms import WarRoomRepository
from evergreen.db.repositories.wars import WarRepository
from evergreen.services.advisor import AdvisorService
from evergreen.services.audit import AuditService
from evergreen.services.chat import ChatService
from evergreen.services.coalitions import CoalitionService
from evergreen.services.counter import CounterService
from evergreen.services.finder import FinderService
from evergreen.services.guides import GuideService
from evergreen.services.knowledge import KnowledgeService
from evergreen.services.linking import LinkingService
from evergreen.services.live import LiveService
from evergreen.services.member_rooms import MemberRoomService
from evergreen.services.outreach import OutreachService
from evergreen.services.recruiting import RecruitingService
from evergreen.services.revenue import RevenueService
from evergreen.services.roster import RosterService
from evergreen.services.server_links import ServerLinkService
from evergreen.services.setup import SetupService
from evergreen.services.spy_alerts import SpyAlertService
from evergreen.services.spy_finder import SpyFinderService
from evergreen.services.war_alerts import WarAlertService
from evergreen.services.war_details import WarDetailService
from evergreen.services.war_rooms import WarRoomService
from evergreen.utils.crypto import SecretBox

log = logging.getLogger("evergreen")
EXTENSIONS = (
    "evergreen.commands.setup",
    "evergreen.commands.server",
    "evergreen.commands.link",
    "evergreen.commands.govrole",
    "evergreen.commands.coalition",
    "evergreen.commands.counter",
    "evergreen.commands.war_room",
    "evergreen.commands.orders",
    "evergreen.commands.find",
    "evergreen.commands.war_advisor",
    "evergreen.commands.spy",
    "evergreen.commands.reminders",
    "evergreen.commands.selfrole",
    "evergreen.commands.massdm",
    "evergreen.commands.tickets",
    "evergreen.commands.audit",
    "evergreen.commands.member_rooms",
    "evergreen.commands.recruit",
    "evergreen.commands.revenue",
    "evergreen.commands.recruiting",
    "evergreen.commands.war_card",
    "evergreen.commands.knowledge",
    "evergreen.commands.spy_finder",
    "evergreen.commands.chat",
    "evergreen.tasks.war_alerts",
    "evergreen.tasks.war_rooms",
    "evergreen.tasks.spy_alerts",
    "evergreen.tasks.reminders",
    "evergreen.tasks.member_rooms",
    "evergreen.tasks.recruiting",
    "evergreen.tasks.outreach",
)


class EvergreenBot(commands.Bot):
    def __init__(self, config: Config) -> None:
        super().__init__(command_prefix="!", intents=discord.Intents.default())
        self.config = config

    async def setup_hook(self) -> None:
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
        api = PWClient(self.session)
        db = Database(self.session, self.config.supabase_url, self.config.supabase_service_key)
        guilds, box = GuildRepository(db), SecretBox(self.config.encryption_key)
        self.setup_service = SetupService(api, guilds, box)
        self.war_alerts = WarAlertService(api, guilds, WarRepository(db), box)
        self.guild_repo, self.roles = guilds, RoleRepository(db)
        self.linking = LinkingService(api, guilds, MemberRepository(db), box)
        self.coalitions = CoalitionService(api, guilds, CoalitionRepository(db), box)
        self.counters = CounterService(api, guilds, MemberRepository(db), box)
        self.war_room_repo = WarRoomRepository(db)
        self.war_rooms = WarRoomService(api, guilds, MemberRepository(db), self.roles, box)
        self.features = FeatureRepository(db)
        self.finder = FinderService(
            TargetApi(self.session), guilds, MemberRepository(db), CoalitionRepository(db), box
        )
        self.advisor = AdvisorService(
            CombatApi(self.session), guilds, MemberRepository(db), self.war_room_repo, box
        )
        self.spy_repo = SpyRepository(db)
        self.spy_alerts = SpyAlertService(SpyApi(self.session), guilds, self.spy_repo, box)
        self.reminders, self.selfroles = ReminderRepository(db), SelfRoleRepository(db)
        self.roster = RosterService(api, guilds, MemberRepository(db), box)
        self.tickets = TicketRepository(db)
        self.audits = AuditService(AuditApi(self.session), guilds, box)
        self.member_rooms = MemberRoomService(
            MemberApi(self.session), guilds, MemberRepository(db), self.roles, box
        )
        self.recruits = RecruitRepository(db)
        self.recruiting = RecruitingService(
            RecruitApi(self.session, self.config.pnw_bot_key), guilds, MemberRepository(db), box
        )
        self.revenue = RevenueService(self.session, guilds, MemberRepository(db), box)
        self.outreach_repo = OutreachRepository(db)
        self.outreach = OutreachService(
            MessagingApi(self.session), guilds, self.outreach_repo, box
        )
        self.server_links = ServerLinkService(guilds)
        self.war_details = WarDetailService(WarDetailsApi(self.session), guilds, box)
        self.knowledge_repo = KnowledgeRepository(db)
        self.knowledge = KnowledgeService(self.knowledge_repo, guilds)
        self.spy_finder = SpyFinderService(
            SpyTargetApi(self.session),
            guilds,
            MemberRepository(db),
            CoalitionRepository(db),
            box,
        )
        ai = AiClient(
            self.session, self.config.ai_api_url, self.config.ai_api_key, self.config.ai_model
        )
        live = LiveService(GameApi(self.session), guilds, MemberRepository(db), box)
        guides = GuideService(WikiClient(self.session), ai)
        self.chat = ChatService(ai, self.knowledge, live, guides)
        for extension in EXTENSIONS:
            await self.load_extension(extension)
        await self.tree.sync()  # global, so every server gets the commands

    async def close(self) -> None:
        await super().close()
        if hasattr(self, "session"):
            await self.session.close()

    async def on_ready(self) -> None:
        log.info("Logged in as %s", self.user)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    config = load_config()
    EvergreenBot(config).run(config.discord_token, log_handler=None)


if __name__ == "__main__":
    main()

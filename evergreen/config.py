"""Environment variables, checked once at startup."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    discord_token: str
    supabase_url: str
    supabase_service_key: str
    encryption_key: str
    pnw_bot_key: str = ""  # optional: lets /accept accept in game


def load_config() -> Config:
    """Read the settings, naming every missing one."""
    load_dotenv()
    names = ["DISCORD_TOKEN", "SUPABASE_URL", "SUPABASE_SERVICE_KEY", "ENCRYPTION_KEY"]
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        raise RuntimeError(f"Missing environment variables: {', '.join(missing)}")
    return Config(*(os.environ[name] for name in names), os.environ.get("PNW_BOT_KEY", ""))

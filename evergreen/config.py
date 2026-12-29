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
    ai_api_url: str = ""  # optional, all three: friendly chat
    ai_api_key: str = ""
    ai_model: str = ""


def load_config() -> Config:
    """Read the settings, naming every missing one."""
    load_dotenv()
    names = ["DISCORD_TOKEN", "SUPABASE_URL", "SUPABASE_SERVICE_KEY", "ENCRYPTION_KEY"]
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        raise RuntimeError(f"Missing environment variables: {', '.join(missing)}")
    optional = ["PNW_BOT_KEY", "AI_API_URL", "AI_API_KEY", "AI_MODEL"]
    return Config(
        *(os.environ[name] for name in names), *(os.environ.get(name, "") for name in optional)
    )

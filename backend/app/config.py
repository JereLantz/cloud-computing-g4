"""Application settings, read from environment variables.

For local development the variables can be put in backend/.env
(see .env.example). On the server they come from the systemd EnvironmentFile.
"""

import os
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    database_url: str
    timezone: ZoneInfo
    cors_origins: list[str]
    api_keys: frozenset[str]  # empty = authentication disabled (local development only)
    log_level: str


def _split(value: str) -> list[str]:
    return [v.strip() for v in value.split(",") if v.strip()]


def _load() -> Settings:
    return Settings(
        database_url=os.getenv(
            "DATABASE_URL", "postgresql://companybrain:companybrain@localhost:5432/companybrain"
        ),
        timezone=ZoneInfo(os.getenv("APP_TIMEZONE", "Europe/Helsinki")),
        cors_origins=_split(os.getenv("CORS_ORIGINS", "")),
        api_keys=frozenset(_split(os.getenv("API_KEYS", ""))),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
    )


settings = _load()


def today() -> date:
    """Current date in the business timezone (Europe/Helsinki by default)."""
    return datetime.now(settings.timezone).date()

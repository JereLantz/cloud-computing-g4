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


def _load() -> Settings:
    origins = os.getenv("CORS_ORIGINS", "")
    return Settings(
        database_url=os.getenv(
            "DATABASE_URL", "postgresql://companybrain:companybrain@localhost:5432/companybrain"
        ),
        timezone=ZoneInfo(os.getenv("APP_TIMEZONE", "Europe/Helsinki")),
        cors_origins=[o.strip() for o in origins.split(",") if o.strip()],
    )


settings = _load()


def today() -> date:
    """Current date in the business timezone (Europe/Helsinki by default)."""
    return datetime.now(settings.timezone).date()

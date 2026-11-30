"""Runtime configuration loaded from the environment and an optional ``.env`` file."""

from __future__ import annotations

import logging

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings for the Telegram bot and the search API.

    ``TELEGRAM_BOT_TOKEN`` is required only when the bot process starts.
    The API process can run without it.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    TELEGRAM_BOT_TOKEN: str = ""
    API_BASE_URL: str = "http://127.0.0.1:8000"
    API_TIMEOUT_SECONDS: float = 60.0
    LOG_LEVEL: str = "INFO"
    HEADLESS: bool = True

    def require_telegram_token(self) -> str:
        """Return the bot token, or raise when it has not been configured."""
        token = self.TELEGRAM_BOT_TOKEN.strip()
        if not token:
            raise RuntimeError(
                "TELEGRAM_BOT_TOKEN is not set. Copy .env.example to .env and "
                "add a token from @BotFather."
            )
        return token


def configure_logging(level_name: str | None = None) -> None:
    """Configure root logging. ``LOG_LEVEL`` is used when no level is given."""
    name = (level_name or settings.LOG_LEVEL or "INFO").upper()
    level = getattr(logging, name, logging.INFO)
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=level,
    )


settings = Settings()

"""Tests for environment settings that do not need a real bot token."""

import pytest

from app.config import Settings


def test_blank_token_is_rejected() -> None:
    settings = Settings(TELEGRAM_BOT_TOKEN="   ")
    with pytest.raises(RuntimeError, match="TELEGRAM_BOT_TOKEN"):
        settings.require_telegram_token()


def test_token_is_returned_stripped() -> None:
    settings = Settings(TELEGRAM_BOT_TOKEN=" 123:abc ")
    assert settings.require_telegram_token() == "123:abc"

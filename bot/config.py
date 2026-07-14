"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


class ConfigurationError(ValueError):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    """Typed application settings for the trading bot."""

    api_key: str
    api_secret: str
    log_level: str = "INFO"
    log_file: Path = Path("logs/trading.log")
    trades_csv: Path = Path("history/trades.csv")
    testnet: bool = True


def load_settings(env_file: str | Path = ".env") -> Settings:
    """Load and validate settings from environment variables.

    Args:
        env_file: Path to the dotenv file.

    Returns:
        Validated Settings instance.

    Raises:
        ConfigurationError: If required credentials are missing.
    """
    load_dotenv(env_file)

    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()

    validate_credentials(api_key, api_secret)

    return Settings(
        api_key=api_key,
        api_secret=api_secret,
        log_level=log_level,
    )


def validate_credentials(api_key: str, api_secret: str) -> None:
    """Ensure Binance API credentials are present and non-empty.

    Args:
        api_key: Binance API key.
        api_secret: Binance API secret.

    Raises:
        ConfigurationError: If either credential is missing.
    """
    missing: list[str] = []
    if not api_key:
        missing.append("BINANCE_API_KEY")
    if not api_secret:
        missing.append("BINANCE_API_SECRET")

    if missing:
        joined = ", ".join(missing)
        raise ConfigurationError(
            f"Missing required environment variable(s): {joined}. "
            "Add them to your .env file."
        )

"""Binance Futures Testnet API client wrapper."""

from __future__ import annotations

from typing import Any, Callable, TypeVar

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

from bot.config import Settings
from bot.logging_config import get_logger

logger = get_logger("bot.client")

_client: Client | None = None
T = TypeVar("T")


def create_client(settings: Settings) -> Client:
    """Create and cache an authenticated Binance Futures Testnet client.

    Args:
        settings: Application settings containing API credentials.

    Returns:
        Configured python-binance Client instance.
    """
    global _client

    if _client is None:
        _client = Client(
            api_key=settings.api_key,
            api_secret=settings.api_secret,
            testnet=settings.testnet,
            ping=False,
        )
        logger.info("Binance Futures Testnet client initialized.")

    return _client


def get_client() -> Client:
    """Return the cached client, initializing is required via create_client first.

    Raises:
        RuntimeError: If the client has not been created yet.
    """
    if _client is None:
        raise RuntimeError("Client not initialized. Call create_client() first.")
    return _client


def ping() -> bool:
    """Verify connectivity to Binance Futures Testnet.

    Returns:
        True when the futures ping succeeds.

    Raises:
        BinanceAPIException: On API-level failures.
        BinanceRequestException: On network failures.
    """
    client = get_client()
    response = execute_api_call("futures_ping", client.futures_ping)
    return response is None or response == {}


def execute_api_call(name: str, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
    """Execute a Binance API call with request/response logging.

    Args:
        name: Descriptive API method name for logs.
        func: Callable that performs the API request.
        *args: Positional arguments for the callable.
        **kwargs: Keyword arguments for the callable.

    Returns:
        API response from the callable.

    Raises:
        BinanceAPIException: On API-level failures.
        BinanceRequestException: On network failures.
    """
    logger.info("API request: %s args=%s kwargs=%s", name, args, kwargs)
    try:
        response = func(*args, **kwargs)
    except BinanceAPIException as exc:
        logger.error(
            "API error: %s code=%s message=%s",
            name,
            exc.code,
            exc.message,
        )
        raise
    except BinanceRequestException as exc:
        logger.error("Request error: %s message=%s", name, exc.message)
        raise
    else:
        logger.info("API response: %s result=%s", name, response)
        return response

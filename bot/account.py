"""Account information and position management."""

from __future__ import annotations

from typing import Any

from binance.client import Client

from bot.client import execute_api_call

USDT_ASSET = "USDT"


def get_usdt_balance(client: Client) -> float:
    """Return the available USDT balance from the Futures wallet.

    Args:
        client: Authenticated Binance client.

    Returns:
        Available USDT balance as a float.
    """
    balances: list[dict[str, Any]] = execute_api_call(
        "futures_account_balance",
        client.futures_account_balance,
    )

    for entry in balances:
        if entry.get("asset") == USDT_ASSET:
            return float(entry.get("availableBalance", 0))

    return 0.0


def get_market_price(client: Client, symbol: str) -> float:
    """Return the latest market price for a symbol.

    Args:
        client: Authenticated Binance client.
        symbol: Normalized trading pair symbol.

    Returns:
        Current market price as a float.
    """
    ticker = execute_api_call(
        "futures_symbol_ticker",
        client.futures_symbol_ticker,
        symbol=symbol,
    )
    return float(ticker["price"])


def get_account_summary(client: Client, symbol: str) -> dict[str, float | str]:
    """Build a summary of balance and market price for display.

    Args:
        client: Authenticated Binance client.
        symbol: Normalized trading pair symbol.

    Returns:
        Dictionary with symbol, USDT balance, and market price.
    """
    return {
        "symbol": symbol,
        "usdt_balance": get_usdt_balance(client),
        "market_price": get_market_price(client, symbol),
    }

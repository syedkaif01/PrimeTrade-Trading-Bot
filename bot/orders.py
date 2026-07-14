"""Order execution and lifecycle management."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from binance.client import Client

from bot.client import execute_api_call
from bot.logging_config import get_logger

logger = get_logger("bot.orders")

TRADES_CSV_HEADERS = [
    "timestamp",
    "symbol",
    "side",
    "type",
    "quantity",
    "price",
    "order_id",
    "status",
]


def _ensure_trades_csv(path: Path) -> None:
    """Create the trades CSV file with headers if it does not exist."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=TRADES_CSV_HEADERS)
            writer.writeheader()
        logger.info("Created trade history file at %s", path)


def save_trade_to_history(order: dict[str, Any], trades_csv: Path) -> None:
    """Append a completed order record to the trades CSV file.

    Args:
        order: Order response dictionary from Binance.
        trades_csv: Path to the trades CSV file.
    """
    _ensure_trades_csv(trades_csv)

    row = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "symbol": order.get("symbol", ""),
        "side": order.get("side", ""),
        "type": order.get("type", ""),
        "quantity": order.get("origQty", order.get("executedQty", "")),
        "price": order.get("avgPrice", order.get("price", "")),
        "order_id": order.get("orderId", ""),
        "status": order.get("status", ""),
    }

    with trades_csv.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=TRADES_CSV_HEADERS)
        writer.writerow(row)

    logger.info("Trade saved to history: order_id=%s", row["order_id"])


def place_market_order(
    client: Client,
    symbol: str,
    side: str,
    quantity: float,
    trades_csv: Path,
) -> dict[str, Any]:
    """Place a market order on Binance Futures Testnet.

    Args:
        client: Authenticated Binance client.
        symbol: Normalized trading pair symbol.
        side: Order side (BUY/SELL).
        quantity: Order quantity.
        trades_csv: Path to persist trade history.

    Returns:
        Order response from Binance.
    """
    order = execute_api_call(
        "futures_create_order",
        client.futures_create_order,
        symbol=symbol,
        side=side,
        type="MARKET",
        quantity=quantity,
    )
    save_trade_to_history(order, trades_csv)
    return order


def place_limit_order(
    client: Client,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    trades_csv: Path,
) -> dict[str, Any]:
    """Place a limit order on Binance Futures Testnet.

    Args:
        client: Authenticated Binance client.
        symbol: Normalized trading pair symbol.
        side: Order side (BUY/SELL).
        quantity: Order quantity.
        price: Limit price.
        trades_csv: Path to persist trade history.

    Returns:
        Order response from Binance.
    """
    order = execute_api_call(
        "futures_create_order",
        client.futures_create_order,
        symbol=symbol,
        side=side,
        type="LIMIT",
        timeInForce="GTC",
        quantity=quantity,
        price=price,
    )
    save_trade_to_history(order, trades_csv)
    return order


def cancel_order(client: Client, symbol: str, order_id: int) -> dict[str, Any]:
    """Cancel an open order.

    Args:
        client: Authenticated Binance client.
        symbol: Normalized trading pair symbol.
        order_id: Binance order ID.

    Returns:
        Cancellation response from Binance.
    """
    return execute_api_call(
        "futures_cancel_order",
        client.futures_cancel_order,
        symbol=symbol,
        orderId=order_id,
    )


def get_order_status(client: Client, symbol: str, order_id: int) -> dict[str, Any]:
    """Fetch the status of an existing order.

    Args:
        client: Authenticated Binance client.
        symbol: Normalized trading pair symbol.
        order_id: Binance order ID.

    Returns:
        Order details from Binance.
    """
    return execute_api_call(
        "futures_get_order",
        client.futures_get_order,
        symbol=symbol,
        orderId=order_id,
    )

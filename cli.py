"""Command-line interface entry point for the PrimeTrade Trading Bot."""

from __future__ import annotations

from typing import Any

import typer
from binance.exceptions import BinanceAPIException, BinanceRequestException
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from bot import __version__
from bot.account import get_account_summary, get_market_price, get_usdt_balance
from bot.client import create_client, get_client, ping
from bot.config import ConfigurationError, Settings, load_settings
from bot.logging_config import setup_logging
from bot.orders import (
    cancel_order,
    get_order_status,
    place_limit_order,
    place_market_order,
)
from bot.validators import ValidationError, validate_order_params, validate_symbol

app = typer.Typer(
    help="PrimeTrade — Binance Futures Testnet Trading Bot",
    add_completion=False,
)
account_app = typer.Typer(help="Account queries.")
order_app = typer.Typer(help="Order management.")
console = Console()

_settings: Settings | None = None


def _get_settings() -> Settings:
    """Load settings once and reuse across commands."""
    global _settings
    if _settings is None:
        _settings = load_settings()
    return _settings


def _init_app() -> Settings:
    """Initialize logging, settings, and API client."""
    try:
        settings = _get_settings()
    except ConfigurationError as exc:
        _print_error(str(exc))
        raise typer.Exit(code=1) from None

    setup_logging(settings.log_level, settings.log_file)
    create_client(settings)
    ping()
    return settings


def _api_error_message(exc: Exception) -> str:
    """Extract a readable message from a Binance exception."""
    message = getattr(exc, "message", None)
    return str(message or exc)


def _print_error(message: str) -> None:
    """Display an error message."""
    console.print(f"[bold red]Error:[/bold red] {message}")


def _print_validation_errors(errors: list[str]) -> None:
    """Display collected validation errors."""
    for error in errors:
        _print_error(error)


def _build_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
    usdt_balance: float,
    market_price: float,
) -> Table:
    """Build a Rich table summarizing the order before confirmation."""
    table = Table(title="Order Summary", show_header=True, header_style="bold cyan")
    table.add_column("Field", style="bold")
    table.add_column("Value")

    table.add_row("Symbol", symbol)
    table.add_row("Side", side)
    table.add_row("Type", order_type)
    table.add_row("Quantity", str(quantity))
    table.add_row("Limit Price", str(price) if price is not None else "—")
    table.add_row("Market Price", f"{market_price:,.8f}")
    table.add_row("USDT Balance", f"{usdt_balance:,.4f}")
    return table


def _print_order_result(order: dict[str, Any]) -> None:
    """Display the result of a placed order."""
    table = Table(title="Order Result", show_header=True, header_style="bold green")
    table.add_column("Field", style="bold")
    table.add_column("Value")

    table.add_row("Order ID", str(order.get("orderId", "")))
    table.add_row("Symbol", str(order.get("symbol", "")))
    table.add_row("Side", str(order.get("side", "")))
    table.add_row("Type", str(order.get("type", "")))
    table.add_row("Status", str(order.get("status", "")))
    table.add_row("Quantity", str(order.get("origQty", "")))
    table.add_row("Price", str(order.get("avgPrice", order.get("price", ""))))

    console.print(table)


def _place_order_with_confirmation(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None = None,
) -> None:
    """Validate, preview, confirm, and place an order."""
    validation = validate_order_params(symbol, side, order_type, quantity, price)
    if not validation.is_valid:
        _print_validation_errors(validation.errors)
        raise typer.Exit(code=1)

    settings = _init_app()
    client = get_client()

    try:
        summary = get_account_summary(client, validation.symbol)
    except (BinanceAPIException, BinanceRequestException) as exc:
        _print_error(_api_error_message(exc))
        raise typer.Exit(code=1) from exc

    usdt_balance = float(summary["usdt_balance"])
    market_price = float(summary["market_price"])

    console.print(
        _build_order_summary(
            validation.symbol,
            validation.side,
            validation.order_type,
            validation.quantity,
            validation.price,
            usdt_balance,
            market_price,
        )
    )

    if not typer.confirm("Place this order?"):
        console.print("[yellow]Order cancelled by user.[/yellow]")
        raise typer.Exit()

    try:
        if validation.order_type == "MARKET":
            order = place_market_order(
                client,
                validation.symbol,
                validation.side,
                validation.quantity,
                settings.trades_csv,
            )
        else:
            order = place_limit_order(
                client,
                validation.symbol,
                validation.side,
                validation.quantity,
                validation.price,  # type: ignore[arg-type]
                settings.trades_csv,
            )
    except (BinanceAPIException, BinanceRequestException) as exc:
        _print_error(_api_error_message(exc))
        raise typer.Exit(code=1) from exc

    _print_order_result(order)
    console.print(
        Panel(
            f"Trade recorded to [bold]{settings.trades_csv}[/bold]",
            title="Success",
            border_style="green",
        )
    )


@app.callback()
def main() -> None:
    """PrimeTrade CLI — connect to Binance Futures Testnet."""


@app.command("version")
def show_version() -> None:
    """Show the application version."""
    console.print(f"PrimeTrade v{__version__}")


@account_app.command("balance")
def account_balance() -> None:
    """Display current USDT Futures wallet balance."""
    _init_app()
    client = get_client()

    try:
        balance = get_usdt_balance(client)
    except (BinanceAPIException, BinanceRequestException) as exc:
        _print_error(_api_error_message(exc))
        raise typer.Exit(code=1) from exc

    console.print(
        Panel(
            f"[bold green]{balance:,.4f} USDT[/bold green]",
            title="Futures Wallet Balance",
            border_style="cyan",
        )
    )


@account_app.command("price")
def account_price(
    symbol: str = typer.Argument(..., help="Trading pair symbol, e.g. BTCUSDT"),
) -> None:
    """Display the current market price for a symbol."""
    try:
        normalized_symbol = validate_symbol(symbol)
    except ValidationError as exc:
        _print_error(str(exc))
        raise typer.Exit(code=1) from exc

    _init_app()
    client = get_client()

    try:
        price = get_market_price(client, normalized_symbol)
    except (BinanceAPIException, BinanceRequestException) as exc:
        _print_error(_api_error_message(exc))
        raise typer.Exit(code=1) from exc

    console.print(
        Panel(
            f"[bold]{normalized_symbol}[/bold]  [green]{price:,.8f}[/green]",
            title="Market Price",
            border_style="cyan",
        )
    )


@order_app.command("market")
def order_market(
    symbol: str = typer.Argument(..., help="Trading pair symbol, e.g. BTCUSDT"),
    side: str = typer.Argument(..., help="Order side: BUY or SELL"),
    quantity: str = typer.Argument(..., help="Order quantity"),
) -> None:
    """Place a market order."""
    _place_order_with_confirmation(symbol, side, "MARKET", quantity)


@order_app.command("limit")
def order_limit(
    symbol: str = typer.Argument(..., help="Trading pair symbol, e.g. BTCUSDT"),
    side: str = typer.Argument(..., help="Order side: BUY or SELL"),
    quantity: str = typer.Argument(..., help="Order quantity"),
    price: str = typer.Argument(..., help="Limit price"),
) -> None:
    """Place a limit order."""
    _place_order_with_confirmation(symbol, side, "LIMIT", quantity, price)


@order_app.command("cancel")
def order_cancel(
    symbol: str = typer.Argument(..., help="Trading pair symbol, e.g. BTCUSDT"),
    order_id: int = typer.Argument(..., help="Binance order ID"),
) -> None:
    """Cancel an open order."""
    try:
        normalized_symbol = validate_symbol(symbol)
    except ValidationError as exc:
        _print_error(str(exc))
        raise typer.Exit(code=1) from exc

    _init_app()
    client = get_client()

    if not typer.confirm(f"Cancel order {order_id} for {normalized_symbol}?"):
        console.print("[yellow]Cancellation aborted.[/yellow]")
        raise typer.Exit()

    try:
        result = cancel_order(client, normalized_symbol, order_id)
    except (BinanceAPIException, BinanceRequestException) as exc:
        _print_error(_api_error_message(exc))
        raise typer.Exit(code=1) from exc

    _print_order_result(result)


@order_app.command("status")
def order_status(
    symbol: str = typer.Argument(..., help="Trading pair symbol, e.g. BTCUSDT"),
    order_id: int = typer.Argument(..., help="Binance order ID"),
) -> None:
    """Check the status of an order."""
    try:
        normalized_symbol = validate_symbol(symbol)
    except ValidationError as exc:
        _print_error(str(exc))
        raise typer.Exit(code=1) from exc

    _init_app()
    client = get_client()

    try:
        result = get_order_status(client, normalized_symbol, order_id)
    except (BinanceAPIException, BinanceRequestException) as exc:
        _print_error(_api_error_message(exc))
        raise typer.Exit(code=1) from exc

    _print_order_result(result)


app.add_typer(account_app, name="account")
app.add_typer(order_app, name="order")


if __name__ == "__main__":
    app()

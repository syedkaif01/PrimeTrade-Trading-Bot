"""Input validation for trading commands and parameters."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

VALID_SIDES = frozenset({"BUY", "SELL"})
VALID_ORDER_TYPES = frozenset({"MARKET", "LIMIT"})
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{2,20}$")


class ValidationError(ValueError):
    """Raised when one or more inputs fail validation."""


@dataclass
class ValidationResult:
    """Outcome of validating a set of order parameters."""

    symbol: str = ""
    side: str = ""
    order_type: str = ""
    quantity: float = 0.0
    price: float | None = None
    errors: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        """Return True when no validation errors were collected."""
        return not self.errors


def validate_symbol(symbol: str) -> str:
    """Validate and normalize a trading pair symbol.

    Args:
        symbol: Raw symbol input (e.g. ``btcusdt``).

    Returns:
        Uppercase symbol string.

    Raises:
        ValidationError: If the symbol format is invalid.
    """
    normalized = symbol.strip().upper()
    if not SYMBOL_PATTERN.match(normalized):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Expected format like BTCUSDT."
        )
    return normalized


def validate_side(side: str) -> str:
    """Validate order side.

    Args:
        side: Order side string.

    Returns:
        Normalized side (``BUY`` or ``SELL``).

    Raises:
        ValidationError: If side is not BUY or SELL.
    """
    normalized = side.strip().upper()
    if normalized not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return normalized


def validate_order_type(order_type: str) -> str:
    """Validate order type.

    Args:
        order_type: Order type string.

    Returns:
        Normalized order type (``MARKET`` or ``LIMIT``).

    Raises:
        ValidationError: If order type is unsupported.
    """
    normalized = order_type.strip().upper()
    if normalized not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return normalized


def validate_quantity(quantity: str | float | int) -> float:
    """Validate that quantity is a positive number.

    Args:
        quantity: Order quantity.

    Returns:
        Quantity as float.

    Raises:
        ValidationError: If quantity is not a positive number.
    """
    try:
        value = float(Decimal(str(quantity)))
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError(f"Invalid quantity '{quantity}'. Must be a number.") from exc

    if value <= 0:
        raise ValidationError(f"Quantity must be greater than zero, got {value}.")
    return value


def validate_price(price: str | float | int) -> float:
    """Validate that price is a positive number.

    Args:
        price: Limit order price.

    Returns:
        Price as float.

    Raises:
        ValidationError: If price is not a positive number.
    """
    try:
        value = float(Decimal(str(price)))
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError(f"Invalid price '{price}'. Must be a number.") from exc

    if value <= 0:
        raise ValidationError(f"Price must be greater than zero, got {value}.")
    return value


def validate_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float | int,
    price: str | float | int | None = None,
) -> ValidationResult:
    """Validate a complete set of order parameters.

    Args:
        symbol: Trading pair symbol.
        side: Order side (BUY/SELL).
        order_type: Order type (MARKET/LIMIT).
        quantity: Order quantity.
        price: Limit price (required for LIMIT orders).

    Returns:
        ValidationResult with normalized values or collected errors.
    """
    result = ValidationResult()

    try:
        result.symbol = validate_symbol(symbol)
    except ValidationError as exc:
        result.errors.append(str(exc))

    try:
        result.side = validate_side(side)
    except ValidationError as exc:
        result.errors.append(str(exc))

    try:
        result.order_type = validate_order_type(order_type)
    except ValidationError as exc:
        result.errors.append(str(exc))

    try:
        result.quantity = validate_quantity(quantity)
    except ValidationError as exc:
        result.errors.append(str(exc))

    if result.order_type == "LIMIT":
        if price is None:
            result.errors.append("Price is required for LIMIT orders.")
        else:
            try:
                result.price = validate_price(price)
            except ValidationError as exc:
                result.errors.append(str(exc))

    return result

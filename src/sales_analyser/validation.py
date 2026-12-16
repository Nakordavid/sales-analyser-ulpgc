"""Input record validation for Sales Analyser."""

from decimal import Decimal, InvalidOperation
import math
import re
from typing import Any

from sales_analyser.models import SaleRecord, ValidationError

_REQUIRED_FIELDS = ("product", "quantity", "unit_price")
# Label used by the writers for the grand-total row; an input product with the
# same name (case-insensitive) would make the output ambiguous.
RESERVED_PRODUCT_NAME = "TOTAL"
_INT_RE = re.compile(r"[+-]?\d+", re.ASCII)
_DECIMAL_RE = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", re.ASCII)


def _validate_product(value: Any, prefix: str) -> str:
    if not isinstance(value, str):
        raise ValidationError(
            f"{prefix}: invalid 'product' (expected string, got {type(value).__name__})."
        )
    trimmed = value.strip()
    if not trimmed:
        raise ValidationError(f"{prefix}: invalid 'product' (must be non-empty).")
    if trimmed.casefold() == RESERVED_PRODUCT_NAME.casefold():
        raise ValidationError(
            f"{prefix}: invalid 'product' ({trimmed!r}): "
            f"'{RESERVED_PRODUCT_NAME}' is reserved for the summary row."
        )
    return trimmed


def _validate_quantity(value: Any, prefix: str, allow_numeric_strings: bool) -> int:
    if isinstance(value, bool):
        raise ValidationError(
            f"{prefix}: invalid 'quantity' ({value!r}): booleans are not allowed."
        )

    if isinstance(value, int):
        qty = value
    elif isinstance(value, str) and allow_numeric_strings:
        text = value.strip()
        if not _INT_RE.fullmatch(text):
            raise ValidationError(
                f"{prefix}: invalid 'quantity' ({value!r}): must be a positive integer."
            )
        qty = int(text)
    else:
        raise ValidationError(
            f"{prefix}: invalid 'quantity' ({value!r}): must be a positive integer."
        )

    if qty <= 0:
        raise ValidationError(
            f"{prefix}: invalid 'quantity' ({qty}): must be greater than 0."
        )
    return qty


def _validate_unit_price(
    value: Any, prefix: str, allow_numeric_strings: bool
) -> Decimal:
    if isinstance(value, bool):
        raise ValidationError(
            f"{prefix}: invalid 'unit_price' ({value!r}): booleans are not allowed."
        )

    if isinstance(value, Decimal):
        price = value
    elif isinstance(value, int):
        price = Decimal(value)
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise ValidationError(
                f"{prefix}: invalid 'unit_price' ({value!r}): must be a finite number."
            )
        price = Decimal(str(value))
    elif isinstance(value, str) and allow_numeric_strings:
        text = value.strip()
        if not _DECIMAL_RE.fullmatch(text):
            raise ValidationError(
                f"{prefix}: invalid 'unit_price' ({value!r}): must be a non-negative decimal number."
            )
        try:
            price = Decimal(text)
        except InvalidOperation as exc:
            raise ValidationError(
                f"{prefix}: invalid 'unit_price' ({value!r}): must be a valid decimal number."
            ) from exc
    else:
        raise ValidationError(
            f"{prefix}: invalid 'unit_price' ({value!r}): must be a non-negative number."
        )

    if not price.is_finite():
        raise ValidationError(
            f"{prefix}: invalid 'unit_price' ({value!r}): must be a finite number."
        )
    if price < Decimal("0"):
        raise ValidationError(
            f"{prefix}: invalid 'unit_price' ({price}): must be greater than or equal to 0."
        )
    if price == 0:
        return Decimal("0")
    return price


def validate_record(
    raw: dict[str, Any],
    index: int,
    *,
    allow_numeric_strings: bool = True,
    location_label: str = "record",
) -> SaleRecord:
    """Validate and convert a raw record dictionary into a SaleRecord.

    Args:
        raw: Mapping containing at least 'product', 'quantity', and 'unit_price'.
        index: 1-based line or record number for error reporting.
        allow_numeric_strings: Whether numeric fields may be passed as strings (CSV mode).
        location_label: Label used in error messages (e.g. 'line' or 'record').
    """
    prefix = f"{location_label.capitalize()} {index}"
    if not isinstance(raw, dict):
        raise ValidationError(f"{prefix}: expected a mapping of sale fields.")

    missing = [field for field in _REQUIRED_FIELDS if field not in raw]
    if missing:
        raise ValidationError(
            f"{prefix}: missing required field(s): {', '.join(missing)}."
        )

    product = _validate_product(raw["product"], prefix)
    quantity = _validate_quantity(raw["quantity"], prefix, allow_numeric_strings)
    unit_price = _validate_unit_price(raw["unit_price"], prefix, allow_numeric_strings)

    return SaleRecord(product=product, quantity=quantity, unit_price=unit_price)

"""Domain data structures and exception hierarchy for Sales Analyser."""

from dataclasses import dataclass
from decimal import Decimal


class SalesAnalyserError(Exception):
    """Base exception for all domain, input, and CLI errors."""


class UnsupportedFormatError(SalesAnalyserError):
    """Raised when an input or output file format is not supported."""


class MalformedInputError(SalesAnalyserError):
    """Raised when an input file cannot be parsed or violates structural rules."""


class ValidationError(SalesAnalyserError):
    """Raised when a sale record fails field-level validation."""


@dataclass(frozen=True, slots=True)
class SaleRecord:
    """Validated single sale entry."""

    product: str
    quantity: int
    unit_price: Decimal


@dataclass(frozen=True, slots=True)
class ProductSummary:
    """Aggregated sales summary for a single product."""

    product: str
    total_quantity: int
    total_revenue: Decimal


@dataclass(frozen=True, slots=True)
class SalesReport:
    """Aggregated per-product summaries and overall grand totals."""

    products: list[ProductSummary]
    total_quantity: int
    total_revenue: Decimal

"""Sales aggregation logic using exact Decimal arithmetic."""

from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from sales_analyser.models import ProductSummary, SaleRecord, SalesReport

_TWO_DECIMAL_PLACES = Decimal("0.01")


def round_revenue(amount: Decimal) -> Decimal:
    """Round a monetary Decimal amount to 2 decimal places using ROUND_HALF_UP."""
    rounded = amount.quantize(_TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)
    return Decimal("0.00") if rounded == 0 else rounded


def _aggregate(records: list[SaleRecord]) -> tuple[list[ProductSummary], int, Decimal]:
    quantities: dict[str, int] = defaultdict(int)
    revenues: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    overall_quantity = 0
    overall_revenue = Decimal("0")

    for record in records:
        line_revenue = record.quantity * record.unit_price
        quantities[record.product] += record.quantity
        revenues[record.product] += line_revenue
        overall_quantity += record.quantity
        overall_revenue += line_revenue

    summaries = [
        ProductSummary(
            product=product,
            total_quantity=quantities[product],
            total_revenue=round_revenue(revenues[product]),
        )
        for product in sorted(quantities)
    ]
    return summaries, overall_quantity, round_revenue(overall_revenue)


def aggregate_sales(records: list[SaleRecord]) -> list[ProductSummary]:
    """Group validated sales by product, sum quantities/revenue, and sort alphabetically."""
    summaries, _, _ = _aggregate(records)
    return summaries


def summarize_sales(records: list[SaleRecord]) -> SalesReport:
    """Aggregate sales by product and compute grand totals across all valid records."""
    summaries, total_quantity, total_revenue = _aggregate(records)
    return SalesReport(
        products=summaries,
        total_quantity=total_quantity,
        total_revenue=total_revenue,
    )

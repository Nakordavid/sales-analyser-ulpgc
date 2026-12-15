"""Sales aggregation logic using exact Decimal arithmetic."""

from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from sales_analyser.models import ProductSummary, SaleRecord

_TWO_DECIMAL_PLACES = Decimal("0.01")


def aggregate_sales(records: list[SaleRecord]) -> list[ProductSummary]:
    """Group validated sales by product, sum quantities/revenue, and sort alphabetically."""
    quantities: dict[str, int] = defaultdict(int)
    revenues: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))

    for record in records:
        quantities[record.product] += record.quantity
        revenues[record.product] += record.quantity * record.unit_price

    summaries: list[ProductSummary] = []
    for product in sorted(quantities):
        rounded_revenue = revenues[product].quantize(
            _TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP
        )
        if rounded_revenue == 0:
            rounded_revenue = Decimal("0.00")
        summaries.append(
            ProductSummary(
                product=product,
                total_quantity=quantities[product],
                total_revenue=rounded_revenue,
            )
        )
    return summaries

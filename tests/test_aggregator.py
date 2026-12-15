"""Unit tests for sales_analyser.aggregator."""

from decimal import Decimal

from sales_analyser.aggregator import aggregate_sales
from sales_analyser.models import ProductSummary, SaleRecord


def test_aggregate_sales_groups_sorts_and_rounds_half_up() -> None:
    records = [
        SaleRecord(product="Mouse", quantity=3, unit_price=Decimal("20.00")),
        SaleRecord(product="Keyboard", quantity=2, unit_price=Decimal("45.00")),
        SaleRecord(product="Keyboard", quantity=1, unit_price=Decimal("45.00")),
    ]
    result = aggregate_sales(records)
    assert result == [
        ProductSummary(
            product="Keyboard",
            total_quantity=3,
            total_revenue=Decimal("135.00"),
        ),
        ProductSummary(
            product="Mouse",
            total_quantity=3,
            total_revenue=Decimal("60.00"),
        ),
    ]


def test_aggregate_sales_rounds_after_summing_and_uses_round_half_up() -> None:
    records = [
        # 1.005 + 1.005 = 2.010 -> 2.01 (not 1.01 + 1.01 = 2.02)
        SaleRecord(product="Alpha", quantity=1, unit_price=Decimal("1.005")),
        SaleRecord(product="Alpha", quantity=1, unit_price=Decimal("1.005")),
        # 0.025 -> ROUND_HALF_UP => 0.03 (not round-half-to-even 0.02)
        SaleRecord(product="Beta", quantity=1, unit_price=Decimal("0.025")),
    ]
    result = aggregate_sales(records)
    assert result == [
        ProductSummary(
            product="Alpha",
            total_quantity=2,
            total_revenue=Decimal("2.01"),
        ),
        ProductSummary(
            product="Beta",
            total_quantity=1,
            total_revenue=Decimal("0.03"),
        ),
    ]


def test_aggregate_sales_preserves_case_sensitivity() -> None:
    records = [
        SaleRecord(product="laptop", quantity=1, unit_price=Decimal("500.00")),
        SaleRecord(product="Laptop", quantity=2, unit_price=Decimal("1000.00")),
    ]
    result = aggregate_sales(records)
    assert [item.product for item in result] == ["Laptop", "laptop"]
    assert result[0].total_revenue == Decimal("2000.00")
    assert result[1].total_revenue == Decimal("500.00")

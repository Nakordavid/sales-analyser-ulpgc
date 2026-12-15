"""Unit tests for sales_analyser.aggregator."""

from decimal import Decimal

from sales_analyser.aggregator import aggregate_sales, summarize_sales
from sales_analyser.models import ProductSummary, SaleRecord, SalesReport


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


def test_summarize_sales_computes_grand_total_across_all_valid_records() -> None:
    records = [
        SaleRecord(product="Mouse", quantity=3, unit_price=Decimal("20.00")),
        SaleRecord(product="Keyboard", quantity=2, unit_price=Decimal("45.00")),
        SaleRecord(product="Keyboard", quantity=1, unit_price=Decimal("45.00")),
    ]
    report = summarize_sales(records)
    assert report == SalesReport(
        products=[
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
        ],
        total_quantity=6,
        total_revenue=Decimal("195.00"),
    )


def test_summarize_sales_rounds_grand_total_once_across_all_records() -> None:
    records = [
        # Each product rounds down to 0.00, but combined exact sum is 0.008 -> 0.01
        SaleRecord(product="Alpha", quantity=1, unit_price=Decimal("0.004")),
        SaleRecord(product="Beta", quantity=1, unit_price=Decimal("0.004")),
    ]
    report = summarize_sales(records)
    assert report.products == [
        ProductSummary(product="Alpha", total_quantity=1, total_revenue=Decimal("0.00")),
        ProductSummary(product="Beta", total_quantity=1, total_revenue=Decimal("0.00")),
    ]
    assert report.total_quantity == 2
    assert report.total_revenue == Decimal("0.01")


def test_summarize_sales_handles_empty_records() -> None:
    report = summarize_sales([])
    assert report == SalesReport(
        products=[],
        total_quantity=0,
        total_revenue=Decimal("0.00"),
    )

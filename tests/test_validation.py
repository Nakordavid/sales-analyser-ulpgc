"""Unit tests for sales_analyser.validation."""

from decimal import Decimal
import pytest

from sales_analyser.models import SaleRecord, ValidationError
from sales_analyser.validation import validate_record


def test_validate_record_accepts_valid_csv_strings_and_extra_keys() -> None:
    record = validate_record(
        {
            "product": "  Laptop Pro  ",
            "quantity": " 2 ",
            "unit_price": " 999.505 ",
            "notes": "ignored",
        },
        index=2,
        location_label="line",
    )
    assert record == SaleRecord(
        product="Laptop Pro",
        quantity=2,
        unit_price=Decimal("999.505"),
    )


def test_validate_record_accepts_zero_unit_price_and_native_types() -> None:
    record = validate_record(
        {"product": "Promo Sticker", "quantity": 5, "unit_price": 0},
        index=1,
        allow_numeric_strings=False,
    )
    assert record == SaleRecord(
        product="Promo Sticker",
        quantity=5,
        unit_price=Decimal("0"),
    )


def test_validate_record_normalizes_negative_zero_price() -> None:
    record = validate_record(
        {"product": "Freebie", "quantity": 1, "unit_price": -0.0},
        index=1,
        allow_numeric_strings=False,
    )
    assert str(record.unit_price) == "0"


@pytest.mark.parametrize("bad_product", ["", "   ", "\t\n", None, 123, True])
def test_validate_record_rejects_invalid_product(bad_product: object) -> None:
    with pytest.raises(ValidationError, match=r"Record 4:.*product"):
        validate_record(
            {"product": bad_product, "quantity": 1, "unit_price": 10},
            index=4,
        )


@pytest.mark.parametrize(
    "bad_qty",
    [0, -3, True, False, 2.5, 2.0, "0", "-2", "2.5", "2.0", "1e2", "1_000", "abc", ""],
)
def test_validate_record_rejects_invalid_quantity(bad_qty: object) -> None:
    with pytest.raises(ValidationError, match=r"Line 3:.*quantity"):
        validate_record(
            {"product": "Mouse", "quantity": bad_qty, "unit_price": 20},
            index=3,
            location_label="line",
        )


def test_validate_record_rejects_string_numbers_when_disallowed() -> None:
    with pytest.raises(ValidationError, match=r"Record 1:.*quantity"):
        validate_record(
            {"product": "Mouse", "quantity": "2", "unit_price": 20},
            index=1,
            allow_numeric_strings=False,
        )
    with pytest.raises(ValidationError, match=r"Record 1:.*unit_price"):
        validate_record(
            {"product": "Mouse", "quantity": 2, "unit_price": "20.00"},
            index=1,
            allow_numeric_strings=False,
        )


@pytest.mark.parametrize(
    "bad_price",
    [
        -0.01,
        -10,
        True,
        False,
        float("nan"),
        float("inf"),
        float("-inf"),
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
        "-10.00",
        "NaN",
        "Infinity",
        "-Infinity",
        "free",
        "1e2",
        "1_000",
        "",
        ".",
    ],
)
def test_validate_record_rejects_invalid_unit_price(bad_price: object) -> None:
    with pytest.raises(ValidationError, match=r"Record 2:.*unit_price"):
        validate_record(
            {"product": "Cable", "quantity": 1, "unit_price": bad_price},
            index=2,
        )


def test_validate_record_rejects_missing_fields() -> None:
    with pytest.raises(ValidationError, match=r"Line 5: missing required field\(s\): unit_price"):
        validate_record(
            {"product": "Desk", "quantity": 1},
            index=5,
            location_label="line",
        )


@pytest.mark.parametrize("reserved", ["TOTAL", "total", "  Total  "])
def test_validate_record_rejects_reserved_summary_label(reserved: str) -> None:
    with pytest.raises(ValidationError, match=r"Line 2:.*product.*reserved"):
        validate_record(
            {"product": reserved, "quantity": 1, "unit_price": "5.00"},
            index=2,
            location_label="line",
        )


def test_validate_record_accepts_names_that_only_contain_total() -> None:
    record = validate_record({"product": "Total Care Kit", "quantity": 1, "unit_price": 3}, index=1)
    assert record.product == "Total Care Kit"

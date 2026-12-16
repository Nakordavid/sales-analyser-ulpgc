"""Unit tests for sales_analyser.io_handlers."""

from decimal import Decimal
import json
from pathlib import Path
import pytest

from sales_analyser.io_handlers import (
    CsvSaleReader,
    CsvSummaryWriter,
    JsonSaleReader,
    JsonSummaryWriter,
    get_reader,
    get_writer,
)
from sales_analyser.models import (
    MalformedInputError,
    ProductSummary,
    SaleRecord,
    SalesReport,
    UnsupportedFormatError,
    ValidationError,
)


def test_get_reader_and_writer_case_insensitive_and_format_override(tmp_path: Path) -> None:
    assert isinstance(get_reader(tmp_path / "SALES.CSV"), CsvSaleReader)
    assert isinstance(get_reader(tmp_path / "sales.Json"), JsonSaleReader)
    assert isinstance(get_writer(tmp_path / "out.CSV"), CsvSummaryWriter)
    assert isinstance(get_writer(tmp_path / "out.txt", fmt="JSON"), JsonSummaryWriter)

    with pytest.raises(UnsupportedFormatError, match=r"\.xml"):
        get_reader(tmp_path / "data.xml")

    with pytest.raises(UnsupportedFormatError, match=r"yaml"):
        get_writer(tmp_path / "out.json", fmt="yaml")


def test_csv_reader_supports_reordered_extra_columns_bom_and_quotes(tmp_path: Path) -> None:
    csv_path = tmp_path / "sales.csv"
    csv_path.write_bytes(
        (
            "\ufeffunit_price,notes,product,quantity\n"
            '25.50,online,"USB, Cable",2\n'
            "10.00,store,Mouse,3\n"
        ).encode("utf-8")
    )
    records = CsvSaleReader().read(csv_path)
    assert records == [
        SaleRecord(product="USB, Cable", quantity=2, unit_price=Decimal("25.50")),
        SaleRecord(product="Mouse", quantity=3, unit_price=Decimal("10.00")),
    ]


@pytest.mark.parametrize(
    ("content", "pattern"),
    [
        ("", r"empty"),
        ("product,quantity,unit_price\n", r"no sales records"),
        ("product,quantity\nMouse,1\n", r"missing required header"),
        ("product,quantity,unit_price,quantity\nMouse,1,10,1\n", r"duplicate header"),
        ("product,quantity,unit_price\n\nMouse,1,10\n", r"Line 2: blank row"),
        ("product,quantity,unit_price\nMouse,1\n", r"Line 2: inconsistent column count"),
    ],
)
def test_csv_reader_rejects_malformed_structures(
    tmp_path: Path, content: str, pattern: str
) -> None:
    csv_path = tmp_path / "bad.csv"
    csv_path.write_text(content, encoding="utf-8")
    with pytest.raises(MalformedInputError, match=pattern):
        CsvSaleReader().read(csv_path)


def test_csv_reader_reports_1_based_line_number_on_invalid_row(tmp_path: Path) -> None:
    csv_path = tmp_path / "bad_row.csv"
    csv_path.write_text(
        "product,quantity,unit_price\nKeyboard,2,45.00\nMouse,-2,20.00\n",
        encoding="utf-8",
    )
    with pytest.raises(ValidationError, match=r"Line 3:.*quantity"):
        CsvSaleReader().read(csv_path)


def test_json_reader_parses_valid_data_and_ignores_extra_keys(tmp_path: Path) -> None:
    json_path = tmp_path / "sales.json"
    json_path.write_text(
        json.dumps(
            [
                {"product": "Café", "quantity": 2, "unit_price": 3.25, "store": "A"},
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    records = JsonSaleReader().read(json_path)
    assert records == [
        SaleRecord(product="Café", quantity=2, unit_price=Decimal("3.25"))
    ]


@pytest.mark.parametrize(
    ("raw_text", "exc_type", "pattern"),
    [
        ("{bad json", MalformedInputError, r"Malformed JSON"),
        ('{"product": "A", "quantity": 1, "unit_price": 5}', MalformedInputError, r"root value must be a JSON array"),
        ("[]", MalformedInputError, r"no sales records"),
        ("[123]", MalformedInputError, r"Record 1: expected a JSON object"),
        ('[{"product": "A", "quantity": 1, "unit_price": NaN}]', MalformedInputError, r"NaN"),
        ('[{"product": "A", "quantity": 1, "unit_price": Infinity}]', MalformedInputError, r"Infinity"),
        ('[{"product": "A", "quantity": true, "unit_price": 5}]', ValidationError, r"Record 1:.*quantity"),
        ('[{"product": "A", "quantity": "2", "unit_price": 5}]', ValidationError, r"Record 1:.*quantity"),
    ],
)
def test_json_reader_rejects_malformed_and_invalid_inputs(
    tmp_path: Path, raw_text: str, exc_type: type[Exception], pattern: str
) -> None:
    json_path = tmp_path / "bad.json"
    json_path.write_text(raw_text, encoding="utf-8")
    with pytest.raises(exc_type, match=pattern):
        JsonSaleReader().read(json_path)


def test_writers_create_parent_dirs_overwrite_and_format_cleanly(tmp_path: Path) -> None:
    summaries = SalesReport(
        products=[
            ProductSummary(product="Café", total_quantity=3, total_revenue=Decimal("135.00")),
            ProductSummary(product="Mouse", total_quantity=3, total_revenue=Decimal("60.00")),
        ],
        total_quantity=6,
        total_revenue=Decimal("195.00"),
    )

    csv_out = tmp_path / "nested" / "dir" / "summary.csv"
    CsvSummaryWriter().write(summaries, csv_out)
    assert csv_out.read_bytes() == (
        "product,total_quantity,total_revenue\n"
        "Café,3,135.00\n"
        "Mouse,3,60.00\n"
        "TOTAL,6,195.00\n"
    ).encode("utf-8")

    json_out = tmp_path / "nested" / "dir" / "summary.json"
    json_out.write_text("stale content", encoding="utf-8")
    JsonSummaryWriter().write(summaries, json_out)
    text = json_out.read_text(encoding="utf-8")
    assert "Café" in text
    assert json.loads(text) == [
        {"product": "Café", "total_quantity": 3, "total_revenue": 135.0},
        {"product": "Mouse", "total_quantity": 3, "total_revenue": 60.0},
        {"product": "TOTAL", "total_quantity": 6, "total_revenue": 195.0},
    ]


def test_writers_use_sales_report_grand_total_directly(tmp_path: Path) -> None:
    report = SalesReport(
        products=[
            ProductSummary(product="Alpha", total_quantity=1, total_revenue=Decimal("0.00")),
            ProductSummary(product="Beta", total_quantity=1, total_revenue=Decimal("0.00")),
        ],
        total_quantity=2,
        total_revenue=Decimal("0.01"),
    )

    csv_out = tmp_path / "report.csv"
    CsvSummaryWriter().write(report, csv_out)
    assert csv_out.read_bytes() == (
        "product,total_quantity,total_revenue\n"
        "Alpha,1,0.00\n"
        "Beta,1,0.00\n"
        "TOTAL,2,0.01\n"
    ).encode("utf-8")

    json_out = tmp_path / "report.json"
    JsonSummaryWriter().write(report, json_out)
    assert json.loads(json_out.read_text(encoding="utf-8")) == [
        {"product": "Alpha", "total_quantity": 1, "total_revenue": 0.0},
        {"product": "Beta", "total_quantity": 1, "total_revenue": 0.0},
        {"product": "TOTAL", "total_quantity": 2, "total_revenue": 0.01},
    ]


@pytest.mark.parametrize("writer_cls", [CsvSummaryWriter, JsonSummaryWriter])
def test_writers_reject_plain_lists_so_grand_total_has_one_source(
    tmp_path: Path, writer_cls: type
) -> None:
    products = [ProductSummary(product="A", total_quantity=1, total_revenue=Decimal("0.01"))]
    with pytest.raises(TypeError, match="SalesReport"):
        writer_cls().write(products, tmp_path / "out.csv")
    assert not (tmp_path / "out.csv").exists()


def test_grand_total_is_rounded_once_not_summed_from_rounded_rows(tmp_path: Path) -> None:
    from sales_analyser.aggregator import summarize_sales
    from sales_analyser.models import SaleRecord

    records = [
        SaleRecord("A", 1, Decimal("0.005")),
        SaleRecord("B", 1, Decimal("0.005")),
    ]
    out = tmp_path / "summary.csv"
    CsvSummaryWriter().write(summarize_sales(records), out)
    assert out.read_text(encoding="utf-8").splitlines()[-1] == "TOTAL,2,0.01"

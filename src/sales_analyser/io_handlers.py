"""Format-specific readers, writers, and factories for Sales Analyser."""

import csv
from decimal import Decimal
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Protocol, Sequence

from sales_analyser.aggregator import round_revenue
from sales_analyser.models import (
    MalformedInputError,
    ProductSummary,
    SaleRecord,
    SalesReport,
    UnsupportedFormatError,
)
from sales_analyser.validation import RESERVED_PRODUCT_NAME, validate_record

_REQUIRED_CSV_HEADERS = ("product", "quantity", "unit_price")
_TOTAL_ROW_LABEL = RESERVED_PRODUCT_NAME


class SaleReader(Protocol):
    """Strategy interface for reading raw sales records from disk."""

    def read(self, path: Path) -> list[SaleRecord]:
        """Read and validate all sales records from the given file path."""


class SummaryWriter(Protocol):
    """Strategy interface for writing aggregated product summaries to disk."""

    def write(
        self, summaries: Sequence[ProductSummary] | SalesReport, path: Path
    ) -> None:
        """Serialize product summaries and grand total to the given file path."""


def _ensure_readable_file(path: Path) -> None:
    if not path.exists():
        raise MalformedInputError(f"Input file not found: '{path}'.")
    if path.is_dir():
        raise MalformedInputError(f"Input path is a directory, not a file: '{path}'.")


def _reject_json_constant(value: str) -> Any:
    raise MalformedInputError(
        f"Invalid JSON numeric constant '{value}': NaN and Infinity are not allowed."
    )


def _atomic_write_text(path: Path, write_fn: Any) -> None:
    """Write via a sibling temp file and atomic replace to avoid partial outputs."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            write_fn(handle)
        os.replace(tmp_path, path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


class CsvSaleReader:
    """Reads and strictly validates CSV sales logs."""

    def read(self, path: Path) -> list[SaleRecord]:
        _ensure_readable_file(path)
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.reader(handle)
                try:
                    raw_headers = next(reader)
                except StopIteration as exc:
                    raise MalformedInputError(f"CSV file '{path}' is empty.") from exc

                if not raw_headers or all(col == "" for col in raw_headers):
                    raise MalformedInputError(
                        f"Line 1: CSV file '{path}' has an empty header row."
                    )
                if len(raw_headers) != len(set(raw_headers)):
                    raise MalformedInputError(
                        f"Line 1: CSV file '{path}' contains duplicate header columns."
                    )

                missing_headers = [
                    col for col in _REQUIRED_CSV_HEADERS if col not in raw_headers
                ]
                if missing_headers:
                    raise MalformedInputError(
                        f"Line 1: CSV file '{path}' is missing required header(s): "
                        f"{', '.join(missing_headers)}."
                    )

                records: list[SaleRecord] = []
                while True:
                    start_line = reader.line_num + 1
                    try:
                        row = next(reader)
                    except StopIteration:
                        break
                    if len(row) == 0:
                        raise MalformedInputError(
                            f"Line {start_line}: blank row is not allowed in CSV."
                        )
                    if len(row) != len(raw_headers):
                        raise MalformedInputError(
                            f"Line {start_line}: inconsistent column count "
                            f"(expected {len(raw_headers)}, got {len(row)})."
                        )
                    raw_record = dict(zip(raw_headers, row))
                    records.append(
                        validate_record(
                            raw_record,
                            start_line,
                            allow_numeric_strings=True,
                            location_label="line",
                        )
                    )

                if not records:
                    raise MalformedInputError(
                        f"CSV file '{path}' contains no sales records."
                    )
                return records
        except UnicodeDecodeError as exc:
            raise MalformedInputError(
                f"CSV file '{path}' is not valid UTF-8: {exc}."
            ) from exc
        except csv.Error as exc:
            raise MalformedInputError(f"Malformed CSV in '{path}': {exc}.") from exc


class JsonSaleReader:
    """Reads and strictly validates JSON sales logs."""

    def read(self, path: Path) -> list[SaleRecord]:
        _ensure_readable_file(path)
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise MalformedInputError(
                f"JSON file '{path}' is not valid UTF-8: {exc}."
            ) from exc

        try:
            data = json.loads(
                content,
                parse_float=Decimal,
                parse_constant=_reject_json_constant,
            )
        except json.JSONDecodeError as exc:
            raise MalformedInputError(f"Malformed JSON in '{path}': {exc}.") from exc

        if not isinstance(data, list):
            raise MalformedInputError(
                f"Malformed JSON in '{path}': root value must be a JSON array."
            )
        if not data:
            raise MalformedInputError(f"JSON file '{path}' contains no sales records.")

        records: list[SaleRecord] = []
        for index, item in enumerate(data, start=1):
            if not isinstance(item, dict):
                raise MalformedInputError(
                    f"Record {index}: expected a JSON object, got {type(item).__name__}."
                )
            records.append(
                validate_record(
                    item,
                    index,
                    allow_numeric_strings=False,
                    location_label="record",
                )
            )
        return records


def _build_output_rows(
    summaries: Sequence[ProductSummary] | SalesReport,
) -> list[ProductSummary]:
    """Return product rows followed by the overall TOTAL summary row."""
    if isinstance(summaries, SalesReport):
        products = list(summaries.products)
        total_quantity = summaries.total_quantity
        total_revenue = summaries.total_revenue
    else:
        products = list(summaries)
        total_quantity = sum(item.total_quantity for item in products)
        total_revenue = round_revenue(
            sum((item.total_revenue for item in products), Decimal("0"))
        )

    return [
        *products,
        ProductSummary(
            product=_TOTAL_ROW_LABEL,
            total_quantity=total_quantity,
            total_revenue=total_revenue,
        ),
    ]


class CsvSummaryWriter:
    """Writes aggregated product summaries in CSV format."""

    def write(
        self, summaries: Sequence[ProductSummary] | SalesReport, path: Path
    ) -> None:
        rows = _build_output_rows(summaries)

        def _write(handle: Any) -> None:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["product", "total_quantity", "total_revenue"])
            for summary in rows:
                writer.writerow(
                    [
                        summary.product,
                        summary.total_quantity,
                        f"{summary.total_revenue:.2f}",
                    ]
                )

        _atomic_write_text(path, _write)


class JsonSummaryWriter:
    """Writes aggregated product summaries in JSON format."""

    def write(
        self, summaries: Sequence[ProductSummary] | SalesReport, path: Path
    ) -> None:
        rows = _build_output_rows(summaries)
        payload = [
            {
                "product": summary.product,
                "total_quantity": summary.total_quantity,
                "total_revenue": float(summary.total_revenue),
            }
            for summary in rows
        ]

        def _write(handle: Any) -> None:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
            handle.write("\n")

        _atomic_write_text(path, _write)


_READERS: dict[str, type[SaleReader]] = {
    ".csv": CsvSaleReader,
    ".json": JsonSaleReader,
}

_WRITERS: dict[str, type[SummaryWriter]] = {
    "csv": CsvSummaryWriter,
    "json": JsonSummaryWriter,
}


def get_reader(path: Path) -> SaleReader:
    """Return the appropriate SaleReader based on the input file extension."""
    ext = path.suffix.lower()
    reader_cls = _READERS.get(ext)
    if reader_cls is None:
        display_ext = path.suffix or "<none>"
        raise UnsupportedFormatError(
            f"Unsupported input format '{display_ext}' (supported: .csv, .json)."
        )
    return reader_cls()


def get_writer(path: Path, fmt: str | None = None) -> SummaryWriter:
    """Return the appropriate SummaryWriter from --format or output file extension."""
    if fmt is not None:
        normalized = fmt.strip().lower()
        writer_cls = _WRITERS.get(normalized)
        if writer_cls is None:
            raise UnsupportedFormatError(
                f"Unsupported output format '{fmt}' (supported: csv, json)."
            )
        return writer_cls()

    ext = path.suffix.lower().lstrip(".")
    writer_cls = _WRITERS.get(ext)
    if writer_cls is None:
        display_ext = path.suffix or "<none>"
        raise UnsupportedFormatError(
            f"Unsupported output format '{display_ext}' (supported: .csv, .json)."
        )
    return writer_cls()

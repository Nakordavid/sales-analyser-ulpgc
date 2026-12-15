"""Sales Analyser package for validating and aggregating sales records."""

from sales_analyser.aggregator import aggregate_sales
from sales_analyser.io_handlers import (
    CsvSaleReader,
    CsvSummaryWriter,
    JsonSaleReader,
    JsonSummaryWriter,
    SaleReader,
    SummaryWriter,
    get_reader,
    get_writer,
)
from sales_analyser.models import (
    MalformedInputError,
    ProductSummary,
    SaleRecord,
    SalesAnalyserError,
    UnsupportedFormatError,
    ValidationError,
)
from sales_analyser.validation import validate_record

__all__ = [
    "CsvSaleReader",
    "CsvSummaryWriter",
    "JsonSaleReader",
    "JsonSummaryWriter",
    "MalformedInputError",
    "ProductSummary",
    "SaleReader",
    "SaleRecord",
    "SalesAnalyserError",
    "SummaryWriter",
    "UnsupportedFormatError",
    "ValidationError",
    "aggregate_sales",
    "get_reader",
    "get_writer",
    "validate_record",
]

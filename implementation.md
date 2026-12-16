# Implementation Plan: Sales Analyser

## 1. Architecture & Responsibilities
The application follows a clean separation of concerns divided into four small modules inside `src/sales_analyser/`:

1. **`models.py` (Domain Data Structures & Exceptions):**
   - `SaleRecord`: Immutable dataclass (`product: str`, `quantity: int`, `unit_price: Decimal`).
   - `ProductSummary`: Immutable dataclass (`product: str`, `total_quantity: int`, `total_revenue: Decimal`).
   - `SalesReport`: Immutable dataclass (`products: list[ProductSummary]`, `total_quantity: int`, `total_revenue: Decimal`).
   - `SalesAnalyserError`: Domain exception hierarchy (`UnsupportedFormatError`, `MalformedInputError`, `ValidationError`) carrying clear user-facing error messages.
2. **`validation.py` (Input Record Validation):**
   - `validate_record(raw: dict, index: int, *, allow_numeric_strings: bool = True) -> SaleRecord`: Converts and validates raw dictionary fields into a `SaleRecord` (ignoring extra keys, rejecting booleans, floats in `quantity`, non-finite values, and scientific notation in string numbers, and using 1-based line/record `index` in `ValidationError` messages).
3. **`io_handlers.py` (Format Readers & Writers):**
   - `SaleReader` (Protocol/ABC) with `CsvSaleReader` (`utf-8-sig`, validates headers, rejects duplicate headers, blank lines, and inconsistent column counts, tracks 1-based line numbers) and `JsonSaleReader` (`utf-8`, `parse_float=Decimal`, `parse_constant` rejecting `NaN`/`Infinity`/`-Infinity`, 1-based record numbers, strict JSON field types).
   - `SummaryWriter` (Protocol/ABC) with `CsvSummaryWriter` (`utf-8`, `lineterminator="\n"`, 2-decimal `total_revenue`, trailing `TOTAL` row) and `JsonSummaryWriter` (`utf-8`, `indent=2`, `ensure_ascii=False`, `float` `total_revenue`, trailing `"TOTAL"` object), both creating missing parent directories and overwriting existing output files. Since v0.2.1 both writers accept only a `SalesReport`, so the grand total is calculated in one place (`summarize_sales`) instead of being recomputed by the writers.
   - Factory functions `get_reader(path: Path)` and `get_writer(path: Path, fmt: str | None)` to resolve handlers by case-insensitive extension/flag.
4. **`aggregator.py` (Business Logic):**
   - `aggregate_sales(records: list[SaleRecord]) -> list[ProductSummary]`: Groups records by case-sensitive trimmed `product`, sums quantities and exact `Decimal` revenues, rounds final per-product total to 2 decimal places (`ROUND_HALF_UP`), and sorts alphabetically (`sorted()`) by `product`.
   - `summarize_sales(records: list[SaleRecord]) -> SalesReport`: Computes `aggregate_sales(records)` along with overall `total_quantity` and `total_revenue` across all valid records rounded once to 2 decimal places (`ROUND_HALF_UP`).
5. **`cli.py` & `__main__.py` (CLI Entrypoint):**
   - Parses `--input`, `--output`, and optional `--format` using an `argparse.ArgumentParser` subclass that maps argument errors to exit code `1`, orchestrates read -> aggregate -> write, prints status to `stdout`, catches `SalesAnalyserError` / `OSError` to print to `stderr`, and returns exit code `0` or `1`.

## 2. Course Principles: SOLID & Design Patterns Justification

### SOLID Principles Applied
- **Single Responsibility Principle (SRP):** File parsing (`io_handlers.py`), business validation (`validation.py`), aggregation math (`aggregator.py`), and CLI argument/exit handling (`cli.py`) are isolated so changes in CSV/JSON syntax do not affect revenue calculation rules.
- **Open/Closed Principle (OCP):** Adding a new format (e.g., TSV or YAML) requires adding a new `SaleReader`/`SummaryWriter` class and registering it in the factory without modifying `aggregator.py` or `cli.py`.
- **Dependency Inversion Principle (DIP):** The CLI orchestration depends on the abstract `SaleReader` and `SummaryWriter` interfaces rather than concrete CSV/JSON parsing details.

### Design Pattern: Strategy + Simple Factory
- **Problem:** Supporting multiple interchangeable input and output serialization formats (`.csv` and `.json`) without tangling format-specific `if/elif` parsing logic inside the core aggregation workflow.
- **Participants:**
  - *Strategy Interfaces:* `SaleReader` and `SummaryWriter` (defining `read(path) -> list[SaleRecord]` and `write(report: SalesReport, path) -> None`).
  - *Concrete Strategies:* `CsvSaleReader`, `JsonSaleReader`, `CsvSummaryWriter`, `JsonSummaryWriter`.
  - *Simple Factory / Context:* `get_reader()` / `get_writer()` resolve the concrete strategy, and `cli.py` executes it.
- **Benefit:** Keeps each parser/serializer small, independently testable, and decoupled from domain aggregation.
- **Simpler Alternative:** Two plain functions `read_sales(path)` and `write_summary(path, summaries)` using an `if suffix == ".csv": ... elif suffix == ".json": ...` branch. For only two formats, plain functions are simpler; Strategy + Simple Factory is chosen here because it directly supports future format extensions (such as the planned post-release change) while remaining lightweight (~15 lines per class).
- **Proportionality Guardrail:** Avoid Abstract Factory, Builder, Visitor, or Repository/DI-container patterns—this is a stateless CLI batch tool, so heavy enterprise patterns would introduce unnecessary boilerplate.

## 3. Dependencies
- **Runtime:** Python 3.11+ standard library only (zero third-party runtime dependencies).
- **Development/Test:** `pytest` (listed in `requirements-dev.txt`).
- **Container:** `python:3.11-slim` base image in `Dockerfile`.

## 4. Ordered Implementation Steps

| Step | Task & Files | Linked Requirements | Verification Check |
| :--- | :--- | :--- | :--- |
| **Step 1** | Create project layout (`src/sales_analyser/__init__.py`, `models.py`, `pyproject.toml`, `requirements-dev.txt`). | REQ-02, REQ-03 | `python -c "import sales_analyser"` exits `0`. |
| **Step 2** | Implement `validation.py` with strict checks for `product`, `quantity`, and `unit_price` using `Decimal`. | REQ-02, REQ-03 | Unit tests in `tests/test_validation.py` pass for valid records and raise `ValidationError` on empty names, `quantity <= 0`, floats in quantity, and negative/non-numeric prices. |
| **Step 3** | Implement `aggregator.py` (`aggregate_sales`) with `Decimal` arithmetic and alphabetical sorting. | REQ-04 | Unit tests in `tests/test_aggregator.py` verify grouping, exact totals, rounding, and alphabetical order. |
| **Step 4** | Implement `io_handlers.py` (`CsvSaleReader`, `JsonSaleReader`, `CsvSummaryWriter`, `JsonSummaryWriter`, and factories). | REQ-01, REQ-03, REQ-05 | Unit tests in `tests/test_io_handlers.py` verify valid CSV/JSON round-trips and `MalformedInputError` / `UnsupportedFormatError` on corrupt files, empty inputs, and unknown extensions. |
| **Step 5** | Implement `cli.py` and `__main__.py` to connect CLI flags, error reporting to `stderr`, and exit codes. | REQ-01, REQ-03, REQ-05, REQ-06 | Integration tests in `tests/test_cli.py` run all 4 Acceptance Examples end-to-end and verify exit codes (`0` vs `1`), `stdout`/`stderr`, and output files. |
| **Step 6** | Create `Dockerfile`, `.dockerignore`, sample input files in `examples/`, and `README.md` with exact build, run, and test commands. | All (REQ-01..06) | `docker build -t sales-analyser .`, `docker run --rm sales-analyser pytest -v`, and CLI execution inside Docker succeed cleanly. |
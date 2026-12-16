# Requirements Specification: Sales Analyser

## 1. Intended User & Purpose
- **Intended User:** Small business analysts, store managers, or operations staff who need to consolidate daily or weekly sales logs from raw data files into product-level revenue summaries without using spreadsheet software manually.
- **Purpose:** Provide a deterministic command-line tool that ingests sales records from CSV or JSON files, validates every record strictly, aggregates quantities and revenue per product, and exports clean summaries in CSV or JSON format.

## 2. Technical Context
- **Interface:** Command-Line Interface (CLI) invoked via Python (`python -m sales_analyser`).
- **Language & Runtime:** Python 3.11+ (using standard library modules `csv`, `json`, `argparse`, `dataclasses`, `decimal`, `pathlib` for core logic).
- **Actual Test Command:** `pytest -v`

## 3. Numbered Functional Requirements
- **REQ-01 (Input Ingestion):** The application shall accept an input file path via `--input <path>` and detect the input format from the file extension (`.csv` or `.json`, case-insensitive).
- **REQ-02 (Record Validation):** Each sale record must contain `product` (non-empty string after `.strip()`, rejecting non-string values and the reserved name `TOTAL` in any letter case, because that label is used for the summary row), `quantity` (strictly positive integer $> 0$, rejecting booleans, floats, and scientific notation), and `unit_price` (non-negative finite number $\ge 0$, rejecting booleans, `NaN`, `Infinity`, `-Infinity`, and scientific notation in CSV strings; parsed with `Decimal` / `parse_float=Decimal` in JSON).
- **REQ-03 (Malformed & Invalid Input Handling):** The application shall reject unsupported file extensions/formats, missing/unreadable files, invalid CLI arguments, syntactically malformed CSV/JSON files (including duplicate CSV headers, inconsistent column counts, and blank rows inside CSV), empty datasets (no valid records), and records with missing fields or invalid values by exiting with exit code `1` and printing a clear, human-readable error message to `stderr` (identifying the 1-based line/record number when applicable). Extra CSV columns or extra JSON object keys are ignored if required fields are valid.
- **REQ-04 (Aggregation by Product & Grand Total):** The application shall group valid records by exact trimmed `product` name (case-sensitive), summing total `quantity` sold and calculating total `revenue` ($\sum (\text{quantity} \times \text{unit\_price})$) using exact `Decimal` arithmetic and rounding the final per-product total to 2 decimal places (`ROUND_HALF_UP`). Output products shall be sorted alphabetically (`sorted()`) by `product` name for deterministic output. It shall also compute the overall `total_quantity` and `total_revenue` across all valid records using exact `Decimal` arithmetic rounded once to 2 decimal places (`ROUND_HALF_UP`).
- **REQ-05 (Summary Export):** The application shall write the aggregated summary to the path specified via `--output <path>` (creating missing parent directories automatically and overwriting existing output files) in either CSV (UTF-8, `\n` line endings, revenue formatted to 2 decimal places) or JSON (UTF-8, `indent=2`, `ensure_ascii=False`, `total_revenue` serialized as a JSON `float` converted from the rounded `Decimal`) format, inferred from the output file extension (`.csv` or `.json`, case-insensitive), or overridden via case-insensitive `--format <csv|json>`. Both CSV and JSON outputs shall append a final `"TOTAL"` summary row/entry containing the overall `total_quantity` and `total_revenue`.
- **REQ-06 (CLI Feedback):** Upon successful execution, the application shall print a brief confirmation summary to `stdout` (number of processed records, unique products, and output path) and exit with code `0`. CSV input files are read as `utf-8-sig` (supporting optional UTF-8 BOM), and JSON/output files use UTF-8.

## 4. Valid & Invalid Inputs
### Valid Inputs
- **CSV input (`sales.csv`):** Header row containing `product,quantity,unit_price` (any column order allowed) followed by one or more valid rows, e.g.:
  ```csv
  product,quantity,unit_price
  Laptop,2,999.50
  Mouse,5,25.00
  Laptop,1,999.50
  ```
- **JSON input (`sales.json`):** A JSON array of objects, each containing `"product"`, `"quantity"`, and `"unit_price"`, e.g.:
  ```json
  [
    {"product": "Laptop", "quantity": 2, "unit_price": 999.50},
    {"product": "Mouse", "quantity": 5, "unit_price": 25.00},
    {"product": "Laptop", "quantity": 1, "unit_price": 999.50}
  ]
  ```

### Invalid Inputs (Must Fail with Exit Code `1`)
- Unsupported file extension (e.g., `sales.txt`, `sales.xlsx`).
- Non-existent input path or directory passed instead of a file.
- Malformed JSON (broken syntax, `NaN`/`Infinity`/`-Infinity`, root JSON value is an object/number instead of a list, non-object element) or malformed CSV (missing required headers, duplicate headers, inconsistent column count, blank rows inside CSV).
- Empty file or JSON list `[]` with zero records.
- Invalid field values: empty/whitespace-only, non-string or reserved `product` (`""`, `"   "`, `123`, `"TOTAL"`, `"total"`), `quantity <= 0` (`0`, `-3`), boolean or non-integer `quantity` (`true`, `2.5`, `2.0`, `"abc"`), boolean, negative, scientific-notation CSV string, or non-finite/non-numeric `unit_price` (`false`, `-10.00`, `"free"`, `NaN`, `Infinity`).

## 5. Acceptance Examples
### Example 1: Valid CSV to JSON Aggregation
- **Command:** `python -m sales_analyser --input examples/sales.csv --output out/summary.json`
- **Input (`examples/sales.csv`):**
  ```csv
  product,quantity,unit_price
  Keyboard,2,45.00
  Mouse,3,20.00
  Keyboard,1,45.00
  ```
- **Expected Exit Code:** `0`
- **Expected Output (`out/summary.json`):**
  ```json
  [
    {"product": "Keyboard", "total_quantity": 3, "total_revenue": 135.0},
    {"product": "Mouse", "total_quantity": 3, "total_revenue": 60.0},
    {"product": "TOTAL", "total_quantity": 6, "total_revenue": 195.0}
  ]
  ```

### Example 2: Valid JSON to CSV Aggregation
- **Command:** `python -m sales_analyser --input examples/sales.json --output out/summary.csv`
- **Expected Exit Code:** `0`
- **Expected Output (`out/summary.csv`):**
  ```csv
  product,total_quantity,total_revenue
  Keyboard,3,135.00
  Mouse,3,60.00
  TOTAL,6,195.00
  ```

### Example 3: Invalid Record Rejection (Fail-Fast)
- **Input:** CSV row `Mouse,-2,20.00` on line 3.
- **Command:** `python -m sales_analyser --input bad_sales.csv --output out/summary.json`
- **Expected Exit Code:** `1`
- **Expected `stderr`:** Message referencing line/record 3 and invalid `quantity`, without creating a partial corrupted output file.

### Example 4: Unsupported Format Rejection
- **Command:** `python -m sales_analyser --input data.xml --output out/summary.json`
- **Expected Exit Code:** `1`
- **Expected `stderr`:** Message indicating unsupported input format `.xml` (supported: `.csv`, `.json`).

### Example 5: Reserved Product Name Rejection (added in v0.2.1)
- **Input:** CSV row `TOTAL,1,5.00` on line 2.
- **Command:** `python -m sales_analyser --input reserved.csv --output out/summary.csv`
- **Expected Exit Code:** `1`
- **Expected `stderr`:** Message referencing line 2 and the reserved `product` name `TOTAL`; no output file is created.

## 6. Persistence & Scope Exclusions
- **Persistence:** Stateless file-to-file batch processing. No database or background daemon is required; input files are read from disk and summary files are written to disk.
- **Scope Exclusions:**
  - Currency conversion or multi-currency formatting.
  - Streaming/distributed processing for multi-gigabyte files.
  - Interactive GUI or web dashboard.
  - Partial skipping of bad rows (strict fail-fast validation is required to prevent silent financial miscalculations).

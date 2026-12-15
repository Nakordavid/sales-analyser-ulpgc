# Sales Analyser

Deterministic CLI tool that validates raw CSV or JSON sales logs and aggregates product-level quantities and revenues.

## Requirements
- Python 3.11+ (zero third-party runtime dependencies)
- `pytest` (for running the test suite)

## Local Setup

```bash
pip install -r requirements-dev.txt
pip install -e .
```

## Usage

```bash
python -m sales_analyser --input examples/sales.csv --output out/summary.json
python -m sales_analyser --input examples/sales.json --output out/summary.csv
python -m sales_analyser --input examples/sales.csv --output out/summary.txt --format json
```

## Running Tests

```bash
pytest -v
```

## Docker

```bash
docker build -t sales-analyser .
docker run --rm sales-analyser pytest -v
docker run --rm sales-analyser python -m sales_analyser --input examples/sales.csv --output /tmp/summary.json
```

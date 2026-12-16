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

Build the image and run the test suite inside the container:

```bash
docker build -t sales-analyser .
docker run --rm sales-analyser pytest -v
```

Run the application inside the container. The `out/` folder is mounted from the host,
so the generated summary stays on your computer after the container is removed:

```bash
# Linux / macOS
docker run --rm -v "$PWD/out:/app/out" sales-analyser python -m sales_analyser --input examples/sales.csv --output out/summary.json

# Windows PowerShell
docker run --rm -v "${PWD}/out:/app/out" sales-analyser python -m sales_analyser --input examples/sales.csv --output out/summary.json
```

The same build, tests and acceptance examples run automatically in GitHub Actions
(`.github/workflows/docker.yml`) on every push to `main`, `develop`, `hotfix/*` and `release/*`.
The application is stateless (file in, file out), so no database volume is needed.

"""Command-line interface for Sales Analyser."""

import argparse
from pathlib import Path
import sys
from typing import NoReturn, Sequence

from sales_analyser.aggregator import aggregate_sales
from sales_analyser.io_handlers import get_reader, get_writer
from sales_analyser.models import SalesAnalyserError


class _SalesArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that raises SalesAnalyserError instead of exiting with code 2."""

    def error(self, message: str) -> NoReturn:
        raise SalesAnalyserError(f"Invalid CLI arguments: {message}")


def build_parser() -> argparse.ArgumentParser:
    """Construct and return the CLI argument parser."""
    parser = _SalesArgumentParser(
        prog="sales_analyser",
        description="Validate sales logs and aggregate revenue summaries by product.",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to the input sales file (.csv or .json).",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output summary file (.csv or .json).",
    )
    parser.add_argument(
        "--format",
        default=None,
        help="Override output format (csv or json, case-insensitive).",
    )
    return parser


def run(argv: Sequence[str] | None = None) -> int:
    """Execute the Sales Analyser CLI workflow and return an exit status code."""
    parser = build_parser()
    try:
        args = parser.parse_args(list(argv) if argv is not None else None)
    except SalesAnalyserError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except SystemExit as exc:
        return 0 if exc.code == 0 else 1

    input_path = Path(args.input)
    output_path = Path(args.output)

    try:
        reader = get_reader(input_path)
        writer = get_writer(output_path, args.format)
        records = reader.read(input_path)
        summaries = aggregate_sales(records)
        writer.write(summaries, output_path)
    except (SalesAnalyserError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(
        f"Processed {len(records)} records across {len(summaries)} unique products. "
        f"Summary written to {output_path}"
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint returning process exit code."""
    return run(argv)

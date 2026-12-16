"""Reproduce the two output defects found in our own acceptance checks.

Run from the repository root (after `pip install -e .`):

    python evidence/repro_defects.py

Defect A: an input product literally named "TOTAL" collides with the
summary row, so the output contains two "TOTAL" rows.
Defect B: the writers compute the grand total in two different ways
(from a SalesReport or from a plain list of ProductSummary), and the two
paths can disagree because one rounds before adding and the other after.
"""

import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

import sales_analyser as sa


def defect_a(workdir: Path) -> None:
    print("=== Defect A: product named 'TOTAL' ===")
    src = workdir / "reserved.csv"
    src.write_text(
        "product,quantity,unit_price\nTOTAL,1,5.00\nMouse,1,1.00\n", encoding="utf-8"
    )
    out = workdir / "out" / "reserved.csv"
    result = subprocess.run(
        [sys.executable, "-m", "sales_analyser", "--input", str(src), "--output", str(out)],
        capture_output=True,
        text=True,
    )
    print(f"exit code: {result.returncode}")
    print(f"stdout: {result.stdout.strip()}")
    print(f"stderr: {result.stderr.strip()}")
    if out.exists():
        print("output file:")
        print(out.read_text(encoding="utf-8"))
    else:
        print("output file: (not created)")


def defect_b(workdir: Path) -> None:
    print("=== Defect B: two grand-total code paths ===")
    records = [
        sa.SaleRecord("A", 1, Decimal("0.005")),
        sa.SaleRecord("B", 1, Decimal("0.005")),
    ]
    via_report = workdir / "via_report.csv"
    sa.CsvSummaryWriter().write(sa.summarize_sales(records), via_report)
    print("writer(SalesReport):")
    print(via_report.read_text(encoding="utf-8"))

    via_list = workdir / "via_list.csv"
    try:
        sa.CsvSummaryWriter().write(sa.aggregate_sales(records), via_list)
        print("writer(list[ProductSummary]):")
        print(via_list.read_text(encoding="utf-8"))
    except TypeError as exc:
        print(f"writer(list[ProductSummary]): rejected -> {exc}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        defect_a(Path(tmp))
        defect_b(Path(tmp))

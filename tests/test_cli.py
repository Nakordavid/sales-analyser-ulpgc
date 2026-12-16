"""End-to-end CLI tests covering all Acceptance Examples and edge cases."""

import json
import os
from pathlib import Path
import subprocess
import sys
import pytest

from sales_analyser.cli import main


def test_example_1_csv_to_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    input_file = tmp_path / "sales.csv"
    input_file.write_text(
        "product,quantity,unit_price\n"
        "Keyboard,2,45.00\n"
        "Mouse,3,20.00\n"
        "Keyboard,1,45.00\n",
        encoding="utf-8",
    )
    output_file = tmp_path / "out" / "summary.json"

    exit_code = main(["--input", str(input_file), "--output", str(output_file)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    assert "3" in captured.out
    assert "2" in captured.out
    assert str(output_file) in captured.out
    assert json.loads(output_file.read_text(encoding="utf-8")) == [
        {"product": "Keyboard", "total_quantity": 3, "total_revenue": 135.0},
        {"product": "Mouse", "total_quantity": 3, "total_revenue": 60.0},
        {"product": "TOTAL", "total_quantity": 6, "total_revenue": 195.0},
    ]


def test_example_2_json_to_csv(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    input_file = tmp_path / "sales.json"
    input_file.write_text(
        json.dumps(
            [
                {"product": "Keyboard", "quantity": 2, "unit_price": 45.00},
                {"product": "Mouse", "quantity": 3, "unit_price": 20.00},
                {"product": "Keyboard", "quantity": 1, "unit_price": 45.00},
            ]
        ),
        encoding="utf-8",
    )
    output_file = tmp_path / "out" / "summary.csv"

    exit_code = main(["--input", str(input_file), "--output", str(output_file)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    assert output_file.read_bytes() == (
        "product,total_quantity,total_revenue\n"
        "Keyboard,3,135.00\n"
        "Mouse,3,60.00\n"
        "TOTAL,6,195.00\n"
    ).encode("utf-8")


def test_example_3_invalid_record_fail_fast_no_output_created(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_file = tmp_path / "bad_sales.csv"
    input_file.write_text(
        "product,quantity,unit_price\n"
        "Keyboard,2,45.00\n"
        "Mouse,-2,20.00\n",
        encoding="utf-8",
    )
    output_file = tmp_path / "out" / "summary.json"

    exit_code = main(["--input", str(input_file), "--output", str(output_file)])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert "3" in captured.err
    assert "quantity" in captured.err
    assert not output_file.exists()


def test_example_4_unsupported_format(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output_file = tmp_path / "out" / "summary.json"

    exit_code = main(["--input", str(tmp_path / "data.xml"), "--output", str(output_file)])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert ".xml" in captured.err
    assert ".csv" in captured.err and ".json" in captured.err


def test_format_flag_overrides_output_extension(tmp_path: Path) -> None:
    input_file = tmp_path / "sales.csv"
    input_file.write_text("product,quantity,unit_price\nPen,4,1.50\n", encoding="utf-8")
    output_file = tmp_path / "summary.txt"

    exit_code = main(
        ["--input", str(input_file), "--output", str(output_file), "--format", "JSON"]
    )
    assert exit_code == 0
    assert json.loads(output_file.read_text(encoding="utf-8")) == [
        {"product": "Pen", "total_quantity": 4, "total_revenue": 6.0},
        {"product": "TOTAL", "total_quantity": 4, "total_revenue": 6.0},
    ]


def test_cli_missing_arguments_returns_exit_code_1(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main([])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.err != ""


def test_module_entrypoint_via_subprocess(tmp_path: Path) -> None:
    input_file = tmp_path / "sales.csv"
    input_file.write_text("product,quantity,unit_price\nBook,2,12.50\n", encoding="utf-8")
    output_file = tmp_path / "summary.json"

    env = os.environ.copy()
    src_dir = str(Path(__file__).resolve().parents[1] / "src")
    env["PYTHONPATH"] = (
        f"{src_dir}{os.pathsep}{env['PYTHONPATH']}" if "PYTHONPATH" in env else src_dir
    )

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "sales_analyser",
            "--input",
            str(input_file),
            "--output",
            str(output_file),
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert proc.returncode == 0
    assert json.loads(output_file.read_text(encoding="utf-8")) == [
        {"product": "Book", "total_quantity": 2, "total_revenue": 25.0},
        {"product": "TOTAL", "total_quantity": 2, "total_revenue": 25.0},
    ]


def test_cli_grand_total_computed_across_all_valid_records(tmp_path: Path) -> None:
    input_file = tmp_path / "fractional.json"
    input_file.write_text(
        json.dumps(
            [
                {"product": "Alpha", "quantity": 1, "unit_price": 0.004},
                {"product": "Beta", "quantity": 1, "unit_price": 0.004},
            ]
        ),
        encoding="utf-8",
    )
    csv_output = tmp_path / "summary.csv"
    json_output = tmp_path / "summary.json"

    assert main(["--input", str(input_file), "--output", str(csv_output)]) == 0
    assert main(["--input", str(input_file), "--output", str(json_output)]) == 0

    assert csv_output.read_bytes() == (
        "product,total_quantity,total_revenue\n"
        "Alpha,1,0.00\n"
        "Beta,1,0.00\n"
        "TOTAL,2,0.01\n"
    ).encode("utf-8")
    assert json.loads(json_output.read_text(encoding="utf-8")) == [
        {"product": "Alpha", "total_quantity": 1, "total_revenue": 0.0},
        {"product": "Beta", "total_quantity": 1, "total_revenue": 0.0},
        {"product": "TOTAL", "total_quantity": 2, "total_revenue": 0.01},
    ]


def test_example_5_reserved_product_name_rejected(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_file = tmp_path / "reserved.csv"
    input_file.write_text(
        "product,quantity,unit_price\nTOTAL,1,5.00\nMouse,1,1.00\n",
        encoding="utf-8",
    )
    output_file = tmp_path / "out" / "summary.csv"

    exit_code = main(["--input", str(input_file), "--output", str(output_file)])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "Line 2" in captured.err
    assert "reserved" in captured.err
    assert not output_file.exists()

from __future__ import annotations

import json
from pathlib import Path

import pytest

from laundry_lattice.cli import main


def document() -> dict[str, object]:
    return {
        "schema_version": 1,
        "programs": [
            {
                "id": "daily-30",
                "capacity_g": 10000,
                "temperature_c": 30,
                "action": "normal",
                "spin_rpm": 1000,
                "duration_min": 60,
                "cost": 2,
            }
        ],
        "garments": [
            {
                "id": identifier,
                "weight_g": weight,
                "machine_wash": True,
                "min_temperature_c": 20,
                "max_temperature_c": 40,
                "max_action": "normal",
                "max_spin_rpm": 1200,
                "color": "mixed",
                "bleed_risk": "low",
                "hygiene_group": "everyday",
            }
            for identifier, weight in (
                ("a-heavy", 6000),
                ("b-heavy", 6000),
                ("c-light", 4000),
                ("d-light", 4000),
            )
        ],
    }


def write_document(path: Path, value: object) -> None:
    path.write_text(json.dumps(value), encoding="utf-8")


def test_plan_terminal_reports_exact_complete_plan(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_path = tmp_path / "plan.json"
    write_document(input_path, document())

    exit_code = main(["plan", str(input_path)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "COMPLETE | exact optimum | 2 loads | 4 garments" in captured.out
    assert "Load 1: daily-30" in captured.out
    assert "10,000 / 10,000 g" in captured.out
    assert captured.err == ""


def test_plan_json_is_stable_and_machine_readable(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_path = tmp_path / "plan.json"
    write_document(input_path, document())

    assert main(["plan", str(input_path), "--format", "json"]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["schema_version"] == 1
    assert report["status"] == "COMPLETE"
    assert report["summary"] == {
        "garment_count": 4,
        "load_count": 2,
        "total_cost": 4,
        "total_duration_min": 120,
    }
    assert report["loads"][0]["capacity_utilization_percent"] == 100.0


def test_plan_markdown_can_be_written_atomically(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_path = tmp_path / "plan.json"
    output_path = tmp_path / "report.md"
    write_document(input_path, document())

    exit_code = main(
        ["plan", str(input_path), "--format", "markdown", "--output", str(output_path)]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == f"WROTE {output_path}\n"
    assert output_path.read_text(encoding="utf-8").startswith("# Laundry Lattice plan\n")
    assert list(tmp_path.glob(".laundry-lattice-*.tmp")) == []


def test_blocked_plan_exits_one_and_names_reasons(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    value = document()
    blocked = value["garments"][0]  # type: ignore[index]
    blocked["id"] = "sanitize-cloth"
    blocked["min_temperature_c"] = 60
    blocked["max_temperature_c"] = 90
    input_path = tmp_path / "blocked.json"
    write_document(input_path, value)

    exit_code = main(["plan", str(input_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "BLOCKED | no complete plan" in captured.out
    assert "sanitize-cloth: TEMPERATURE_UNSUPPORTED" in captured.out
    assert captured.err == ""


def test_blocked_json_preserves_the_total_input_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    value = document()
    blocked = value["garments"][0]  # type: ignore[index]
    blocked["min_temperature_c"] = 60
    blocked["max_temperature_c"] = 90
    input_path = tmp_path / "blocked.json"
    write_document(input_path, value)

    assert main(["plan", str(input_path), "--format", "json"]) == 1

    report = json.loads(capsys.readouterr().out)
    assert report["summary"]["garment_count"] == 4
    assert report["loads"] == []


def test_invalid_input_exits_two_without_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_path = tmp_path / "invalid.json"
    input_path.write_text('{"schema_version": 1,', encoding="utf-8")

    exit_code = main(["plan", str(input_path)])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert captured.out == ""
    assert "error: invalid JSON" in captured.err
    assert "Traceback" not in captured.err


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        (b"\xff", "error:"),
        (b" " * 1_000_001, "error: input exceeds 1000000 bytes"),
    ],
    ids=("invalid-utf8", "oversized"),
)
def test_input_file_boundaries_exit_two(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    contents: bytes,
    message: str,
) -> None:
    input_path = tmp_path / "invalid.json"
    input_path.write_bytes(contents)

    assert main(["validate", str(input_path)]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert message in captured.err


def test_validate_checks_structure_without_planning(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_path = tmp_path / "plan.json"
    write_document(input_path, document())

    assert main(["validate", str(input_path)]) == 0

    captured = capsys.readouterr()
    assert captured.out == "VALID programs=1 garments=4\n"
    assert captured.err == ""


def test_output_cannot_overwrite_the_input_document(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_path = tmp_path / "plan.json"
    write_document(input_path, document())
    original = input_path.read_bytes()

    exit_code = main(["plan", str(input_path), "--format", "json", "--output", str(input_path)])

    assert exit_code == 2
    assert input_path.read_bytes() == original
    assert "error: output path must differ from input path" in capsys.readouterr().err


def test_output_parent_must_already_exist(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_path = tmp_path / "plan.json"
    output_path = tmp_path / "missing" / "report.json"
    write_document(input_path, document())

    exit_code = main(["plan", str(input_path), "--output", str(output_path)])

    assert exit_code == 2
    assert not output_path.exists()
    assert "error: output directory does not exist" in capsys.readouterr().err


def test_version_is_available_without_an_input(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        main(["--version"])

    assert raised.value.code == 0
    assert capsys.readouterr().out == "laundry-lattice 0.1.0\n"

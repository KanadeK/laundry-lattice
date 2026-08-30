from __future__ import annotations

import json
from pathlib import Path

import pytest

from laundry_lattice.cli import main

ROOT = Path(__file__).resolve().parents[1]


def test_weekend_example_is_a_real_four_load_optimum(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["plan", str(ROOT / "examples" / "weekend.json"), "--format", "json"])

    assert exit_code == 0
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "COMPLETE"
    assert report["exact"] is True
    assert report["summary"]["load_count"] == 4
    item_ids = [item for load in report["loads"] for item in load["item_ids"]]
    assert sorted(item_ids) == [
        "dark-jeans",
        "dark-tee",
        "pet-blanket",
        "silk-blouse",
        "towels",
        "white-shirt",
        "winter-bedding",
    ]


def test_blocked_example_names_two_independent_failure_paths(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["plan", str(ROOT / "examples" / "blocked.json")])

    assert exit_code == 1
    output = capsys.readouterr().out
    assert "handwash-scarf: MACHINE_WASH_FORBIDDEN" in output
    assert "sanitize-cloth: TEMPERATURE_UNSUPPORTED" in output


def test_invalid_example_fails_at_the_boundary(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["validate", str(ROOT / "examples" / "invalid.json")])

    assert exit_code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "programs[0]: missing field: cost" in captured.err

"""Run the complete local and CI release gate."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import venv
import zipfile
from pathlib import Path

from laundry_lattice import __version__

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
VERSION = __version__


def run(
    command: list[str],
    *,
    cwd: Path = ROOT,
    expected: int = 0,
    capture: bool = False,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    print(f"+ {' '.join(command)}", flush=True)
    completed = subprocess.run(
        command,
        cwd=cwd,
        check=False,
        text=True,
        capture_output=capture,
        env=env,
    )
    if completed.returncode != expected:
        if capture:
            sys.stdout.write(completed.stdout)
            sys.stderr.write(completed.stderr)
        raise RuntimeError(
            f"expected exit {expected}, got {completed.returncode}: {' '.join(command)}"
        )
    return completed


def verify_examples() -> None:
    command = [sys.executable, "-m", "laundry_lattice"]
    healthy = run(
        [*command, "plan", str(ROOT / "examples" / "weekend.json"), "--format", "json"],
        capture=True,
    )
    report = json.loads(healthy.stdout)
    assert report["status"] == "COMPLETE"
    assert report["exact"] is True
    assert report["summary"] == {
        "garment_count": 7,
        "load_count": 4,
        "total_cost": 12,
        "total_duration_min": 290,
    }

    blocked = run(
        [*command, "plan", str(ROOT / "examples" / "blocked.json"), "--format", "json"],
        expected=1,
        capture=True,
    )
    blockers = json.loads(blocked.stdout)["blocked"]
    assert blockers == [
        {"item_id": "handwash-scarf", "reasons": ["MACHINE_WASH_FORBIDDEN"]},
        {"item_id": "sanitize-cloth", "reasons": ["TEMPERATURE_UNSUPPORTED"]},
    ]

    invalid = run(
        [*command, "validate", str(ROOT / "examples" / "invalid.json")],
        expected=2,
        capture=True,
    )
    assert invalid.stdout == ""
    assert invalid.stderr.strip() == "error: programs[0]: missing field: cost"


def build_artifacts() -> tuple[Path, Path]:
    if DIST.exists():
        shutil.rmtree(DIST)
    run([sys.executable, "-m", "build", "--no-isolation", "--outdir", str(DIST)])

    wheel = DIST / f"laundry_lattice-{VERSION}-py3-none-any.whl"
    source = DIST / f"laundry_lattice-{VERSION}.tar.gz"
    assert wheel.is_file()
    assert source.is_file()

    checksum_lines: list[str] = []
    for artifact in (source, wheel):
        with artifact.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        checksum_lines.append(f"{digest}  {artifact.name}")
    (DIST / "SHA256SUMS").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    return wheel, source


def inspect_artifacts(wheel: Path, source: Path) -> None:
    with zipfile.ZipFile(wheel) as archive:
        wheel_names = set(archive.namelist())
    assert "laundry_lattice/cli.py" in wheel_names
    assert any(name.endswith(".dist-info/METADATA") for name in wheel_names)

    with tarfile.open(source, mode="r:gz") as archive:
        source_names = set(archive.getnames())
    prefix = f"laundry_lattice-{VERSION}"
    assert f"{prefix}/README.md" in source_names
    assert f"{prefix}/LICENSE" in source_names
    assert f"{prefix}/examples/weekend.json" in source_names

    combined = wheel_names | source_names
    forbidden = {".git", ".venv", "__pycache__"}
    assert not any(forbidden.intersection(Path(name).parts) for name in combined)


def verify_installed_wheel(wheel: Path, temporary_root: Path, uv: str) -> None:
    environment = temporary_root / "installed"
    venv.EnvBuilder(with_pip=False).create(environment)
    scripts = environment / ("Scripts" if os.name == "nt" else "bin")
    python = scripts / ("python.exe" if os.name == "nt" else "python")
    executable = scripts / ("laundry-lattice.exe" if os.name == "nt" else "laundry-lattice")
    run([uv, "pip", "install", "--python", str(python), "--no-deps", str(wheel)])

    clean_env = os.environ.copy()
    clean_env.pop("PYTHONPATH", None)
    version = run([str(executable), "--version"], cwd=temporary_root, capture=True, env=clean_env)
    assert version.stdout.strip() == f"laundry-lattice {VERSION}"
    plan = run(
        [
            str(executable),
            "plan",
            str(ROOT / "examples" / "weekend.json"),
            "--format",
            "json",
        ],
        cwd=temporary_root,
        capture=True,
        env=clean_env,
    )
    assert json.loads(plan.stdout)["summary"]["load_count"] == 4


def main() -> int:
    uv = shutil.which("uv")
    if uv is None:
        raise RuntimeError("uv is required to run the release gate")

    with tempfile.TemporaryDirectory(prefix="laundry-lattice-check-") as directory:
        temporary_root = Path(directory)
        coverage_env = os.environ.copy()
        coverage_env["COVERAGE_FILE"] = str(temporary_root / ".coverage")

        run([uv, "lock", "--check"])
        run([sys.executable, "-m", "ruff", "format", "--check", "src", "tests", "scripts"])
        run([sys.executable, "-m", "ruff", "check", "src", "tests", "scripts"])
        run([sys.executable, "-m", "mypy", "src", "tests", "scripts"])
        run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
                "--basetemp",
                str(temporary_root / "pytest"),
            ],
            env=coverage_env,
        )
        run([sys.executable, "-m", "pip_audit", "--local", "--skip-editable"])
        verify_examples()
        wheel, source = build_artifacts()
        inspect_artifacts(wheel, source)
        verify_installed_wheel(wheel, temporary_root, uv)

    print("LAUNDRY_LATTICE_RELEASE_GATE=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

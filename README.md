# Laundry Lattice

[![CI](https://github.com/KanadeK/laundry-lattice/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/laundry-lattice/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/KanadeK/laundry-lattice)](https://github.com/KanadeK/laundry-lattice/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-4d7c5b.svg)](LICENSE)

**Turn a real laundry pile into the fewest washer-compatible loads — with a proof for every choice.**

[简体中文](README.zh-CN.md)

Laundry Lattice is a local-first command-line planner. You describe each garment's explicit care bounds and the programs your washer actually offers. It computes the exact minimum number of loads, selects a compatible program for each load, and reports the constraint intersection that makes the choice valid.

It is not a wardrobe UI, care-symbol scanner, detergent advisor, or generic “AI says this looks safe” app. The runtime has no third-party dependencies, performs no network requests, and never guesses missing care data.

## Two-minute demo

Requirements: Python 3.11 or newer.

```console
git clone --branch v0.1.0 --depth 1 https://github.com/KanadeK/laundry-lattice.git
cd laundry-lattice
python -m pip install .
laundry-lattice plan examples/weekend.json
```

From a checkout:

```console
uv sync --locked
uv run laundry-lattice plan examples/weekend.json
```

The committed seven-garment example produces four exact loads:

```text
COMPLETE | exact optimum | 4 loads | 7 garments
total cost=12 | total duration=290 min

Load 1: gentle-30
  items: dark-jeans, dark-tee
  weight: 1,050 / 4,000 g (26.2%)
```

The result is four, not because of a hard-coded recipe, but because the high-bleed dark item cannot mix colors, the delicate blouse needs the gentle program, bath textiles share a separate hygiene group, and the pet blanket has its own hygiene group.

## Honest failure paths

A valid document can still be impossible for the declared washer:

```console
laundry-lattice plan examples/blocked.json
```

```text
BLOCKED | no complete plan
- handwash-scarf: MACHINE_WASH_FORBIDDEN
- sanitize-cloth: TEMPERATURE_UNSUPPORTED
```

Malformed or incomplete data fails at the boundary:

```console
laundry-lattice validate examples/invalid.json
# error: programs[0]: missing field: cost
```

Exit codes are stable: `0` complete/successful validation, `1` valid but unplannable, and `2` invalid input, arguments, or output.

## What it proves

For one input of at most 20 garments, Laundry Lattice minimizes these objectives in order:

1. number of loads;
2. total user-declared program cost;
3. total program duration;
4. a stable lexical tie-break.

A garment/program match requires machine-wash eligibility, capacity, temperature, mechanical action, and spin bounds. A batch also requires one hygiene group; if any item has `bleed_risk: high`, every item in that batch must have the same color family.

Each load records selected settings plus the intersected temperature range, maximum permitted action and spin, hygiene group, colors, weight, and capacity utilization. “Exact” applies to this declared mathematical model. It is not a guarantee against garment damage.

## Commands

```text
laundry-lattice plan INPUT [--format terminal|json|markdown] [--output PATH]
laundry-lattice validate INPUT
laundry-lattice --version
```

Reports share one result model:

- `terminal` is the default human-readable plan.
- `json` is a stable `schema_version: 1` automation surface.
- `markdown` is a shareable run sheet.
- `--output` writes atomically and refuses to overwrite the input document.

## Input contract

The full working document is [examples/weekend.json](examples/weekend.json). Every field is required so the tool never fills a dangerous gap with a guess.

| Garment field | Meaning |
| --- | --- |
| `weight_g` | Positive declared wet-load contribution in grams |
| `machine_wash` | Whether a machine program may be considered |
| `min_temperature_c`, `max_temperature_c` | Accepted program temperature interval |
| `max_action` | `delicate`, `permanent_press`, or `normal` |
| `max_spin_rpm` | Highest accepted program spin |
| `color` | User-defined color family used by the high-bleed rule |
| `bleed_risk` | `low` or `high` |
| `hygiene_group` | Items in different groups are always separated |

Programs declare `capacity_g`, `temperature_c`, `action`, `spin_rpm`, `duration_min`, and a non-negative relative `cost`.

## Architecture

```text
UTF-8 JSON
    -> boundary validation / immutable models
    -> feasible subset compiler
    -> exact-cover dynamic program
    -> one result model
    -> terminal | JSON | Markdown
```

The input parser and CLI are the only validation boundaries. Internal solver functions trust immutable domain values. The solver has no filesystem or network access; reporters have no planning authority. See [Architecture](docs/ARCHITECTURE.md) and [ADR-001](docs/decisions/0001-exact-subset-dynamic-programming.md).

## Development and acceptance

```console
uv sync --locked
uv run python scripts/check.py
```

The release gate runs format and lint checks, strict mypy, tests with at least 90% branch coverage, a dependency audit, all three committed example outcomes, wheel/sdist builds, checksums, and a clean-wheel installed smoke test. CI runs the same gate on Linux/Python 3.11 and Windows/Python 3.14.

If a command fails, use the symptom-to-repair routes in [Failure guide](docs/FAILURE_GUIDE.md). Do not skip assertions or reinterpret exit code `1` as a crash.

## Research boundary

The sampled public field contains wardrobe catalogs, care-label decoders, laundry-service systems, and appliance-cycle monitors. Laundry Lattice's narrow gap is an offline, machine-specific, exact batch optimizer with a published input limit and honest blocked cases. The sources, rejected AI/MCP ideas, and uncertainty are recorded in [Selection research](docs/RESEARCH.md).

## Non-goals

- OCR, image classification, or care-symbol interpretation.
- Detergent, stain, drying, dry-cleaning, or medical hygiene advice.
- Accounts, inventory persistence, cloud sync, telemetry, or automatic input repair.
- Heuristic planning above 20 garments disguised as an exact result.

## Contributing and security

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Report vulnerabilities through GitHub's private security advisory flow as described in [SECURITY.md](SECURITY.md).

## License

MIT. See [LICENSE](LICENSE).

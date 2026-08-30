# Contributing

Thanks for improving Laundry Lattice. Keep changes within the explicit planning model and preserve the distinction between declared evidence and advice.

## Setup

```console
git clone https://github.com/KanadeK/laundry-lattice.git
cd laundry-lattice
uv sync --locked
uv run python scripts/check.py
```

## Change process

1. Open an issue for public-schema changes or a change to the 20-item exactness boundary.
2. Write a failing behavior test before implementation.
3. Make the smallest complete change and keep runtime dependencies at zero unless the trade-off is accepted in an ADR.
4. Update the README, specification, changelog, and failure guide when observable behavior changes.
5. Run the complete release gate before opening a pull request.

Do not add image/OCR guesses, networking, telemetry, silent constraint relaxation, or a heuristic labeled as exact. Reports and examples must use synthetic identifiers and data.

## Pull requests

Describe the user-visible outcome, test evidence, and any contract or security impact. CI must pass on Linux and Windows. Formatting-only cleanup belongs in a separate change.

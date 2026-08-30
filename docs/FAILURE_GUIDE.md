# Failure and repair guide

Use the exit code before reading the wording: `0` means success, `1` means the input is valid but no complete plan exists, and `2` means the request could not be evaluated.

## `BLOCKED | no complete plan` (exit 1)

This is a successful analysis, not a crash. Each item lists one or more reason codes:

| Code | Meaning | Repair |
| --- | --- | --- |
| `MACHINE_WASH_FORBIDDEN` | The input explicitly forbids machine washing. | Remove the item from the machine plan; do not flip the field unless the real care evidence supports it. |
| `ITEM_OVER_CAPACITY` | The item alone exceeds every declared program capacity. | Correct a mistaken weight/capacity or use a different real machine. |
| `TEMPERATURE_UNSUPPORTED` | No declared program lies within the item's temperature interval. | Check the transcribed bounds and washer program list. |
| `ACTION_TOO_STRONG` | Every compatible-temperature program is mechanically harsher than allowed. | Add a real gentler program or handle the item separately. |
| `SPIN_TOO_FAST` | Every otherwise considered program exceeds the maximum spin. | Add a real lower-spin program or handle the item separately. |

Rerun the same command after changing the evidence. Do not treat deleting an inconvenient constraint as a repair.

## `error: invalid JSON ...` or field errors (exit 2)

Run:

```console
laundry-lattice validate path/to/input.json
```

Fix the first reported boundary error. Unknown fields are rejected to catch misspellings; duplicate JSON keys are rejected because ordinary parsers silently keep one value. Compare with [the complete example](../examples/weekend.json).

## Output errors (exit 2)

- `output path must differ from input path`: choose a separate report path.
- `output directory does not exist`: create the intended narrow directory, then rerun.
- Permission errors: choose a writable directory; Laundry Lattice does not elevate privileges.

Atomic writes leave the old report intact until the replacement is ready. A failed write should not leave `.laundry-lattice-*.tmp`; if the process was forcibly killed, delete only the exact stale temporary file after verifying its path.

## Local release gate fails

Run the one authoritative command:

```console
uv run python scripts/check.py
```

Repair the first failing stage without disabling it:

- Ruff/mypy: fix the reported source or test.
- Coverage below 90%: add a behavior-focused test; do not lower the threshold.
- Example assertion: compare the CLI output with the documented exit-code contract and fix the root cause.
- Build/install failure: remove only generated `dist/` through the normal build workflow, verify `uv.lock`, then rerun.
- Dependency audit network error: rerun the unchanged gate where PyPI/OSV access is allowed; do not report the audit as passed when it did not run.

## `uv` reports Windows socket error 10013

The sandbox or local firewall blocked dependency access. The product runtime itself needs no network, but the development audit/build tools do. Rerun the unchanged `uv sync --locked` or release gate in a network-authorized environment. Do not replace the lockfile or loosen dependency ranges to bypass the failure.

## GitHub publication fails or times out

1. Read the remote repository, tag, workflow, and Release state before retrying.
2. If GitHub CLI reports an invalid token, use only the official `gh auth login -h github.com -p https -w` flow and verify `gh auth status` afterward.
3. Never extract, log, or retain device codes or tokens.
4. A timeout can occur after GitHub accepted a write. Reuse an existing correct repository/tag/Release instead of creating a duplicate.
5. Do not send the completion email until public CI, tag, assets, checksums, contributor identity, and a downloaded/fresh-installed CLI have been verified.

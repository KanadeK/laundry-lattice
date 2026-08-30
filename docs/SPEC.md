# Laundry Lattice v0.1 Specification

## Vision and users

Laundry Lattice helps household users and care-conscious renters plan a pile of laundry against the programs and capacity of the washer they actually have. It is local-first, deterministic, inspectable, and scriptable.

## Facts, inferences, and unknowns

### Confirmed

- The project must be a real executable open-source tool, not an interface shell.
- Delivery includes examples, documentation, CI, packaging, failure guidance, Git history, and a GitHub Release.
- It must differ from the many existing repositories and prior ideas in the workspace.

### Inferred product choices

- A zero-runtime-dependency Python CLI gives the broadest low-friction release surface for this scope.
- Exact subset dynamic programming is practical when the input is capped at 20 garments.
- Explicit user-supplied constraints are a clearer authority than guessed fabric-care advice.

### Unknown until post-release feedback

- Whether 20 garments is the right cap for typical households.
- Whether users prefer relative program cost or measured energy/water fields.

## Functional requirements

1. `laundry-lattice plan INPUT` loads one UTF-8 JSON document.
2. The document has schema version 1, one to 20 garments, and at least one washer program.
3. Each garment declares a unique ID, positive weight, wash eligibility, minimum and maximum temperature, maximum mechanical action, maximum spin, color family, bleed risk, and hygiene group.
4. Each program declares a unique ID, positive capacity and duration, temperature, mechanical action, spin, and non-negative relative cost.
5. A garment is eligible for a program only when every declared care bound permits that program.
6. A batch is compatible only when its total weight fits the selected program, hygiene groups are equal, and any high-bleed garment shares its color family with every item in the batch.
7. The solver returns the exact lexicographic optimum: load count, total relative cost, total duration, then stable lexical tie-breaking.
8. Reports state the selected program, item IDs, total weight, capacity utilization, compatible ranges, and an optimality statement.
9. If any item has no compatible program, the report names it and the violated constraints; no partial plan is presented as complete.
10. Terminal output goes to stdout, diagnostics to stderr, and output files are written only when requested.

## Interface contract

```text
laundry-lattice plan INPUT [--format terminal|json|markdown] [--output PATH]
laundry-lattice validate INPUT
laundry-lattice --version
```

Exit codes:

- `0`: valid input and complete optimal plan, or successful validation.
- `1`: valid input but no complete plan exists.
- `2`: invalid arguments, malformed/invalid input, or output failure.

JSON reports use `schema_version: 1` and stable machine-readable keys. Internal functions trust already-parsed domain objects; validation occurs only at the JSON and CLI boundaries.

## Data and trust boundaries

- Input JSON is untrusted: reject invalid UTF-8, duplicate keys, unknown fields, traversal-independent output mistakes, invalid numbers, and unsupported schema versions.
- The tool never executes input, opens network connections, or reads paths named inside the document.
- Reports can repeat garment IDs and program IDs; users should review identifiers before sharing.
- Output uses atomic replacement in the requested parent directory.

## Performance and limits

- Hard limit: 20 garments and 32 programs.
- Typical 12-item example should finish in under one second on a current laptop.
- Memory is bounded by feasible subsets and subset dynamic-programming states.

## Acceptance criteria

- The healthy example produces a complete, deterministic optimum whose load count is independently asserted by tests.
- The blocked example exits 1 and identifies the unserviceable garment and reasons.
- Malformed, duplicate-key, unknown-field, and oversized inputs exit 2.
- Unit, integration, and installed-wheel tests pass with at least 90% branch coverage.
- Ruff formatting/lint, strict mypy, dependency audit, wheel/sdist build, clean-wheel install, and both failure paths pass in the release gate.
- Linux and Windows CI use the same checked-in lockfile and release gate.
- A tag-triggered workflow publishes the exact built artifacts and checksum file to a non-draft GitHub Release.

## Boundaries

### Always

- Fail closed on invalid data.
- Keep results deterministic and local.
- Explain unplannable items from the declared constraints.

### Ask first in later work

- Adding network access, image/OCR processing, telemetry, or persistent user data.
- Changing the 20-item exactness contract or public report schema.

### Never in v0.1

- Claim that a complete plan guarantees a garment cannot be damaged.
- Guess missing care values or silently relax a constraint.
- Present a heuristic result as exact.

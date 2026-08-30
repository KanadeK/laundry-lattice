# Architecture

## Authority flow

Laundry Lattice has one authority path:

```text
external JSON
  -> model.load_plan_text (schema and boundary authority)
  -> immutable PlanInput
  -> solver.solve (compatibility and optimization authority)
  -> immutable PlanResult
  -> reporting.render_report (presentation only)
  -> stdout or atomic output file
```

There is no legacy parser, fallback solver, shadow schema, or report-specific planning logic.

## Modules

- `model.py` rejects malformed JSON, duplicate keys, unknown/missing fields, unsupported values, duplicate IDs, and inputs beyond the published limits. It creates frozen domain values.
- `solver.py` computes per-item compatibility, rejects unserviceable items, compiles compatible subsets, and solves an exact cover using memoized dynamic programming.
- `reporting.py` serializes one result model to terminal, stable JSON, or Markdown. It cannot alter or repair a plan.
- `cli.py` owns file-size/UTF-8 checks, exit codes, stdout/stderr routing, input/output path separation, and atomic output replacement.

## Solver invariant

Every feasible load corresponds to a subset of garment bit positions and exactly one best compatible program under `(cost, duration, id)`. The dynamic program chooses a disjoint set of those subsets whose union is all garment positions. Its plan key is `(load count, total cost, total duration, lexical signature)`.

Because every serviceable garment has a feasible singleton subset, blocker detection establishes that a complete partition exists before the exact-cover search begins.

## Complexity boundary

Feasible-subset compilation and exact-cover states are exponential in garment count. The input boundary rejects more than 20 garments. This is a product contract, not a temporary warning: v0.1 chooses an exact, reviewable result over a silent heuristic.

## Trust boundaries

- JSON and filesystem paths are untrusted external input.
- Domain objects created by `model.py` are trusted internally.
- The solver never performs filesystem, process, or network operations.
- Output content can include user-supplied identifiers; share reports deliberately.
- The release toolchain is development-only; the installed runtime has no third-party dependency.

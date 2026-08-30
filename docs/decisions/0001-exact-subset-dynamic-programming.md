# ADR-001: Exact subset dynamic programming with a 20-item limit

## Status

Accepted

## Date

2026-08-30

## Context

The product must honestly say whether a plan uses the fewest loads. Laundry grouping combines capacity constraints, program-specific care bounds, and pairwise separation rules. Greedy bin packing is fast but can use an extra load and cannot prove optimality.

The intended v0.1 user path is one household laundry pile, not industrial scheduling. A published finite limit is acceptable if it is enforced before solving.

## Decision

Represent garments as bit positions, compile every subset that satisfies separation rules and at least one washer program, then solve a memoized exact-cover recurrence. Compare complete plans lexicographically by load count, total declared cost, total duration, and stable signature. Reject inputs above 20 garments.

## Alternatives considered

### First-fit decreasing

- Lower implementation and runtime cost.
- Cannot support the exact-minimum claim and is sensitive to item order.
- Rejected because honest optimality is the project's core differentiator.

### External mixed-integer solver

- Mature optimization algorithms and larger practical instances.
- Adds a large runtime dependency and platform-specific installation surface for a small household CLI.
- Rejected for v0.1 because 20-item exact search covers the chosen product boundary without external runtime code.

### Run both heuristic and exact implementations

- Could offer a large-input mode.
- Creates two authority paths and makes “exact” easy to misread.
- Rejected until real demand justifies a separately named, explicitly non-exact mode.

## Consequences

- Results are provably optimal within the declared model and input limit.
- Worst-case work is exponential; the input limit is mandatory.
- The runtime stays standard-library-only and cross-platform.
- Raising the limit or adding a heuristic is a public-contract change requiring a new ADR and clear result labeling.

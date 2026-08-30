# Implementation Plan: Laundry Lattice v0.1

## Overview

Build and release a zero-runtime-dependency Python CLI that validates explicit garment/program constraints, computes an exact minimum-load plan, explains failures, and ships deterministic reports and artifacts.

## Architecture decisions

- Separate boundary parsing, immutable domain models, exact solver, renderers, and CLI orchestration.
- Use subset feasibility plus memoized exact-cover dynamic programming; cap input at 20 garments.
- Keep JSON as the only v0.1 input authority and produce terminal/JSON/Markdown from one result model.
- Use uv only for development/release tooling; installed runtime uses the Python standard library.

## Task list

### Phase 1: Contract and core

- [ ] Task 1: Initialize repository and committed contract documents.
- [ ] Task 2: Add failing parser/model tests, then implement boundary validation.
- [ ] Task 3: Add failing compatibility/optimality tests, then implement the exact solver.

### Checkpoint: core

- [ ] Focused tests prove valid, invalid, feasible, blocked, and tie-break behavior.

### Phase 2: User path

- [ ] Task 4: Add failing renderer/CLI tests, then implement terminal, JSON, and Markdown flows.
- [ ] Task 5: Add passing, blocked, and invalid examples plus an end-to-end acceptance test.

### Checkpoint: user path

- [ ] The source CLI demonstrates exit codes 0, 1, and 2 with committed data.

### Phase 3: Delivery

- [ ] Task 6: Add README, failure guide, contributor/security documents, and release notes.
- [ ] Task 7: Add locked tooling, cross-platform CI, release workflow, and local release gate.
- [ ] Task 8: Perform independent code/security review and resolve findings.
- [ ] Task 9: Commit, publish repository, tag v0.1.0, verify CI/assets/fresh install, and send Gmail notice.

### Checkpoint: complete

- [ ] All specification acceptance criteria pass and the remote release is independently readable.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Exponential solver input | High | Reject more than 20 garments and test the limit. |
| Misleading garment-safety claim | High | Apply only explicit constraints and document that results are not a damage guarantee. |
| Duplicate idea | Medium | Preserve the competitor sample and narrow the product boundary. |
| GitHub CLI authentication drift | Medium | Verify state first; use only official authentication or the installed GitHub connector, never token extraction. |

## Open questions

- None blocking v0.1; the user delegated product selection and implementation details.

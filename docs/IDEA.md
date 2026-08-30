# Laundry Lattice

## Problem Statement

How might we help a person turn a real pile of machine-washable garments into the fewest safe, machine-specific loads without asking them to trust a cloud service or an opaque recommendation?

## Recommended Direction

Laundry Lattice is an offline command-line planner. A user describes garments as explicit constraints and describes the programs their washer actually offers. The tool computes an exact minimum-load partition, chooses a compatible program for every load, and records why each choice is valid.

The differentiator is the proof-oriented planning loop: structured input -> validated compatibility model -> exact optimization -> deterministic plan and diagnostics. Nearby products focus on wardrobe catalogs, image recognition, care-symbol explanations, appliance telemetry, or laundry-service operations. Laundry Lattice does none of those jobs.

## Key Assumptions to Validate

- [x] People can transcribe a small set of care-label constraints when the example schema is concrete.
- [x] A 20-garment exact solver is enough for a household planning run and permits a deterministic optimality claim.
- [x] Machine-specific program selection is more useful than generic advice.
- [ ] Real users prefer the constraint vocabulary after trying it on their own washer and garments.

## MVP Scope

- JSON input for garments and washer programs.
- Machine-wash eligibility, temperature interval, maximum action, maximum spin, color family, bleed risk, hygiene separation, and weight constraints.
- Exact lexicographic optimization: fewest loads, then lowest declared program cost, then shortest total duration.
- Terminal, JSON, and Markdown reports.
- Exit code 0 for a complete plan, 1 for valid-but-unplannable input, and 2 for invalid input or output failure.
- Passing, blocked, and invalid committed examples.

## Not Doing (and Why)

- Care-symbol OCR or garment image classification: it would replace explicit evidence with model inference.
- A wardrobe database, account, mobile UI, or cloud sync: none is needed to validate the optimizer.
- Detergent chemistry, stain treatment, drying, or legal/safety guarantees: these require separate evidence and models.
- More than 20 garments per run: exactness and explainability are the v0.1 product promise.
- Automatic repairs to the input: invalid or unsupported constraints fail fast.

## Open Questions

- Whether a later release should accept CSV without weakening the single JSON source of truth.
- Whether users value a second objective based on electricity/water measurements instead of a declared relative cost.

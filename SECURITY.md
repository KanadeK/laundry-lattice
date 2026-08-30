# Security policy

## Supported versions

The latest GitHub Release receives security fixes. The initial supported line is 0.1.x.

## Reporting a vulnerability

Use this repository's **Security > Report a vulnerability** private advisory flow. Do not include private garment identifiers, home details, credentials, or other sensitive user data in a public issue.

## Security boundary

Laundry Lattice is an offline planner, not a sandbox. It parses bounded UTF-8 JSON and writes an optional local report. It does not execute document content, launch child commands, follow paths from the document, connect to a network service, or collect telemetry.

The CLI rejects duplicate keys, unknown fields, unsupported values, oversized documents, and output paths that equal the input. Atomic output replacement reduces partial-report risk. Reports can repeat user-supplied IDs, so review them before sharing.

A passing plan proves compatibility only under the supplied mathematical constraints. It does not authenticate care-label data or guarantee that a garment cannot be damaged.

# Selection research

Research date: 2026-08-30.

## Method

The selection pass first inventoried the local workspace and prior project memory, then searched GitHub and the public web with multiple phrases around laundry optimization, care labels, compatible batches, and machine scheduling. Search availability is not proof of absence, so the conclusion is a sampled differentiation claim rather than a claim that no related software exists.

## Rejected directions

- AI coding-agent handoff verification: Cortex, handover, agent-handoff, and evigate already cover evidence-backed continuity or claim verification.
- MCP least-privilege inference/firewalls: agentperms, mcp-gate, mcp-firewall, mcpwall, and tracewall already cover the core record/infer/enforce loop.
- CI failure fingerprinting: overlaps the local Trace Aviary and FlakeHarbor projects.

## Representative nearby products

| Project | Core job | Why Laundry Lattice is different |
| --- | --- | --- |
| [LaundryBuddy++](https://senior.ceng.metu.edu.tr/2025/LB%2B%2B/) | Mobile wardrobe, label scanning, compatible batches, outfit advice | Laundry Lattice is a small offline exact solver driven by explicit constraints and a real washer program list; it has no account, camera, wardrobe, or AI. |
| [Wardrobe](https://github.com/wardrobe-hq/wardrobe) | Self-hosted clothing and outfit catalog | It catalogs garments and outfits rather than proving a minimum compatible wash partition. |
| [Libre Closet](https://github.com/Lazztech/Libre-Closet) | Self-hosted wardrobe and outfit scheduling | Its washing metadata is part of wardrobe management; it does not expose an exact auditable batch optimizer. |
| [WashData](https://github.com/3dg1luk43/ha_washdata) | Home Assistant appliance-cycle detection and time estimation | It observes appliance telemetry after a load exists; Laundry Lattice plans the load before the machine starts. |
| [Lavo](https://getlavo.app/) | Commercial image-to-program recommendation | It infers garment care from photos; Laundry Lattice only applies declared constraints and reports exactly why a program fits. |

## Chosen gap

The sampled field has many wardrobe interfaces, care-label decoders, laundry-service systems, and appliance monitors. The chosen gap is a repository-friendly, zero-cloud, machine-specific optimizer that can prove the minimum number of loads within a published input limit and demonstrate honest blocked cases.

## Name check

GitHub repository-name search returned no repository named `laundry-lattice` at selection time. This is a name availability check, not a trademark clearance.

"""Deterministic report models and renderers."""

from __future__ import annotations

import json
from typing import Literal

from laundry_lattice import __version__
from laundry_lattice.solver import PlannedLoad, PlanResult

ReportFormat = Literal["terminal", "json", "markdown"]


def report_dict(result: PlanResult) -> dict[str, object]:
    garment_count = sum(len(load.item_ids) for load in result.loads) + len(result.blocked)
    return {
        "schema_version": 1,
        "tool_version": __version__,
        "status": "COMPLETE" if result.is_complete else "BLOCKED",
        "exact": result.exact,
        "summary": {
            "garment_count": garment_count,
            "load_count": len(result.loads),
            "total_cost": result.total_cost,
            "total_duration_min": result.total_duration_min,
        },
        "loads": [_load_dict(load) for load in result.loads],
        "blocked": [
            {"item_id": item.item_id, "reasons": list(item.reasons)} for item in result.blocked
        ],
    }


def render_report(result: PlanResult, report_format: ReportFormat) -> str:
    if report_format == "json":
        return json.dumps(report_dict(result), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if report_format == "markdown":
        return _markdown(result)
    return _terminal(result)


def _load_dict(load: PlannedLoad) -> dict[str, object]:
    return {
        "program_id": load.program_id,
        "item_ids": list(load.item_ids),
        "total_weight_g": load.total_weight_g,
        "capacity_g": load.capacity_g,
        "capacity_utilization_percent": round(load.total_weight_g / load.capacity_g * 100, 1),
        "selected_settings": {
            "temperature_c": load.temperature_c,
            "action": load.action,
            "spin_rpm": load.spin_rpm,
        },
        "compatible_bounds": {
            "temperature_range_c": list(load.temperature_range_c),
            "max_action": load.max_action,
            "max_spin_rpm": load.max_spin_rpm,
            "hygiene_group": load.hygiene_group,
            "colors": list(load.colors),
        },
        "duration_min": load.duration_min,
        "cost": load.cost,
    }


def _terminal(result: PlanResult) -> str:
    if not result.is_complete:
        lines = ["BLOCKED | no complete plan"]
        lines.extend(f"- {item.item_id}: {', '.join(item.reasons)}" for item in result.blocked)
        return "\n".join(lines) + "\n"

    garment_count = sum(len(load.item_ids) for load in result.loads)
    lines = [
        f"COMPLETE | exact optimum | {len(result.loads)} loads | {garment_count} garments",
        f"total cost={result.total_cost} | total duration={result.total_duration_min} min",
    ]
    for index, load in enumerate(result.loads, start=1):
        utilization = round(load.total_weight_g / load.capacity_g * 100, 1)
        lines.extend(
            (
                "",
                f"Load {index}: {load.program_id}",
                f"  items: {', '.join(load.item_ids)}",
                f"  weight: {load.total_weight_g:,} / {load.capacity_g:,} g ({utilization:.1f}%)",
                (f"  settings: {load.temperature_c} C, {load.action}, {load.spin_rpm} rpm"),
                (
                    f"  proof: {load.temperature_range_c[0]}-{load.temperature_range_c[1]} C, "
                    f"max {load.max_action}, max {load.max_spin_rpm} rpm, "
                    f"hygiene={load.hygiene_group}, colors={','.join(load.colors)}"
                ),
            )
        )
    return "\n".join(lines) + "\n"


def _markdown(result: PlanResult) -> str:
    lines = ["# Laundry Lattice plan", ""]
    if not result.is_complete:
        lines.extend(("**Status: BLOCKED** — no complete plan exists.", "", "## Blockers", ""))
        lines.extend(f"- `{item.item_id}`: {', '.join(item.reasons)}" for item in result.blocked)
        return "\n".join(lines) + "\n"

    garment_count = sum(len(load.item_ids) for load in result.loads)
    lines.extend(
        (
            "**Status: COMPLETE** — exact optimum under the declared constraints.",
            "",
            (
                f"Loads: **{len(result.loads)}** · Garments: **{garment_count}** · "
                f"Cost: **{result.total_cost}** · Duration: **{result.total_duration_min} min**"
            ),
        )
    )
    for index, load in enumerate(result.loads, start=1):
        utilization = round(load.total_weight_g / load.capacity_g * 100, 1)
        lines.extend(
            (
                "",
                f"## Load {index}: `{load.program_id}`",
                "",
                f"- Items: {', '.join(f'`{item}`' for item in load.item_ids)}",
                f"- Weight: {load.total_weight_g:,} / {load.capacity_g:,} g ({utilization:.1f}%)",
                (f"- Selected: {load.temperature_c} C, {load.action}, {load.spin_rpm} rpm"),
                (
                    f"- Compatible bounds: {load.temperature_range_c[0]}-"
                    f"{load.temperature_range_c[1]} C, max {load.max_action}, "
                    f"max {load.max_spin_rpm} rpm"
                ),
                f"- Separation: hygiene `{load.hygiene_group}`; colors {', '.join(load.colors)}",
            )
        )
    lines.extend(("", "_Exact within the documented 20-garment input limit._"))
    return "\n".join(lines) + "\n"

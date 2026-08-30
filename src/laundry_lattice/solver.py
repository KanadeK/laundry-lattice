"""Exact laundry-load optimization over validated domain models."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

from laundry_lattice.model import Action, Garment, PlanInput, Program

_ACTION_RANK: dict[Action, int] = {
    "delicate": 0,
    "permanent_press": 1,
    "normal": 2,
}
_ACTIONS_BY_RANK: tuple[Action, ...] = ("delicate", "permanent_press", "normal")
_REASON_ORDER = (
    "MACHINE_WASH_FORBIDDEN",
    "ITEM_OVER_CAPACITY",
    "TEMPERATURE_UNSUPPORTED",
    "ACTION_TOO_STRONG",
    "SPIN_TOO_FAST",
)


@dataclass(frozen=True, slots=True)
class PlannedLoad:
    program_id: str
    item_ids: tuple[str, ...]
    total_weight_g: int
    capacity_g: int
    temperature_c: int
    action: Action
    spin_rpm: int
    duration_min: int
    cost: int
    temperature_range_c: tuple[int, int]
    max_action: Action
    max_spin_rpm: int
    hygiene_group: str
    colors: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class BlockedItem:
    item_id: str
    reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class PlanResult:
    loads: tuple[PlannedLoad, ...]
    blocked: tuple[BlockedItem, ...]
    garment_count: int
    exact: bool = True

    @property
    def is_complete(self) -> bool:
        return not self.blocked

    @property
    def total_cost(self) -> int:
        return sum(load.cost for load in self.loads)

    @property
    def total_duration_min(self) -> int:
        return sum(load.duration_min for load in self.loads)


@dataclass(frozen=True, slots=True)
class _Candidate:
    mask: int
    program: Program
    garments: tuple[Garment, ...]


def program_rejection_reasons(garment: Garment, program: Program) -> tuple[str, ...]:
    """Return stable reason codes for one garment/program mismatch."""

    reasons: list[str] = []
    if not garment.machine_wash:
        reasons.append("MACHINE_WASH_FORBIDDEN")
    if garment.weight_g > program.capacity_g:
        reasons.append("ITEM_OVER_CAPACITY")
    if not garment.min_temperature_c <= program.temperature_c <= garment.max_temperature_c:
        reasons.append("TEMPERATURE_UNSUPPORTED")
    if _ACTION_RANK[program.action] > _ACTION_RANK[garment.max_action]:
        reasons.append("ACTION_TOO_STRONG")
    if program.spin_rpm > garment.max_spin_rpm:
        reasons.append("SPIN_TOO_FAST")
    return tuple(reasons)


def solve(plan: PlanInput) -> PlanResult:
    """Return the exact lexicographic optimum for a validated plan input."""

    blocked = _blocked_items(plan)
    if blocked:
        return PlanResult(loads=(), blocked=blocked, garment_count=len(plan.garments))

    full_mask = (1 << len(plan.garments)) - 1
    complete_load = _candidate_for_mask(full_mask, plan)
    if complete_load is not None:
        return PlanResult(
            loads=(_planned_load(complete_load),),
            blocked=(),
            garment_count=len(plan.garments),
        )

    candidates_by_anchor: list[list[_Candidate]] = [[] for _ in plan.garments]
    for mask in range(1, full_mask + 1):
        candidate = _candidate_for_mask(mask, plan)
        if candidate is not None:
            anchor = (mask & -mask).bit_length() - 1
            candidates_by_anchor[anchor].append(candidate)
    for candidates in candidates_by_anchor:
        candidates.sort(key=_candidate_order)

    @cache
    def visit(remaining: int) -> tuple[_Candidate, ...] | None:
        if remaining == 0:
            return ()
        anchor = (remaining & -remaining).bit_length() - 1
        best: tuple[_Candidate, ...] | None = None
        for candidate in candidates_by_anchor[anchor]:
            if candidate.mask & remaining != candidate.mask:
                continue
            tail = visit(remaining ^ candidate.mask)
            if tail is None:
                continue
            option = tuple(sorted((candidate, *tail), key=_candidate_signature))
            if best is None or _plan_order(option) < _plan_order(best):
                best = option
        return best

    optimum = visit(full_mask)
    if optimum is None:  # Singletons guarantee reachability after blocker detection.
        raise RuntimeError("validated garments unexpectedly have no complete partition")
    loads = tuple(_planned_load(candidate) for candidate in optimum)
    return PlanResult(loads=loads, blocked=(), garment_count=len(plan.garments))


def _blocked_items(plan: PlanInput) -> tuple[BlockedItem, ...]:
    blocked: list[BlockedItem] = []
    for garment in plan.garments:
        failures = [program_rejection_reasons(garment, program) for program in plan.programs]
        if any(not reasons for reasons in failures):
            continue
        present = {reason for reasons in failures for reason in reasons}
        reasons = tuple(reason for reason in _REASON_ORDER if reason in present)
        blocked.append(BlockedItem(item_id=garment.id, reasons=reasons))
    return tuple(sorted(blocked, key=lambda item: item.item_id))


def _candidate_for_mask(mask: int, plan: PlanInput) -> _Candidate | None:
    garments = tuple(garment for index, garment in enumerate(plan.garments) if mask & (1 << index))
    if len({garment.hygiene_group for garment in garments}) != 1:
        return None
    colors = {garment.color for garment in garments}
    if any(garment.bleed_risk == "high" for garment in garments) and len(colors) != 1:
        return None
    total_weight = sum(garment.weight_g for garment in garments)
    compatible = [
        program
        for program in plan.programs
        if total_weight <= program.capacity_g
        and all(not program_rejection_reasons(garment, program) for garment in garments)
    ]
    if not compatible:
        return None
    selected = min(compatible, key=lambda item: (item.cost, item.duration_min, item.id))
    return _Candidate(mask=mask, program=selected, garments=garments)


def _candidate_signature(candidate: _Candidate) -> tuple[tuple[str, ...], str]:
    return tuple(sorted(garment.id for garment in candidate.garments)), candidate.program.id


def _candidate_order(candidate: _Candidate) -> tuple[int, int, int, tuple[str, ...], str]:
    item_ids, program_id = _candidate_signature(candidate)
    return (
        -len(candidate.garments),
        candidate.program.cost,
        candidate.program.duration_min,
        item_ids,
        program_id,
    )


def _plan_order(
    candidates: tuple[_Candidate, ...],
) -> tuple[int, int, int, tuple[tuple[tuple[str, ...], str], ...]]:
    return (
        len(candidates),
        sum(candidate.program.cost for candidate in candidates),
        sum(candidate.program.duration_min for candidate in candidates),
        tuple(_candidate_signature(candidate) for candidate in candidates),
    )


def _planned_load(candidate: _Candidate) -> PlannedLoad:
    garments = candidate.garments
    program = candidate.program
    maximum_action_rank = min(_ACTION_RANK[garment.max_action] for garment in garments)
    return PlannedLoad(
        program_id=program.id,
        item_ids=tuple(sorted(garment.id for garment in garments)),
        total_weight_g=sum(garment.weight_g for garment in garments),
        capacity_g=program.capacity_g,
        temperature_c=program.temperature_c,
        action=program.action,
        spin_rpm=program.spin_rpm,
        duration_min=program.duration_min,
        cost=program.cost,
        temperature_range_c=(
            max(garment.min_temperature_c for garment in garments),
            min(garment.max_temperature_c for garment in garments),
        ),
        max_action=_ACTIONS_BY_RANK[maximum_action_rank],
        max_spin_rpm=min(garment.max_spin_rpm for garment in garments),
        hygiene_group=garments[0].hygiene_group,
        colors=tuple(sorted({garment.color for garment in garments})),
    )

from __future__ import annotations

from laundry_lattice.model import Garment, PlanInput, Program
from laundry_lattice.solver import program_rejection_reasons, solve


def program(
    identifier: str,
    *,
    capacity_g: int = 10_000,
    temperature_c: int = 30,
    action: str = "normal",
    spin_rpm: int = 1_000,
    duration_min: int = 60,
    cost: int = 1,
) -> Program:
    return Program(
        id=identifier,
        capacity_g=capacity_g,
        temperature_c=temperature_c,
        action=action,  # type: ignore[arg-type]
        spin_rpm=spin_rpm,
        duration_min=duration_min,
        cost=cost,
    )


def garment(
    identifier: str,
    *,
    weight_g: int,
    machine_wash: bool = True,
    min_temperature_c: int = 20,
    max_temperature_c: int = 40,
    max_action: str = "normal",
    max_spin_rpm: int = 1_200,
    color: str = "mixed",
    bleed_risk: str = "low",
    hygiene_group: str = "everyday",
) -> Garment:
    return Garment(
        id=identifier,
        weight_g=weight_g,
        machine_wash=machine_wash,
        min_temperature_c=min_temperature_c,
        max_temperature_c=max_temperature_c,
        max_action=max_action,  # type: ignore[arg-type]
        max_spin_rpm=max_spin_rpm,
        color=color,
        bleed_risk=bleed_risk,  # type: ignore[arg-type]
        hygiene_group=hygiene_group,
    )


def test_program_rejection_reasons_name_every_violated_bound() -> None:
    item = garment(
        "silk-scarf",
        weight_g=200,
        machine_wash=False,
        min_temperature_c=40,
        max_temperature_c=50,
        max_action="delicate",
        max_spin_rpm=400,
    )
    harsh = program(
        "hot-normal",
        capacity_g=100,
        temperature_c=60,
        action="normal",
        spin_rpm=1_400,
    )

    assert program_rejection_reasons(item, harsh) == (
        "MACHINE_WASH_FORBIDDEN",
        "ITEM_OVER_CAPACITY",
        "TEMPERATURE_UNSUPPORTED",
        "ACTION_TOO_STRONG",
        "SPIN_TOO_FAST",
    )


def test_solver_finds_exact_two_load_partition_instead_of_three() -> None:
    plan = PlanInput(
        schema_version=1,
        programs=(program("daily", capacity_g=10_000),),
        garments=(
            garment("a-heavy", weight_g=6_000),
            garment("b-heavy", weight_g=6_000),
            garment("c-light", weight_g=4_000),
            garment("d-light", weight_g=4_000),
        ),
    )

    result = solve(plan)

    assert result.is_complete is True
    assert result.exact is True
    assert len(result.loads) == 2
    assert [load.total_weight_g for load in result.loads] == [10_000, 10_000]
    assert {load.item_ids for load in result.loads} == {
        ("a-heavy", "c-light"),
        ("b-heavy", "d-light"),
    }


def test_solver_uses_cost_then_duration_then_id_as_stable_tie_breakers() -> None:
    plan = PlanInput(
        schema_version=1,
        programs=(
            program("z-slow", duration_min=70, cost=1),
            program("b-fast", duration_min=50, cost=1),
            program("a-fast", duration_min=50, cost=1),
            program("cheap-but-hot", temperature_c=60, cost=0),
        ),
        garments=(garment("shirt", weight_g=300),),
    )

    result = solve(plan)

    assert result.loads[0].program_id == "a-fast"
    assert result.total_cost == 1
    assert result.total_duration_min == 50


def test_solver_accepts_twenty_garments_when_one_load_is_optimal() -> None:
    plan = PlanInput(
        schema_version=1,
        programs=(program("large", capacity_g=20_000),),
        garments=tuple(garment(f"item-{index:02}", weight_g=500) for index in range(20)),
    )

    result = solve(plan)

    assert result.is_complete is True
    assert len(result.loads) == 1
    assert result.loads[0].total_weight_g == 10_000


def test_solver_separates_hygiene_groups_and_high_bleed_colors() -> None:
    plan = PlanInput(
        schema_version=1,
        programs=(program("daily"),),
        garments=(
            garment("dark-new", weight_g=300, color="dark", bleed_risk="high"),
            garment("dark-old", weight_g=300, color="dark"),
            garment("white", weight_g=300, color="white"),
            garment("pet-bed", weight_g=300, color="dark", hygiene_group="pet"),
        ),
    )

    result = solve(plan)

    assert len(result.loads) == 3
    assert next(load for load in result.loads if "pet-bed" in load.item_ids).item_ids == (
        "pet-bed",
    )
    bleed_load = next(load for load in result.loads if "dark-new" in load.item_ids)
    assert bleed_load.colors == ("dark",)


def test_solver_returns_blockers_without_a_partial_plan() -> None:
    plan = PlanInput(
        schema_version=1,
        programs=(program("daily", temperature_c=30),),
        garments=(
            garment("shirt", weight_g=300),
            garment(
                "sanitize-cloth",
                weight_g=100,
                min_temperature_c=60,
                max_temperature_c=90,
            ),
        ),
    )

    result = solve(plan)

    assert result.is_complete is False
    assert result.garment_count == 2
    assert result.loads == ()
    assert result.blocked[0].item_id == "sanitize-cloth"
    assert result.blocked[0].reasons == ("TEMPERATURE_UNSUPPORTED",)


def test_load_records_the_intersection_that_proves_program_compatibility() -> None:
    plan = PlanInput(
        schema_version=1,
        programs=(program("gentle-30", action="delicate", spin_rpm=600),),
        garments=(
            garment(
                "blouse",
                weight_g=200,
                min_temperature_c=20,
                max_temperature_c=30,
                max_action="delicate",
                max_spin_rpm=800,
            ),
            garment(
                "scarf",
                weight_g=100,
                min_temperature_c=30,
                max_temperature_c=40,
                max_action="permanent_press",
                max_spin_rpm=600,
            ),
        ),
    )

    result = solve(plan)
    load = result.loads[0]

    assert load.temperature_range_c == (30, 30)
    assert load.max_action == "delicate"
    assert load.max_spin_rpm == 600
    assert load.hygiene_group == "everyday"
    assert load.colors == ("mixed",)

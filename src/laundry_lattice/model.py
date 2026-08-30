"""Validated input models for Laundry Lattice."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Literal, cast

Action = Literal["delicate", "permanent_press", "normal"]
BleedRisk = Literal["low", "high"]

_ACTIONS = ("delicate", "permanent_press", "normal")
_BLEED_RISKS = ("low", "high")
_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
_ROOT_FIELDS = frozenset({"schema_version", "programs", "garments"})
_PROGRAM_FIELDS = frozenset(
    {
        "id",
        "capacity_g",
        "temperature_c",
        "action",
        "spin_rpm",
        "duration_min",
        "cost",
    }
)
_GARMENT_FIELDS = frozenset(
    {
        "id",
        "weight_g",
        "machine_wash",
        "min_temperature_c",
        "max_temperature_c",
        "max_action",
        "max_spin_rpm",
        "color",
        "bleed_risk",
        "hygiene_group",
    }
)


class InputError(ValueError):
    """Raised when an external plan document violates the v1 contract."""


@dataclass(frozen=True, slots=True)
class Program:
    id: str
    capacity_g: int
    temperature_c: int
    action: Action
    spin_rpm: int
    duration_min: int
    cost: int


@dataclass(frozen=True, slots=True)
class Garment:
    id: str
    weight_g: int
    machine_wash: bool
    min_temperature_c: int
    max_temperature_c: int
    max_action: Action
    max_spin_rpm: int
    color: str
    bleed_risk: BleedRisk
    hygiene_group: str


@dataclass(frozen=True, slots=True)
class PlanInput:
    schema_version: int
    programs: tuple[Program, ...]
    garments: tuple[Garment, ...]


def _object_without_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate key: {key}")
        result[key] = value
    return result


def load_plan_text(raw: str) -> PlanInput:
    """Parse one JSON string and validate it as a v1 plan document."""

    try:
        value = json.loads(raw, object_pairs_hook=_object_without_duplicates)
    except InputError:
        raise
    except json.JSONDecodeError as error:
        raise InputError(f"invalid JSON at line {error.lineno}, column {error.colno}") from error
    return parse_document(value)


def parse_document(value: object) -> PlanInput:
    """Validate a decoded JSON-compatible object."""

    root = _object(value, "document")
    _reject_unknown(root, _ROOT_FIELDS, "document")

    schema_version = _integer(_required(root, "schema_version", "document"), "schema_version")
    if schema_version != 1:
        raise InputError("schema_version must be 1")

    raw_programs = _list(_required(root, "programs", "document"), "programs")
    if not 1 <= len(raw_programs) <= 32:
        raise InputError("programs must contain between 1 and 32 items")
    programs = tuple(_parse_program(item, index) for index, item in enumerate(raw_programs))
    _reject_duplicate_ids("program", [program.id for program in programs])

    raw_garments = _list(_required(root, "garments", "document"), "garments")
    if not 1 <= len(raw_garments) <= 20:
        raise InputError("garments must contain between 1 and 20 items")
    garments = tuple(_parse_garment(item, index) for index, item in enumerate(raw_garments))
    _reject_duplicate_ids("garment", [garment.id for garment in garments])

    return PlanInput(schema_version=schema_version, programs=programs, garments=garments)


def _parse_program(value: object, index: int) -> Program:
    path = f"programs[{index}]"
    item = _object(value, path)
    _reject_unknown(item, _PROGRAM_FIELDS, path)
    return Program(
        id=_identifier(_required(item, "id", path), f"{path}.id"),
        capacity_g=_bounded_integer(item, "capacity_g", path, 1, 100_000),
        temperature_c=_bounded_integer(item, "temperature_c", path, 0, 95),
        action=cast(Action, _choice(item, "action", path, _ACTIONS)),
        spin_rpm=_bounded_integer(item, "spin_rpm", path, 0, 2_000),
        duration_min=_bounded_integer(item, "duration_min", path, 1, 1_440),
        cost=_bounded_integer(item, "cost", path, 0, 1_000_000),
    )


def _parse_garment(value: object, index: int) -> Garment:
    path = f"garments[{index}]"
    item = _object(value, path)
    _reject_unknown(item, _GARMENT_FIELDS, path)
    minimum = _bounded_integer(item, "min_temperature_c", path, 0, 95)
    maximum = _bounded_integer(item, "max_temperature_c", path, 0, 95)
    if minimum > maximum:
        raise InputError(f"{path}: minimum temperature exceeds maximum")
    machine_wash = _required(item, "machine_wash", path)
    if type(machine_wash) is not bool:
        raise InputError(f"{path}.machine_wash must be a boolean")
    return Garment(
        id=_identifier(_required(item, "id", path), f"{path}.id"),
        weight_g=_bounded_integer(item, "weight_g", path, 1, 100_000),
        machine_wash=machine_wash,
        min_temperature_c=minimum,
        max_temperature_c=maximum,
        max_action=cast(Action, _choice(item, "max_action", path, _ACTIONS)),
        max_spin_rpm=_bounded_integer(item, "max_spin_rpm", path, 0, 2_000),
        color=_identifier(_required(item, "color", path), f"{path}.color"),
        bleed_risk=cast(BleedRisk, _choice(item, "bleed_risk", path, _BLEED_RISKS)),
        hygiene_group=_identifier(_required(item, "hygiene_group", path), f"{path}.hygiene_group"),
    )


def _object(value: object, path: str) -> dict[str, object]:
    if not isinstance(value, dict):
        if path == "document":
            raise InputError("document must be a JSON object")
        raise InputError(f"{path} must be a JSON object")
    if any(not isinstance(key, str) for key in value):
        raise InputError(f"{path} has a non-string field name")
    return cast(dict[str, object], value)


def _list(value: object, path: str) -> list[object]:
    if not isinstance(value, list):
        raise InputError(f"{path} must be an array")
    return value


def _reject_unknown(item: dict[str, object], allowed: frozenset[str], path: str) -> None:
    unknown = sorted(set(item) - allowed)
    if unknown:
        raise InputError(f"{path}: unknown field: {unknown[0]}")


def _required(item: dict[str, object], field: str, path: str) -> object:
    if field not in item:
        raise InputError(f"{path}: missing field: {field}")
    return item[field]


def _integer(value: object, path: str) -> int:
    if type(value) is not int:
        raise InputError(f"{path} must be an integer")
    return value


def _bounded_integer(
    item: dict[str, object], field: str, path: str, minimum: int, maximum: int
) -> int:
    value = _integer(_required(item, field, path), f"{path}.{field}")
    if not minimum <= value <= maximum:
        raise InputError(f"{path}.{field} must be between {minimum} and {maximum}")
    return value


def _identifier(value: object, path: str) -> str:
    if not isinstance(value, str) or _ID_PATTERN.fullmatch(value) is None:
        raise InputError(f"{path} must match {_ID_PATTERN.pattern}")
    return value


def _choice(item: dict[str, object], field: str, path: str, choices: tuple[str, ...]) -> str:
    value = _required(item, field, path)
    if not isinstance(value, str) or value not in choices:
        raise InputError(f"{path}.{field} must be one of: {', '.join(choices)}")
    return value


def _reject_duplicate_ids(kind: str, identifiers: list[str]) -> None:
    seen: set[str] = set()
    for identifier in identifiers:
        if identifier in seen:
            raise InputError(f"duplicate {kind} id: {identifier}")
        seen.add(identifier)

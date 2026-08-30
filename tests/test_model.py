from __future__ import annotations

import json

import pytest

from laundry_lattice.model import InputError, load_plan_text, parse_document


def valid_document() -> dict[str, object]:
    return {
        "schema_version": 1,
        "programs": [
            {
                "id": "mixed-30",
                "capacity_g": 6000,
                "temperature_c": 30,
                "action": "normal",
                "spin_rpm": 1000,
                "duration_min": 70,
                "cost": 2,
            }
        ],
        "garments": [
            {
                "id": "blue-shirt",
                "weight_g": 250,
                "machine_wash": True,
                "min_temperature_c": 20,
                "max_temperature_c": 40,
                "max_action": "normal",
                "max_spin_rpm": 1200,
                "color": "dark",
                "bleed_risk": "low",
                "hygiene_group": "everyday",
            }
        ],
    }


def test_parse_document_builds_immutable_domain_model() -> None:
    parsed = parse_document(valid_document())

    assert parsed.schema_version == 1
    assert parsed.programs[0].id == "mixed-30"
    assert parsed.garments[0].max_temperature_c == 40
    with pytest.raises(AttributeError):
        parsed.programs[0].cost = 9  # type: ignore[misc]


def test_load_plan_text_rejects_duplicate_json_keys() -> None:
    raw = '{"schema_version":1,"schema_version":1,"programs":[],"garments":[]}'

    with pytest.raises(InputError, match="duplicate key: schema_version"):
        load_plan_text(raw)


def test_parse_document_rejects_unknown_fields() -> None:
    document = valid_document()
    garment = document["garments"][0]  # type: ignore[index]
    garment["fabric_guess"] = "cotton"

    with pytest.raises(InputError, match=r"garments\[0\].*unknown field: fabric_guess"):
        parse_document(document)


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("schema_version",), 2, "schema_version must be 1"),
        (("programs", 0, "capacity_g"), 0, "capacity_g must be between 1 and 100000"),
        (("garments", 0, "machine_wash"), 1, "machine_wash must be a boolean"),
        (("garments", 0, "max_action"), "violent", "max_action must be one of"),
        (("garments", 0, "min_temperature_c"), 70, "minimum temperature exceeds maximum"),
    ],
)
def test_parse_document_rejects_invalid_boundary_values(
    path: tuple[str | int, ...], value: object, message: str
) -> None:
    document = valid_document()
    target: object = document
    for part in path[:-1]:
        target = target[part]  # type: ignore[index]
    target[path[-1]] = value  # type: ignore[index]

    with pytest.raises(InputError, match=message):
        parse_document(document)


def test_parse_document_rejects_duplicate_ids() -> None:
    document = valid_document()
    document["garments"] = [
        document["garments"][0],  # type: ignore[index]
        dict(document["garments"][0]),  # type: ignore[index]
    ]

    with pytest.raises(InputError, match="duplicate garment id: blue-shirt"):
        parse_document(document)


def test_parse_document_rejects_more_than_twenty_garments() -> None:
    document = valid_document()
    base = document["garments"][0]  # type: ignore[index]
    document["garments"] = [dict(base, id=f"item-{index}") for index in range(21)]

    with pytest.raises(InputError, match="garments must contain between 1 and 20 items"):
        parse_document(document)


def test_load_plan_text_rejects_non_object_root() -> None:
    with pytest.raises(InputError, match="document must be a JSON object"):
        load_plan_text(json.dumps(["not", "an", "object"]))

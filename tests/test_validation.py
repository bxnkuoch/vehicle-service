from decimal import Decimal

import pytest

from validation import validate_vehicle


def valid_vehicle(**overrides):
    vehicle = {
        "vin": "1HGCM82633A004352",
        "manufacturer_name": "Honda",
        "description": "Silver sedan",
        "horse_power": 240,
        "model_name": "Accord",
        "model_year": 2003,
        "purchase_price": Decimal("12500.50"),
        "fuel_type": "Gasoline",
    }
    vehicle.update(overrides)
    return vehicle


def error_fields(errors):
    return [e["field"] for e in errors]


def test_valid_vehicle_is_cleaned_up():
    clean, errors = validate_vehicle(
        valid_vehicle(vin="abc123", model_name="  Accord ", purchase_price=15000)
    )
    assert errors == []
    assert clean["vin"] == "ABC123"
    assert clean["model_name"] == "Accord"
    assert clean["purchase_price"] == "15000.00"


def test_every_missing_field_is_reported():
    _, errors = validate_vehicle({})
    assert sorted(error_fields(errors)) == sorted(valid_vehicle())
    assert all(e["message"] == "is required" for e in errors)


def test_unknown_fields_are_rejected():
    _, errors = validate_vehicle(valid_vehicle(horsepower=240))
    assert errors == [{"field": "horsepower", "message": "is not a recognized field"}]


@pytest.mark.parametrize(
    "field, value",
    [
        ("vin", "ABC\n"),
        ("vin", "A" * 18),
        ("manufacturer_name", 42),
        ("fuel_type", "   "),
        ("description", "\ud800"),  # half a Unicode character
        ("horse_power", 0),
        ("horse_power", "240"),
        ("horse_power", True),
        ("horse_power", 2**63),
        ("model_year", 3000),
        ("purchase_price", "abc"),
        ("purchase_price", True),
        ("purchase_price", "NaN"),
        ("purchase_price", Decimal("-1")),
        ("purchase_price", Decimal("1.005")),
        ("purchase_price", "1e999999999"),
    ],
)
def test_bad_values_are_rejected(field, value):
    _, errors = validate_vehicle(valid_vehicle(**{field: value}))
    assert error_fields(errors) == [field]

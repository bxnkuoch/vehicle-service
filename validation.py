import datetime
import re
from decimal import Decimal, InvalidOperation

MAX_INTEGER = 2**63 - 1  # the largest integer SQLite can store


def check_vin(value):
    # Modern VINs are exactly 17 characters, but cars built before 1981 used
    # shorter formats, so we accept 1 to 17 letters or digits.
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z0-9]{1,17}", value):
        raise ValueError("must be 1 to 17 letters or digits")
    return value.upper()


def check_text(value):
    if not isinstance(value, str):
        raise ValueError("must be a string")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("must be valid Unicode text") from None
    if not value.strip():
        raise ValueError("must not be blank")
    return value.strip()


def check_model_year(value):
    check_integer(value)
    # Next year's models go on sale early, so next year is allowed too.
    next_year = datetime.date.today().year + 1
    if value > next_year:
        raise ValueError(f"must be {next_year} or earlier")
    return value


def check_integer(value):
    # In Python, True counts as the integer 1, so rule booleans out.
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError("must be an integer")
    if value < 1:
        raise ValueError("must be 1 or more")
    if value > MAX_INTEGER:
        raise ValueError("is too large")
    return value


def check_price(value):
    if isinstance(value, bool) or not isinstance(value, (int, str, Decimal)):
        raise ValueError("must be a number")
    try:
        price = Decimal(value)
    except InvalidOperation:
        raise ValueError("must be a number") from None
    if not price.is_finite():
        raise ValueError("must be a number")
    if price < 0:
        raise ValueError("must not be negative")
    # Stop short inputs like 1e999999999 from expanding into a billion digits.
    if price.adjusted() >= 100:
        raise ValueError("is too large")
    if price.as_tuple().exponent < -2:
        raise ValueError("must have at most 2 decimal places")
    return f"{price:.2f}"


CHECKS = {
    "vin": check_vin,
    "manufacturer_name": check_text,
    "description": check_text,
    "horse_power": check_integer,
    "model_name": check_text,
    "model_year": check_model_year,
    "purchase_price": check_price,
    "fuel_type": check_text,
}


def validate_vehicle(data, require_vin=True):
    clean = {}
    errors = []

    for field in data:
        if field not in CHECKS:
            errors.append({"field": field, "message": "is not a recognized field"})

    for field, check in CHECKS.items():
        if field == "vin" and "vin" not in data and not require_vin:
            continue
        value = data.get(field)
        if value is None:
            errors.append({"field": field, "message": "is required"})
            continue
        try:
            clean[field] = check(value)
        except ValueError as error:
            errors.append({"field": field, "message": str(error)})

    return clean, errors

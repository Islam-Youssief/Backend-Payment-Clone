import decimal

MINOR_UNITS_PER_MAJOR = 100


def to_minor_units(amount) -> int:
    """Convert a major-unit amount (e.g. 19.99) to integer minor units (1999) without float error."""
    minor_units = decimal.Decimal(str(amount)) * MINOR_UNITS_PER_MAJOR
    return int(minor_units.quantize(decimal.Decimal(1), rounding=decimal.ROUND_HALF_UP))


def to_major_units(minor_units: int) -> float:
    return float(decimal.Decimal(minor_units) / MINOR_UNITS_PER_MAJOR)

from decimal import ROUND_HALF_EVEN, Decimal

CENT = Decimal("0.01")


def to_cents(value: Decimal) -> Decimal:
    """Round a money amount to whole cents, using banker's rounding."""
    return value.quantize(CENT, rounding=ROUND_HALF_EVEN)


def parse_money(text: str) -> Decimal:
    return to_cents(Decimal(text))

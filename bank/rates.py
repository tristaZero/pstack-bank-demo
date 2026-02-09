from decimal import Decimal

# Savings rate sheet. The whole balance earns the rate of the tier it falls in.
# (upper limit, exclusive; annual rate). None means no upper limit.
SAVINGS_TIERS: list[tuple[Decimal | None, Decimal]] = [
    (Decimal("10000.00"), Decimal("0.0300")),
    (Decimal("100000.00"), Decimal("0.0400")),
    (None, Decimal("0.0450")),
]


def annual_rate(balance: Decimal) -> Decimal:
    for upper, rate in SAVINGS_TIERS:
        if upper is None or balance < upper:
            return rate
    raise AssertionError("rate sheet has no open-ended tier")

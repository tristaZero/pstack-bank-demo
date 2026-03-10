from datetime import date
from decimal import Decimal

from bank.models import LedgerEntry
from bank.reports import largest_outflows

D = date(2026, 3, 1)


def test_largest_outflows():
    entries = [
        LedgerEntry(1, "A", D, Decimal("-30.00"), "transfer", "r1"),
        LedgerEntry(2, "B", D, Decimal("-50.00"), "transfer", "r2"),
        LedgerEntry(3, "A", D, Decimal("-40.00"), "transfer", "r3"),
        LedgerEntry(4, "C", D, Decimal("100.00"), "deposit", "r4"),
    ]
    assert largest_outflows(entries, n=2) == [("A", Decimal("70.00")), ("B", Decimal("50.00"))]

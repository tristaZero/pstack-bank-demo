from decimal import Decimal

from bank.models import LedgerEntry


def largest_outflows(entries: list[LedgerEntry], n: int = 10) -> list[tuple[str, Decimal]]:
    """Compliance report: the n accounts with the most money going out, largest first."""
    totals: dict[str, Decimal] = {}
    for entry in entries:
        out = -entry.amount if entry.amount < 0 else Decimal("0")
        totals[entry.account_id] = totals.get(entry.account_id, Decimal("0")) + out
    outflows = [(account_id, total) for account_id, total in totals.items() if total > 0]
    outflows.sort(key=lambda t: t[1], reverse=True)
    return outflows[:n]

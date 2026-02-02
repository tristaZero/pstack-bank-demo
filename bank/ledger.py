from datetime import date
from decimal import Decimal
from itertools import count

from bank.models import Account, LedgerEntry


class Ledger:
    """Append-only record of every balance change.

    Posting is idempotent by reference: a retried job that posts the same
    reference twice changes nothing the second time.
    """

    def __init__(self) -> None:
        self.entries: list[LedgerEntry] = []
        self._references: set[str] = set()
        self._ids = count(1)

    def post(self, account: Account, day: date, amount: Decimal, kind: str, reference: str) -> bool:
        if reference in self._references:
            return False
        self._references.add(reference)
        account.balance += amount
        self.entries.append(LedgerEntry(next(self._ids), account.account_id, day, amount, kind, reference))
        return True

    def entries_for(self, account_id: str, start: date, end: date) -> list[LedgerEntry]:
        """Entries for one account with start <= day <= end."""
        return [e for e in self.entries if e.account_id == account_id and start <= e.day <= end]

    def balance_as_of(self, account_id: str, day: date) -> Decimal:
        """Balance at the end of the given day, rebuilt from the ledger."""
        return sum((e.amount for e in self.entries if e.account_id == account_id and e.day <= day), Decimal("0.00"))

    def total_for(self, account_id: str) -> Decimal:
        return sum((e.amount for e in self.entries if e.account_id == account_id), Decimal("0.00"))

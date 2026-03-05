import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from bank.bank import Bank
from bank.models import LedgerEntry


@dataclass
class Statement:
    account_id: str
    owner: str
    start: date
    end: date
    opening_balance: Decimal
    entries: list[LedgerEntry]
    closing_balance: Decimal

    def render(self) -> str:
        lines = [f"Statement {self.account_id} ({self.owner}) {self.start} to {self.end}",
                 f"  Opening balance {self.opening_balance:>12}"]
        lines += [f"  {e.day}  {e.kind:<10} {e.amount:>12}" for e in self.entries]
        lines.append(f"  Closing balance {self.closing_balance:>12}")
        return "\n".join(lines)


def monthly_statement(bank: Bank, account_id: str, year: int, month: int) -> Statement:
    account = bank.get(account_id)
    start = date(year, month, 1)
    end = date(year, month, calendar.monthrange(year, month)[1])
    opening = bank.ledger.balance_as_of(account_id, start - timedelta(days=1))
    entries = bank.ledger.entries_for(account_id, start, end)
    closing = opening + sum((e.amount for e in entries), Decimal("0.00"))
    return Statement(account_id, account.owner, start, end, opening, entries, closing)

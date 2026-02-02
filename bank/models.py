from dataclasses import dataclass
from datetime import date
from decimal import Decimal

CHECKING = "checking"
SAVINGS = "savings"


@dataclass
class Account:
    account_id: str
    owner: str
    kind: str
    balance: Decimal = Decimal("0.00")
    # Interest earned but not yet paid. Kept unrounded; rounded once at month-end posting.
    accrued_interest: Decimal = Decimal("0")
    frozen: bool = False


@dataclass(frozen=True)
class LedgerEntry:
    entry_id: int
    account_id: str
    day: date
    amount: Decimal  # positive = money in, negative = money out
    kind: str  # deposit, withdrawal, transfer, interest, fee, opening
    reference: str

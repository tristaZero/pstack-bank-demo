from datetime import date
from decimal import Decimal

from bank.bank import Bank
from bank.models import CHECKING

MONTHLY_FEE = Decimal("12.00")
FEE_WAIVER_BALANCE = Decimal("1500.00")


def charge_monthly_fees(bank: Bank, month_end: date) -> None:
    """Checking accounts below the waiver balance pay a monthly maintenance fee."""
    for account in bank.accounts_of_kind(CHECKING):
        if account.frozen or account.balance >= FEE_WAIVER_BALANCE:
            continue
        fee = min(MONTHLY_FEE, account.balance)
        if fee > 0:
            bank.ledger.post(account, month_end, -fee, "fee", f"FEE-{account.account_id}-{month_end:%Y%m}")

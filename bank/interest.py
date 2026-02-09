import calendar
from datetime import date
from decimal import Decimal

from bank.bank import Bank
from bank.models import SAVINGS
from bank.money import to_cents
from bank.rates import annual_rate


def days_in_year(year: int) -> int:
    return 366 if calendar.isleap(year) else 365


def daily_interest(balance: Decimal, day: date) -> Decimal:
    """One day of interest on a balance, unrounded (actual/actual day count)."""
    if balance <= 0:
        return Decimal("0")
    return balance * annual_rate(balance) / days_in_year(day.year)


def accrue_day(bank: Bank, day: date) -> None:
    """Add one day of interest to every savings account's accrued (unpaid) interest."""
    for account in bank.accounts_of_kind(SAVINGS):
        account.accrued_interest += daily_interest(account.balance, day)


def post_monthly_interest(bank: Bank, month_end: date) -> None:
    """Pay out the month's accrued interest, rounded once to cents."""
    for account in bank.accounts_of_kind(SAVINGS):
        amount = to_cents(account.accrued_interest)
        if amount > 0:
            bank.ledger.post(account, month_end, amount, "interest", f"INT-{account.account_id}-{month_end:%Y%m}")
        account.accrued_interest = Decimal("0")

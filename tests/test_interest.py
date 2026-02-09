from datetime import date
from decimal import Decimal

from bank.interest import accrue_day, daily_interest, days_in_year, post_monthly_interest
from bank.rates import annual_rate


def test_rate_tiers():
    assert annual_rate(Decimal("9999.99")) == Decimal("0.0300")
    assert annual_rate(Decimal("10000.00")) == Decimal("0.0400")
    assert annual_rate(Decimal("250000.00")) == Decimal("0.0450")


def test_days_in_year():
    assert days_in_year(2026) == 365
    assert days_in_year(2028) == 366


def test_daily_interest():
    assert daily_interest(Decimal("36500.00"), date(2026, 3, 1)) == Decimal("4.00")
    assert daily_interest(Decimal("0.00"), date(2026, 3, 1)) == 0


def test_accrue_and_post(bank):
    bank.transfer("CHK-1", "SAV-1", date(2026, 3, 1), Decimal("3650.00"))
    for d in range(1, 11):
        accrue_day(bank, date(2026, 3, d))
    post_monthly_interest(bank, date(2026, 3, 31))
    savings = bank.get("SAV-1")
    assert savings.balance == Decimal("3653.00")  # 3650 * 3% / 365 = 0.30 a day
    assert savings.accrued_interest == 0

from datetime import date, timedelta
from decimal import Decimal

from bank.scheduler import NightlyScheduler, is_month_end


def test_is_month_end():
    assert is_month_end(date(2026, 2, 28))
    assert not is_month_end(date(2028, 2, 28))
    assert is_month_end(date(2026, 3, 31))


def test_full_month_of_nightly_runs(bank):
    bank.transfer("CHK-1", "SAV-1", date(2026, 3, 1), Decimal("3650.00"))
    scheduler = NightlyScheduler()
    day = date(2026, 3, 1)
    while day.month == 3:
        scheduler.run(bank, day)
        day += timedelta(days=1)
    assert bank.get("SAV-1").balance == Decimal("3659.30")  # 31 days x 0.30
    assert bank.get("CHK-1").balance == Decimal("1338.00")  # 1350 minus the 12.00 fee


def test_running_twice_for_same_day_does_nothing(bank):
    bank.transfer("CHK-1", "SAV-1", date(2026, 3, 1), Decimal("3650.00"))
    scheduler = NightlyScheduler()
    scheduler.run(bank, date(2026, 3, 1))
    scheduler.run(bank, date(2026, 3, 1))
    assert bank.get("SAV-1").accrued_interest == Decimal("0.30")


def test_catch_up_after_outage(bank):
    bank.transfer("CHK-1", "SAV-1", date(2026, 3, 1), Decimal("3650.00"))
    scheduler = NightlyScheduler()
    scheduler.run(bank, date(2026, 3, 1))
    scheduler.run(bank, date(2026, 3, 2))
    # job down on the 3rd and 4th
    scheduler.run(bank, date(2026, 3, 5))
    assert scheduler.log[-1] == "2026-03-05 nightly ok (caught up 3 days)"
    assert bank.get("SAV-1").accrued_interest > Decimal("0.60")

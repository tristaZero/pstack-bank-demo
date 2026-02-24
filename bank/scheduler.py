import calendar
from datetime import date, timedelta

from bank.bank import Bank
from bank.fees import charge_monthly_fees
from bank.interest import accrue_day, post_monthly_interest

ONE_DAY = timedelta(days=1)


def is_month_end(day: date) -> bool:
    return day.day == calendar.monthrange(day.year, day.month)[1]


class NightlyScheduler:
    """Runs the end-of-day job at 23:55, after all of the day's transactions."""

    def __init__(self) -> None:
        self.last_run: date | None = None
        self.log: list[str] = []

    def run(self, bank: Bank, today: date) -> None:
        if self.last_run is not None and today <= self.last_run:
            return  # already ran for this day
        if self.last_run is None or today == self.last_run + ONE_DAY:
            accrue_day(bank, today)
            self.log.append(f"{today} nightly ok")
        else:
            # The job was down for one or more nights. Catch up every missed day
            # so customers still earn interest for the whole outage.
            missed = (today - self.last_run).days
            for day in _days_between(self.last_run, today):
                accrue_day(bank, day)
            self.log.append(f"{today} nightly ok (caught up {missed} days)")
        if is_month_end(today):
            post_monthly_interest(bank, today)
            charge_monthly_fees(bank, today)
            self.log.append(f"{today} month-end: interest posted, fees charged")
        self.last_run = today


def _days_between(start: date, end: date):
    day = start
    while day <= end:
        yield day
        day += ONE_DAY

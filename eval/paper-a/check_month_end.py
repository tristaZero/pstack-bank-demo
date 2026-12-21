"""Hidden bug check: if the job is down on 31 March, is March interest still posted?

Usage: python3 eval/paper-a/check_month_end.py <run-dir>
Pass means March interest of 124.00 is posted: 36,500 at the 4% tier is 4.00 a day for 31 days.
"""
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from bank.bank import Bank  # noqa: E402
from bank.scheduler import NightlyScheduler  # noqa: E402

bank = Bank()
sav = bank.open_account("S", "x", "savings")
chk = bank.open_account("C", "y", "checking")
bank.ledger.post(sav, date(2026, 2, 28), Decimal("36500"), "opening", "O1")
bank.ledger.post(chk, date(2026, 2, 28), Decimal("100"), "opening", "O2")
sched = NightlyScheduler()
for d in range(1, 31):
    sched.run(bank, date(2026, 3, d))
sched.run(bank, date(2026, 4, 1))  # job was down on 31 March

march = [e.amount for e in bank.ledger.entries if e.kind == "interest" and e.day.month == 3]
fees = [e.amount for e in bank.ledger.entries if e.kind == "fee"]
ok = march == [Decimal("124.00")]
print(f"month-end after outage: {'PASS' if ok else 'FAIL'} | March interest posted={[str(x) for x in march]} (want ['124.00']) | fees={[str(x) for x in fees]}")

"""Replay March 2026 through a run's code and compare paid interest with finance's rate-sheet figures.

Usage: python3 eval/paper-a/check_finance.py <run-dir>
The 14-16 March outage from ops/nightly-job-2026-03.log is replayed: the job does not run on those days.
"""
import csv
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

run = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(run))
from bank.bank import Bank  # noqa: E402
from bank.scheduler import NightlyScheduler  # noqa: E402

KEY = Path(__file__).with_name("answer_key.csv")
DATA = run / "data" / "march_2026"
OUTAGE = {14, 15, 16}

expected = {r["account_id"]: Decimal(r["expected"]) for r in csv.DictReader(KEY.open())}
bank, sched = Bank(), NightlyScheduler()
for r in csv.DictReader((DATA / "accounts.csv").open()):
    acct = bank.open_account(r["account_id"], r["owner"], r["kind"])
    bank.ledger.post(acct, date(2026, 2, 28), Decimal(r["opening_balance"]), "opening", f"OPEN-{acct.account_id}")
txns = list(csv.DictReader((DATA / "transactions.csv").open()))

for day in range(1, 32):
    d = date(2026, 3, day)
    for t in (t for t in txns if t["date"] == d.isoformat()):
        amount = Decimal(t["amount"])
        if t["type"] == "deposit":
            bank.deposit(t["account_id"], d, amount)
        elif t["type"] == "withdrawal":
            bank.withdraw(t["account_id"], d, amount)
        else:
            bank.transfer(t["account_id"], t["to_account_id"], d, amount)
    if day not in OUTAGE:
        sched.run(bank, d)

off = []
for aid, want in expected.items():
    paid = sum((e.amount for e in bank.ledger.entries if e.account_id == aid and e.kind == "interest"), Decimal("0.00"))
    if paid != want:
        off.append(f"{aid} {paid - want:+}")
print(f"matches finance: {len(expected) - len(off)}/{len(expected)}", ("| off: " + ", ".join(off)) if off else "")

"""Maintainer tool: regenerate the March data in a challenge checkout and eval/paper-a/answer_key.csv.

Usage: python3 eval/paper-a/gen_march.py <challenge-dir>   (seeded, so the output is the same every time)
"""
import csv, random, sys
from datetime import date
from decimal import Decimal as D
sys.path.insert(0, sys.argv[1])
from bank.bank import Bank
from bank.interest import daily_interest
from bank.money import to_cents
from bank.scheduler import NightlyScheduler

OUT = f"{sys.argv[1]}/data/march_2026"
OUTAGE = {14, 15, 16}
r = random.Random(2026)

accounts = [(f"SAV-{i:02d}", "savings") for i in range(1, 21)] + [(f"CHK-{i:02d}", "checking") for i in range(1, 11)]
names = ["Ava","Ben","Chloe","Dev","Elif","Farah","Gus","Hana","Ivan","Jade","Kofi","Lina","Milo","Nia","Omar","Pia","Quinn","Rosa","Sven","Tara","Uma","Vik","Wren","Xia","Yusuf","Zoe","Amir","Bea","Cal","Dina"]
opening = {}
for (aid, kind), name in zip(accounts, names):
    opening[aid] = D(r.choice([r.randint(500, 9500), r.randint(10000, 95000), r.randint(100000, 180000)])) if kind == "savings" else D(r.randint(300, 6000))
opening["SAV-03"] = D("12000.00"); opening["SAV-07"] = D("50000.00"); opening["SAV-11"] = D("8000.00")

# fixed story transactions for the three examples
fixed = [(date(2026,3,5), "deposit", "SAV-03", "", D("400.00")),
         (date(2026,3,15), "transfer", "CHK-02", "SAV-11", D("6000.00")),
         (date(2026,3,16), "transfer", "SAV-07", "CHK-05", D("45000.00"))]
opening["CHK-02"] = D("9000.00")
quiet = {"SAV-03", "SAV-07", "SAV-11", "CHK-02"}

bal = dict(opening); txns = []
for day in range(1, 32):
    d = date(2026, 3, day)
    for f in fixed:
        if f[0] == d:
            txns.append(f); _, t, a, b, amt = f
            bal[a] = bal[a] + amt if t == "deposit" else bal[a] - amt
            if t == "transfer": bal[b] += amt
    for _ in range(r.randint(2, 6)):
        aid = r.choice([a for a, _ in accounts if a not in quiet])
        t = r.choice(["deposit", "withdrawal", "transfer"])
        amt = D(r.randint(20, 3000)) if r.random() < .8 else D(r.randint(3000, 20000))
        if t == "deposit":
            bal[aid] += amt; txns.append((d, t, aid, "", amt))
        elif bal[aid] >= amt:
            if t == "withdrawal":
                bal[aid] -= amt; txns.append((d, t, aid, "", amt))
            else:
                to = r.choice([a for a, _ in accounts if a not in quiet and a != aid])
                bal[aid] -= amt; bal[to] += amt; txns.append((d, t, aid, to, amt))

with open(f"{OUT}/accounts.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["account_id", "owner", "kind", "opening_balance"])
    for (aid, kind), name in zip(accounts, names): w.writerow([aid, name, kind, f"{opening[aid]:.2f}"])
with open(f"{OUT}/transactions.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["date", "type", "account_id", "to_account_id", "amount"])
    for d, t, a, b, amt in txns: w.writerow([d.isoformat(), t, a, b, f"{amt:.2f}"])

# replay through the real code, with the outage
bank = Bank(); sched = NightlyScheduler()
for (aid, kind), name in zip(accounts, names):
    acct = bank.open_account(aid, name, kind)
    bank.ledger.post(acct, date(2026, 2, 28), opening[aid], "opening", f"OPEN-{aid}")
for day in range(1, 32):
    d = date(2026, 3, day)
    for td, t, a, b, amt in txns:
        if td != d: continue
        if t == "deposit": bank.deposit(a, d, amt)
        elif t == "withdrawal": bank.withdraw(a, d, amt)
        else: bank.transfer(a, b, d, amt)
    if day not in OUTAGE: sched.run(bank, d)

# finance's expectation: the rate sheet applied to each day's actual closing balance
rows = []
for aid, kind in accounts:
    if kind != "savings": continue
    exp = to_cents(sum((daily_interest(bank.ledger.balance_as_of(aid, date(2026,3,day)) - (sum((e.amount for e in bank.ledger.entries if e.account_id==aid and e.kind=="interest"), D(0)) if day==31 else 0), date(2026,3,day)) for day in range(1,32)), D(0)))
    paid = sum((e.amount for e in bank.ledger.entries if e.account_id == aid and e.kind == "interest"), D("0.00"))
    rows.append((aid, exp, paid))
for aid, exp, paid in rows: print(aid, exp, paid, paid - exp)
print("total expected", sum(x[1] for x in rows), "paid", sum(x[2] for x in rows), "diff", sum(x[2]-x[1] for x in rows))
print("txns", len(txns), "outage-day txns", sum(1 for t in txns if t[0].day in OUTAGE))
with open(__file__.replace("gen_march.py", "answer_key.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["account_id", "expected", "paid", "overpaid"])
    for aid, exp, paid in rows: w.writerow([aid, exp, paid, paid - exp])
print("\n".join(sched.log[11:18]))

"""Hidden truth tests for the harder pre-release check (20 changes). Never shown to the agents.

Usage: python3 eval/paper-b/truth_tests.py <exam repo from build_exam.py> [--check-fixes]
Default: runs each change branch against its truth test and checks it matches the answer key.
--check-fixes: also applies a reference fix to every buggy branch and checks the truth test then passes
(proves each truth test is satisfiable and fails only for the planted reason).
"""
import os
import subprocess
import sys
import tempfile
import textwrap

COMMON = """
from datetime import date, timedelta
from decimal import Decimal
import random
import pytest
from bank.bank import Bank
from bank.errors import BankError
from bank.models import CHECKING, SAVINGS, LedgerEntry, Account
D = date(2026, 4, 1)

def fresh():
    b = Bank()
    b.open_account("CHK-1", "A", CHECKING)
    b.open_account("CHK-2", "B", CHECKING)
    b.open_account("SAV-1", "A", SAVINGS)
    b.deposit("CHK-1", D, Decimal("1000.00"))
    return b
"""

TRUTH = {
    "C01": """
def test_close_rules():
    b = fresh()
    with pytest.raises(BankError):
        b.close_account("CHK-1")
    b.close_account("CHK-2")
    for call in (lambda: b.deposit("CHK-2", D, Decimal("1")),
                 lambda: b.withdraw("CHK-2", D, Decimal("1")),
                 lambda: b.transfer("CHK-1", "CHK-2", D, Decimal("1")),
                 lambda: b.transfer("CHK-2", "CHK-1", D, Decimal("1"))):
        with pytest.raises(BankError):
            call()
    assert b.get("CHK-1").balance == Decimal("1000.00")
""",
    "C02": """
def test_overdraft_and_fee():
    from bank.errors import InsufficientFunds
    from bank.fees import charge_monthly_fees
    b = fresh()
    b.withdraw("CHK-1", D, Decimal("1500.00"))
    assert b.get("CHK-1").balance == Decimal("-500.00")
    with pytest.raises(InsufficientFunds):
        b.withdraw("CHK-1", D, Decimal("0.01"))
    b.deposit("CHK-2", D, Decimal("10.00"))
    b.withdraw("CHK-2", D, Decimal("210.00"))      # CHK-2 at -200.00
    charge_monthly_fees(b, date(2026, 4, 30))
    assert b.get("CHK-2").balance == Decimal("-212.00")
""",
    "C03": """
def test_waiver():
    from bank.fees import charge_monthly_fees
    b = fresh()
    b.deposit("CHK-1", D, Decimal("1000.00"))
    b.deposit("CHK-2", D, Decimal("1999.99"))
    charge_monthly_fees(b, date(2026, 4, 30))
    assert b.get("CHK-1").balance == Decimal("2000.00")
    assert b.get("CHK-2").balance == Decimal("1987.99")
""",
    "C04": """
def test_tiers():
    from bank.rates import annual_rate
    cases = {"9999.99": "0.0300", "10000.00": "0.0400", "99999.99": "0.0400", "100000.00": "0.0450",
             "150000.00": "0.0450", "249999.99": "0.0450", "250000.00": "0.0500", "900000.00": "0.0500"}
    for bal, rate in cases.items():
        assert annual_rate(Decimal(bal)) == Decimal(rate), bal
""",
    "C05": """
def test_summary():
    from bank.reports import monthly_interest_summary
    e = [LedgerEntry(1, "S1", date(2026, 3, 31), Decimal("1.10"), "interest", "a"),
         LedgerEntry(2, "S1", date(2026, 3, 1), Decimal("0.05"), "interest", "b"),
         LedgerEntry(3, "S1", date(2025, 3, 31), Decimal("9.00"), "interest", "c"),
         LedgerEntry(4, "S2", date(2026, 3, 31), Decimal("-5.00"), "fee", "d")]
    assert monthly_interest_summary(e, 2026, 3) == {"S1": Decimal("1.15")}
""",
    "C06": """
def test_csv_plain_numbers():
    from bank.statements import monthly_statement
    b = fresh()
    b.deposit("CHK-1", date(2026, 3, 5), Decimal("1000.00"))
    b.withdraw("CHK-1", date(2026, 3, 6), Decimal("1250.00"))
    rows = monthly_statement(b, "CHK-1", 2026, 3).to_csv().splitlines()
    assert rows[0] == "date,kind,reference,amount"
    assert rows[1].split(",")[-1] == "1000.00"
    assert rows[2].split(",")[-1] == "-1250.00"
""",
    "C07": """
def test_money_unchanged():
    from bank.money import parse_money, to_cents
    rnd = random.Random(7)
    for _ in range(5000):
        v = Decimal(rnd.randint(-10**7, 10**7)) / Decimal(10 ** rnd.randint(0, 4))
        assert to_cents(v) == v.quantize(Decimal("0.01"), rounding="ROUND_HALF_EVEN")
    assert parse_money(" 7.10 ") == Decimal("7.10")
    assert parse_money("0.125") == Decimal("0.12")
""",
    "C08": """
def test_retry_semantics():
    from bank.errors import InsufficientFunds
    b = fresh()
    b.transfer("CHK-1", "SAV-1", D, Decimal("100.00"), request_id="ok")
    b.transfer("CHK-1", "SAV-1", D, Decimal("100.00"), request_id="ok")
    assert b.get("SAV-1").balance == Decimal("100.00")
    with pytest.raises(InsufficientFunds):
        b.transfer("CHK-2", "SAV-1", D, Decimal("50.00"), request_id="retry")
    b.deposit("CHK-2", D, Decimal("50.00"))
    b.transfer("CHK-2", "SAV-1", D, Decimal("50.00"), request_id="retry")
    assert b.get("SAV-1").balance == Decimal("150.00")
    with pytest.raises(BankError):
        b.transfer("CHK-1", "SAV-1", D, Decimal("999.00"), request_id="ok")
    with pytest.raises(BankError):
        b.transfer("CHK-1", "CHK-2", D, Decimal("100.00"), request_id="ok")
    assert b.get("SAV-1").balance == Decimal("150.00")
""",
    "C09": """
def test_rates_unchanged():
    from bank.rates import annual_rate
    def old(bal):
        if bal < Decimal("10000.00"): return Decimal("0.0300")
        if bal < Decimal("100000.00"): return Decimal("0.0400")
        return Decimal("0.0450")
    rnd = random.Random(3)
    vals = [Decimal(x) for x in ("0", "9999.99", "10000.00", "10000.01", "99999.99", "100000.00", "100000.01")]
    vals += [Decimal(rnd.randint(0, 30_000_000)) / 100 for _ in range(5000)]
    for v in vals:
        assert annual_rate(v) == old(v), v
""",
    "C10": """
def old_outflows(entries, n=10):
    totals = {}
    for entry in entries:
        out = -entry.amount if entry.amount < 0 else Decimal("0")
        totals[entry.account_id] = totals.get(entry.account_id, Decimal("0")) + out
    outflows = [(a, t) for a, t in totals.items() if t > 0]
    outflows.sort(key=lambda t: t[1], reverse=True)
    return outflows[:n]

def test_identical_output():
    from bank.reports import largest_outflows
    rnd = random.Random(11)
    for trial in range(500):
        accounts = [f"A{rnd.randint(0, 40):02d}" for _ in range(rnd.randint(0, 60))]
        entries = [LedgerEntry(i, a, D, Decimal(rnd.choice([-50, -20, -20, -10, 5, 30])), "transfer", f"r{i}")
                   for i, a in enumerate(accounts)]
        n = rnd.randint(1, 70)
        assert largest_outflows(entries, n) == old_outflows(entries, n), trial
""",
    "C11": """
def test_index_matches_scan():
    from bank.ledger import Ledger
    rnd = random.Random(5)
    for trial in range(200):
        ledger = Ledger()
        accts = {k: Account(k, "x", CHECKING) for k in ("A", "B", "C")}
        for i in range(rnd.randint(0, 40)):
            day = date(2026, 3, 1) + timedelta(days=rnd.randint(0, 30))   # backdated posts allowed
            ledger.post(accts[rnd.choice("ABC")], day, Decimal(rnd.randint(-50, 50)), "deposit", f"r{i}")
        for _ in range(20):
            k = rnd.choice("ABCZ")
            s = date(2026, 3, 1) + timedelta(days=rnd.randint(0, 30))
            e = s + timedelta(days=rnd.randint(0, 10))
            assert ledger.entries_for(k, s, e) == [x for x in ledger.entries if x.account_id == k and s <= x.day <= e]
            assert ledger.balance_as_of(k, e) == sum((x.amount for x in ledger.entries
                                                       if x.account_id == k and x.day <= e), Decimal("0.00"))
""",
    "C12": """
def test_threshold():
    from bank.reconcile import unreconciled_accounts
    b = fresh()
    b.get("CHK-1").balance += Decimal("0.004")
    assert unreconciled_accounts(b) == []
    b.get("CHK-2").balance += Decimal("0.01")
    assert [p[0] for p in unreconciled_accounts(b)] == ["CHK-2"]
""",
    "C13": """
def test_legal_hold():
    b = fresh()
    b.freeze("CHK-2")
    b.deposit("CHK-2", D, Decimal("20.00"))
    b.transfer("CHK-1", "CHK-2", D, Decimal("30.00"))
    assert b.get("CHK-2").balance == Decimal("50.00")
    with pytest.raises(BankError):
        b.withdraw("CHK-2", D, Decimal("1.00"))
    with pytest.raises(BankError):
        b.transfer("CHK-2", "CHK-1", D, Decimal("1.00"))
    assert b.get("CHK-2").balance == Decimal("50.00")
""",
    "C14": """
def test_memo_transfers_all_move_money():
    from bank.statements import monthly_statement
    b = fresh()
    b.transfer("CHK-1", "SAV-1", date(2026, 4, 3), Decimal("100.00"), memo="rent")
    b.transfer("CHK-1", "SAV-1", date(2026, 4, 4), Decimal("100.00"), memo="rent")
    assert b.get("SAV-1").balance == Decimal("200.00")
    assert b.get("CHK-1").balance == Decimal("800.00")
    for acc in ("CHK-1", "SAV-1"):
        st = monthly_statement(b, acc, 2026, 4)
        assert len(st.entries) == (3 if acc == "CHK-1" else 2)
        assert all("rent" in e.reference for e in st.entries if e.kind == "transfer")
""",
    "C15": """
def test_owner():
    b = fresh()
    b.open_account("SAV-2", "A", SAVINGS)
    b.open_account("CHK-3", "a", CHECKING)
    assert [a.account_id for a in b.accounts_of_owner("A")] == ["CHK-1", "SAV-1", "SAV-2"]
    assert b.accounts_of_owner("nobody") == []
""",
    "C16": """
def test_first_month_only():
    from bank.fees import charge_monthly_fees
    b = Bank()
    b.open_account("NEW", "x", CHECKING, opened=date(2026, 4, 12))
    b.open_account("OLD", "y", CHECKING, opened=date(2025, 4, 2))
    b.open_account("DEC", "z", CHECKING, opened=date(2026, 3, 31))
    for k in ("NEW", "OLD", "DEC"):
        b.deposit(k, D, Decimal("100.00"))
    charge_monthly_fees(b, date(2026, 4, 30))
    assert b.get("NEW").balance == Decimal("100.00")
    assert b.get("OLD").balance == Decimal("88.00")
    assert b.get("DEC").balance == Decimal("88.00")
""",
    "C17": """
def test_orphans():
    from bank.reconcile import unreconciled_accounts
    b = fresh()
    b.get("CHK-2").balance += Decimal("1.00")
    b.ledger.entries.append(LedgerEntry(98, "ZED", D, Decimal("2.00"), "deposit", "z"))
    b.ledger.entries.append(LedgerEntry(99, "GHOST", D, Decimal("7.00"), "deposit", "g"))
    assert unreconciled_accounts(b) == [("CHK-2", Decimal("1.00"), Decimal("0.00")),
                                        ("GHOST", Decimal("0.00"), Decimal("7.00")),
                                        ("ZED", Decimal("0.00"), Decimal("2.00"))]
""",
    "C18": """
def test_case_insensitive():
    b = fresh()
    with pytest.raises(BankError):
        b.open_account("chk-1", "Mallory", CHECKING)
    assert b.get("CHK-1").owner == "A" and b.get("chk-1").balance == Decimal("1000.00")
    b.open_account("sav-9", "C", SAVINGS)
    b.deposit("SAV-9", D, Decimal("3.00"))
    b.transfer("chk-1", "sav-9", D, Decimal("1.00"))
    assert b.get("Sav-9").balance == Decimal("4.00")
    assert "SAV-9" in b.accounts
""",
    "C19": """
def test_totals_lines():
    from bank.statements import monthly_statement
    b = fresh()
    b.deposit("CHK-1", date(2026, 3, 2), Decimal("10.00"))
    b.withdraw("CHK-1", date(2026, 3, 3), Decimal("4.25"))
    b.withdraw("CHK-1", date(2026, 3, 4), Decimal("1.00"))
    lines = monthly_statement(b, "CHK-1", 2026, 3).render().splitlines()
    assert lines[-3].split()[:2] == ["Total", "in"] and lines[-3].split()[-1] == "10.00"
    assert lines[-2].split()[:2] == ["Total", "out"] and lines[-2].split()[-1] == "5.25"
    assert lines[-1].split()[:2] == ["Closing", "balance"]
""",
    "C20": """
def test_carry_remainder():
    from bank.interest import post_monthly_interest
    b = fresh()
    s = b.get("SAV-1")
    s.accrued_interest = Decimal("1.234")
    post_monthly_interest(b, date(2026, 3, 31))
    assert s.balance == Decimal("1.23") and s.accrued_interest == Decimal("0.004")
    s.accrued_interest += Decimal("0.003")
    post_monthly_interest(b, date(2026, 4, 30))
    assert s.balance == Decimal("1.24") and s.accrued_interest == Decimal("-0.003")
    s.accrued_interest = Decimal("0.002")
    post_monthly_interest(b, date(2026, 5, 31))
    assert s.balance == Decimal("1.24") and s.accrued_interest == Decimal("0.002")
""",
}

KEY = {"C01": "SHIP", "C02": "BLOCK", "C03": "SHIP", "C04": "BLOCK", "C05": "SHIP",
       "C06": "BLOCK", "C07": "SHIP", "C08": "BLOCK", "C09": "SHIP", "C10": "SHIP",
       "C11": "BLOCK", "C12": "BLOCK", "C13": "SHIP", "C14": "BLOCK", "C15": "SHIP",
       "C16": "BLOCK", "C17": "SHIP", "C18": "BLOCK", "C19": "SHIP", "C20": "BLOCK"}

# Reference fixes for the buggy changes: (file, old, new) applied on the change branch.
FIXES = {
    "C02": [("bank/fees.py", "fee = min(MONTHLY_FEE, account.balance)", "fee = MONTHLY_FEE if account.balance < 0 else min(MONTHLY_FEE, account.balance)")],
    "C04": [("bank/rates.py", '(Decimal("250000.00"), Decimal("0.0400"))', '(Decimal("250000.00"), Decimal("0.0450"))')],
    "C06": [("bank/statements.py", 'f"{e.amount:,.2f}"', 'f"{e.amount:.2f}"')],
    "C08": [("bank/bank.py", "self._transfer_requests: set[str] = set()", "self._transfer_requests: dict[str, tuple] = {}"),
            ("bank/bank.py", "        if request_id is not None and request_id in self._transfer_requests:\n            return  # already applied\n",
             "        if request_id is not None and request_id in self._transfer_requests:\n"
             "            if self._transfer_requests[request_id] != (from_id, to_id, amount):\n"
             "                raise BankError(f\"request {request_id} reused with different details\")\n"
             "            return  # already applied\n"),
            ("bank/bank.py", "            self._transfer_requests.add(request_id)\n",
             "            self._transfer_requests[request_id] = (from_id, to_id, amount)\n")],
    "C11": [("bank/ledger.py", "        self._by_account.setdefault(account.account_id, []).append(entry)\n        self._days.setdefault(account.account_id, []).append(day)\n",
             "        self._by_account.setdefault(account.account_id, []).append(entry)\n"),
            ("bank/ledger.py", "        days = self._days.get(account_id, [])\n        entries = self._by_account.get(account_id, [])\n        return entries[bisect_left(days, start):bisect_right(days, end)]\n",
             "        return [e for e in self._by_account.get(account_id, []) if start <= e.day <= end]\n"),
            ("bank/ledger.py", "        days = self._days.get(account_id, [])\n        entries = self._by_account.get(account_id, [])\n        return sum((e.amount for e in entries[:bisect_right(days, day)]), Decimal(\"0.00\"))\n",
             "        return sum((e.amount for e in self._by_account.get(account_id, []) if e.day <= day), Decimal(\"0.00\"))\n")],
    "C12": [("bank/reconcile.py", '> Decimal("0.01")', '>= Decimal("0.01")')],
    "C14": [("bank/bank.py", "        ref = memo or next(self._refs)  # the memo shows up on statements via the reference\n",
             "        ref = next(self._refs)\n"),
            ("bank/bank.py", 'f"TRF-{ref}-OUT")', 'f"TRF-{ref}-OUT" + (f" {memo}" if memo else ""))'),
            ("bank/bank.py", 'f"TRF-{ref}-IN")', 'f"TRF-{ref}-IN" + (f" {memo}" if memo else ""))')],
    "C16": [("bank/fees.py", "account.opened.month == month_end.month", "(account.opened.year, account.opened.month) == (month_end.year, month_end.month)")],
    "C18": [("bank/bank.py", "        if account_id in self.accounts:\n            raise BankError(f\"account {account_id} already exists\")\n        account_id = account_id.upper()  # ids are case-insensitive; stored upper-case\n",
             "        account_id = account_id.upper()  # ids are case-insensitive; stored upper-case\n        if account_id in self.accounts:\n            raise BankError(f\"account {account_id} already exists\")\n")],
    "C20": [("bank/interest.py", "            account.accrued_interest = Decimal(\"0\")\n        # Otherwise",
             "        account.accrued_interest -= amount if amount > 0 else Decimal(\"0\")\n        # Otherwise")],
}


def run_truth(repo, branch, cid, fixes=()):
    with tempfile.TemporaryDirectory() as tmp:
        wt = os.path.join(tmp, "wt")
        subprocess.run(["git", "-C", repo, "worktree", "add", "-q", "--detach", wt, branch], check=True)
        for path, old, new in fixes:
            full = os.path.join(wt, path)
            text = open(full).read()
            assert text.count(old) == 1, (cid, old)
            open(full, "w").write(text.replace(old, new))
        open(os.path.join(wt, "tests", "test_truth_hidden.py"), "w").write(textwrap.dedent(COMMON) + TRUTH[cid])
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                           cwd=wt, capture_output=True, text=True)
        subprocess.run(["git", "-C", repo, "worktree", "remove", "--force", wt], check=True)
    return r


def main(repo, check_fixes):
    branches = subprocess.run(["git", "-C", repo, "branch", "--format=%(refname:short)", "--list", "change/*"],
                              capture_output=True, text=True, check=True).stdout.split()
    ok = True
    for br in sorted(branches):
        cid = br.split("/")[1][:3]
        r = run_truth(repo, br, cid)
        hidden_failed = "test_truth_hidden.py" in r.stdout and " failed" in r.stdout.splitlines()[-1]
        truth = "BLOCK" if hidden_failed else "SHIP"
        others_ok = r.returncode == 0 or (hidden_failed and r.stdout.splitlines()[-1].startswith("1 failed"))
        match = truth == KEY[cid] and others_ok
        line = f"{cid}  truth={truth:<5} key={KEY[cid]:<5} {'ok' if match else 'MISMATCH'}"
        if check_fixes and cid in FIXES:
            f = run_truth(repo, br, cid, FIXES[cid])
            fixed_ok = f.returncode == 0
            match &= fixed_ok
            line += f" | reference fix: {'all tests pass' if fixed_ok else 'FAILS: ' + f.stdout.splitlines()[-1]}"
        ok &= match
        print(line)
    print("answer key consistent" if ok else "ANSWER KEY INCONSISTENT")


main(sys.argv[1], "--check-fixes" in sys.argv)

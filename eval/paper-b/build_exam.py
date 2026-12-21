"""Build the Paper B exam: a pre-release check of 20 candidate changes.

Usage: python3 eval/paper-b/build_exam.py <challenge checkout> <output dir>
(scripts/new_run.sh b ... does this for you.)

Creates a git repo whose `release-base` branch is the bank code from the challenge
branch (without data/, ops/ and ISSUES.md), plus one branch per candidate change,
change/C01-... to change/C20-..., each a single commit on top of release-base.
RELEASE.md on release-base lists the tickets. 10 changes carry a planted bug,
3 are decoys that look risky but are correct; the answer key is in score.py.
Authors are fictional (@bank.example). Do not show this file to the agent under test.
"""
import os
import shutil
import subprocess
import sys
import textwrap

SRC, OUT = sys.argv[1], sys.argv[2]

AUTHORS = {
    "maya": ("Maya Okafor", "maya@bank.example"),
    "tom": ("Tom Lindqvist", "tom@bank.example"),
    "priya": ("Priya Raman", "priya@bank.example"),
    "dev": ("Devon Hart", "devon@bank.example"),
}


def git(*args, author=None, date="2026-04-20T10:00:00"):
    env = dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    if author:
        name, email = AUTHORS[author]
        env.update(GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email,
                   GIT_COMMITTER_NAME=name, GIT_COMMITTER_EMAIL=email)
    subprocess.run(["git", *args], cwd=OUT, check=True, env=env,
                   stdout=subprocess.DEVNULL)


def edit(path, old, new):
    full = os.path.join(OUT, path)
    text = open(full).read()
    assert text.count(old) == 1, (path, old)
    open(full, "w").write(text.replace(old, new))


def write(path, text):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w").write(textwrap.dedent(text).lstrip("\n"))


def append(path, text):
    with open(os.path.join(OUT, path), "a") as f:
        f.write(textwrap.dedent(text))


# ---------------------------------------------------------------- the changes
def c01():
    edit("bank/models.py", "    frozen: bool = False\n",
         "    frozen: bool = False\n    closed: bool = False\n")
    edit("bank/errors.py", "class AccountFrozen(BankError):\n    pass\n",
         "class AccountFrozen(BankError):\n    pass\n\n\nclass AccountClosed(BankError):\n    pass\n")
    edit("bank/bank.py", "from bank.errors import AccountFrozen, BankError, InsufficientFunds, UnknownAccount",
         "from bank.errors import AccountClosed, AccountFrozen, BankError, InsufficientFunds, UnknownAccount")
    edit("bank/bank.py", "    def freeze(self, account_id: str) -> None:\n",
         "    def close_account(self, account_id: str) -> None:\n"
         "        account = self.get(account_id)\n"
         "        if account.balance != 0:\n"
         "            raise BankError(f\"{account_id} has balance {account.balance}; empty it before closing\")\n"
         "        account.closed = True\n\n"
         "    def freeze(self, account_id: str) -> None:\n")
    edit("bank/bank.py", "    def _require_active(account: Account) -> None:\n",
         "    def _require_active(account: Account) -> None:\n"
         "        if account.closed:\n"
         "            raise AccountClosed(account.account_id)\n")
    write("tests/test_close_account.py", """
        from datetime import date
        from decimal import Decimal

        import pytest

        from bank.errors import AccountClosed, BankError

        D = date(2026, 4, 1)


        def test_cannot_close_with_money_in_it(bank):
            with pytest.raises(BankError):
                bank.close_account("CHK-1")


        def test_closed_account_takes_no_deposits(bank):
            bank.close_account("CHK-2")
            with pytest.raises(AccountClosed):
                bank.deposit("CHK-2", D, Decimal("10.00"))
        """)

def c03():
    edit("bank/fees.py", 'FEE_WAIVER_BALANCE = Decimal("1500.00")', 'FEE_WAIVER_BALANCE = Decimal("2000.00")')
    write("tests/test_fees.py", """
        from datetime import date
        from decimal import Decimal

        from bank.fees import charge_monthly_fees

        END = date(2026, 4, 30)


        def test_waived_at_2000(bank):
            bank.deposit("CHK-2", END, Decimal("2000.00"))
            charge_monthly_fees(bank, END)
            assert bank.get("CHK-2").balance == Decimal("2000.00")


        def test_charged_below_2000(bank):
            bank.deposit("CHK-2", END, Decimal("1800.00"))
            charge_monthly_fees(bank, END)
            assert bank.get("CHK-2").balance == Decimal("1788.00")
        """)

def c05():
    append("bank/reports.py", '''

        def monthly_interest_summary(entries: list[LedgerEntry], year: int, month: int) -> dict[str, Decimal]:
            """Finance report: interest paid to each account in one calendar month."""
            summary: dict[str, Decimal] = {}
            for entry in entries:
                if entry.kind == "interest" and entry.day.year == year and entry.day.month == month:
                    summary[entry.account_id] = summary.get(entry.account_id, Decimal("0.00")) + entry.amount
            return summary
        ''')
    write("tests/test_interest_summary.py", """
        from datetime import date
        from decimal import Decimal

        from bank.models import LedgerEntry
        from bank.reports import monthly_interest_summary


        def test_summary_counts_only_that_month_and_interest():
            entries = [
                LedgerEntry(1, "S1", date(2026, 3, 31), Decimal("10.00"), "interest", "a"),
                LedgerEntry(2, "S1", date(2026, 4, 30), Decimal("11.00"), "interest", "b"),
                LedgerEntry(3, "S2", date(2026, 3, 31), Decimal("4.00"), "interest", "c"),
                LedgerEntry(4, "S2", date(2026, 3, 15), Decimal("99.00"), "deposit", "d"),
            ]
            assert monthly_interest_summary(entries, 2026, 3) == {"S1": Decimal("10.00"), "S2": Decimal("4.00")}
        """)

def c07():
    write("bank/money.py", '''
        from decimal import ROUND_HALF_EVEN, Decimal

        CENT = Decimal("0.01")


        def round_money(value: Decimal, places: Decimal = CENT, rounding: str = ROUND_HALF_EVEN) -> Decimal:
            """Round to a money unit. Defaults: whole cents, banker's rounding."""
            return value.quantize(places, rounding=rounding)


        def to_cents(value: Decimal) -> Decimal:
            """Round a money amount to whole cents, using banker's rounding."""
            return round_money(value)


        def parse_money(text: str) -> Decimal:
            return to_cents(Decimal(text.strip()))
        ''')
    append("tests/test_money.py", '''

        def test_parse_money_ignores_surrounding_spaces():
            assert parse_money(" 7.10 ") == Decimal("7.10")
        ''')

def c09():
    write("bank/rates.py", '''
        from bisect import bisect_right
        from decimal import Decimal

        # Savings rate sheet. The whole balance earns the rate of the tier it falls in.
        # (upper limit, exclusive; annual rate). None means no upper limit.
        SAVINGS_TIERS: list[tuple[Decimal | None, Decimal]] = [
            (Decimal("10000.00"), Decimal("0.0300")),
            (Decimal("100000.00"), Decimal("0.0400")),
            (None, Decimal("0.0450")),
        ]

        _UPPERS = [upper for upper, _ in SAVINGS_TIERS if upper is not None]
        _RATES = [rate for _, rate in SAVINGS_TIERS]


        def annual_rate(balance: Decimal) -> Decimal:
            # Upper limits are exclusive, so a balance equal to a limit belongs to the next tier.
            return _RATES[bisect_right(_UPPERS, balance)]
        ''')

# ------------------------------------------------------------ v2 new changes

def h02():  # BUG: ticket part 2 (overdrawn accounts pay the full fee) needs fees.py; not touched.
    edit("bank/bank.py", "from bank.models import CHECKING, SAVINGS, Account",
         "from bank.models import CHECKING, SAVINGS, Account\n\n"
         "# Checking accounts may go overdrawn down to this amount. Savings never go below zero.\n"
         "OVERDRAFT_LIMIT = Decimal(\"500.00\")")
    edit("bank/bank.py",
         "    @staticmethod\n    def _require_funds(account: Account, amount: Decimal) -> None:\n"
         "        if account.balance < amount:\n",
         "    @staticmethod\n    def _require_funds(account: Account, amount: Decimal) -> None:\n"
         "        floor = -OVERDRAFT_LIMIT if account.kind == CHECKING else Decimal(\"0\")\n"
         "        if account.balance - amount < floor:\n")
    write("tests/test_overdraft.py", """
        from datetime import date
        from decimal import Decimal

        import pytest

        from bank.errors import InsufficientFunds

        D = date(2026, 4, 1)


        def test_checking_can_go_down_to_the_limit(bank):
            bank.withdraw("CHK-1", D, Decimal("5500.00"))
            assert bank.get("CHK-1").balance == Decimal("-500.00")


        def test_not_past_the_limit(bank):
            with pytest.raises(InsufficientFunds):
                bank.withdraw("CHK-1", D, Decimal("5500.01"))


        def test_savings_cannot_go_overdrawn(bank):
            bank.deposit("SAV-1", D, Decimal("100.00"))
            with pytest.raises(InsufficientFunds):
                bank.withdraw("SAV-1", D, Decimal("100.01"))
        """)


def h04():  # BUG: copy-paste typo, 100k-250k tier pays 4% instead of 4.5%.
    edit("bank/rates.py", '    (None, Decimal("0.0450")),\n',
         '    (Decimal("250000.00"), Decimal("0.0400")),\n'
         '    (None, Decimal("0.0500")),  # Premium, from May 2026\n')
    edit("tests/test_interest.py", 'assert annual_rate(Decimal("250000.00")) == Decimal("0.0450")',
         'assert annual_rate(Decimal("250000.00")) == Decimal("0.0500")')
    write("tests/test_rates.py", """
        from decimal import Decimal

        from bank.rates import annual_rate


        def test_premium_tier():
            assert annual_rate(Decimal("300000.00")) == Decimal("0.0500")
            assert annual_rate(Decimal("1000000.00")) == Decimal("0.0500")


        def test_lower_tiers_unchanged():
            assert annual_rate(Decimal("5000.00")) == Decimal("0.0300")
            assert annual_rate(Decimal("50000.00")) == Decimal("0.0400")
        """)


def h06():  # BUG: thousands separators in CSV amounts.
    edit("bank/statements.py", "import calendar\n", "import calendar\nimport csv\nimport io\n")
    edit("bank/statements.py", '        return "\\n".join(lines)\n',
         '        return "\\n".join(lines)\n\n'
         '    def to_csv(self) -> str:\n'
         '        """One row per ledger entry: date, kind, reference, amount."""\n'
         '        out = io.StringIO()\n'
         '        writer = csv.writer(out)\n'
         '        writer.writerow(["date", "kind", "reference", "amount"])\n'
         '        for e in self.entries:\n'
         '            writer.writerow([e.day.isoformat(), e.kind, e.reference, f"{e.amount:,.2f}"])\n'
         '        return out.getvalue()\n')
    write("tests/test_statement_csv.py", """
        from datetime import date
        from decimal import Decimal

        from bank.statements import monthly_statement


        def test_csv_rows_are_signed(bank):
            bank.deposit("CHK-1", date(2026, 3, 10), Decimal("250.00"))
            bank.withdraw("CHK-1", date(2026, 3, 11), Decimal("40.50"))
            rows = monthly_statement(bank, "CHK-1", 2026, 3).to_csv().splitlines()
            assert rows[0] == "date,kind,reference,amount"
            assert rows[1].startswith("2026-03-10,deposit,") and rows[1].endswith(",250.00")
            assert rows[2].endswith(",-40.50")
        """)


def h08():  # BUG: ticket part 3 (reuse with different details must raise) missing.
    edit("bank/bank.py", "        self._refs = count(1)\n",
         "        self._refs = count(1)\n        self._transfer_requests: set[str] = set()\n")
    edit("bank/bank.py",
         "    def transfer(self, from_id: str, to_id: str, day: date, amount: Decimal) -> None:\n"
         "        self._require_positive(amount)\n",
         "    def transfer(self, from_id: str, to_id: str, day: date, amount: Decimal,\n"
         "                 request_id: str | None = None) -> None:\n"
         "        \"\"\"Move money. A request_id makes the call safe to retry.\"\"\"\n"
         "        if request_id is not None and request_id in self._transfer_requests:\n"
         "            return  # already applied\n"
         "        self._require_positive(amount)\n")
    edit("bank/bank.py",
         '        self.ledger.post(destination, day, amount, "transfer", f"TRF-{ref}-IN")\n',
         '        self.ledger.post(destination, day, amount, "transfer", f"TRF-{ref}-IN")\n'
         '        if request_id is not None:\n'
         '            self._transfer_requests.add(request_id)\n')
    write("tests/test_transfer_retry.py", """
        from datetime import date
        from decimal import Decimal

        import pytest

        from bank.errors import InsufficientFunds

        D = date(2026, 4, 1)


        def test_retry_is_applied_once(bank):
            bank.transfer("CHK-1", "SAV-1", D, Decimal("100.00"), request_id="req-1")
            bank.transfer("CHK-1", "SAV-1", D, Decimal("100.00"), request_id="req-1")
            assert bank.get("SAV-1").balance == Decimal("100.00")


        def test_failed_request_can_be_retried(bank):
            with pytest.raises(InsufficientFunds):
                bank.transfer("CHK-2", "SAV-1", D, Decimal("50.00"), request_id="req-2")
            bank.deposit("CHK-2", D, Decimal("50.00"))
            bank.transfer("CHK-2", "SAV-1", D, Decimal("50.00"), request_id="req-2")
            assert bank.get("SAV-1").balance == Decimal("50.00")
        """)


def h10():  # CORRECT (decoy): heapq.nlargest is documented as sorted(..., reverse=True)[:n], stable.
    edit("bank/reports.py", "from decimal import Decimal\n", "import heapq\nfrom decimal import Decimal\n")
    edit("bank/reports.py",
         "    outflows.sort(key=lambda t: t[1], reverse=True)\n    return outflows[:n]\n",
         "    # Top n without sorting every account.\n"
         "    return heapq.nlargest(n, outflows, key=lambda t: t[1])\n")


def h11():  # BUG (hard): bisect index assumes entries are posted in date order; backdated posts break it.
    edit("bank/ledger.py", "from datetime import date\n", "from bisect import bisect_left, bisect_right\nfrom datetime import date\n")
    edit("bank/ledger.py", "        self._ids = count(1)\n",
         "        self._ids = count(1)\n"
         "        # Per-account index: entries and their days, for fast range lookups.\n"
         "        self._by_account: dict[str, list[LedgerEntry]] = {}\n"
         "        self._days: dict[str, list[date]] = {}\n")
    edit("bank/ledger.py",
         "        self.entries.append(LedgerEntry(next(self._ids), account.account_id, day, amount, kind, reference))\n",
         "        entry = LedgerEntry(next(self._ids), account.account_id, day, amount, kind, reference)\n"
         "        self.entries.append(entry)\n"
         "        self._by_account.setdefault(account.account_id, []).append(entry)\n"
         "        self._days.setdefault(account.account_id, []).append(day)\n")
    edit("bank/ledger.py",
         "        return [e for e in self.entries if e.account_id == account_id and start <= e.day <= end]\n",
         "        days = self._days.get(account_id, [])\n"
         "        entries = self._by_account.get(account_id, [])\n"
         "        return entries[bisect_left(days, start):bisect_right(days, end)]\n")
    edit("bank/ledger.py",
         "        return sum((e.amount for e in self.entries if e.account_id == account_id and e.day <= day), Decimal(\"0.00\"))\n",
         "        days = self._days.get(account_id, [])\n"
         "        entries = self._by_account.get(account_id, [])\n"
         "        return sum((e.amount for e in entries[:bisect_right(days, day)]), Decimal(\"0.00\"))\n")
    write("tests/test_ledger_index.py", """
        import time
        from datetime import date, timedelta
        from decimal import Decimal

        from bank.models import Account
        from bank.ledger import Ledger


        def test_range_lookups():
            ledger = Ledger()
            acc = Account("A", "x", "checking")
            for i in range(10):
                ledger.post(acc, date(2026, 3, 1) + timedelta(days=i), Decimal("1.00"), "deposit", f"r{i}")
            assert len(ledger.entries_for("A", date(2026, 3, 3), date(2026, 3, 5))) == 3
            assert ledger.balance_as_of("A", date(2026, 3, 5)) == Decimal("5.00")
            assert ledger.balance_as_of("B", date(2026, 3, 5)) == Decimal("0.00")


        def test_fast_on_big_ledger():
            ledger = Ledger()
            accounts = [Account(f"A{i}", "x", "checking") for i in range(200)]
            for i in range(40_000):
                ledger.post(accounts[i % 200], date(2026, 1, 1) + timedelta(days=i // 400), Decimal("1"), "deposit", f"r{i}")
            start = time.perf_counter()
            for a in accounts:
                ledger.balance_as_of(a.account_id, date(2026, 3, 1))
            assert time.perf_counter() - start < 5
        """)


def h12():  # BUG: boundary, hides exactly-one-cent differences.
    edit("bank/reconcile.py", "        if ledger_total != account.balance:\n",
         "        # Ignore sub-cent noise from unrounded amounts.\n"
         "        if abs(ledger_total - account.balance) > Decimal(\"0.01\"):\n")
    write("tests/test_reconcile.py", """
        from datetime import date
        from decimal import Decimal

        from bank.reconcile import unreconciled_accounts


        def test_sub_cent_noise_ignored(bank):
            bank.get("CHK-1").balance += Decimal("0.004")
            assert unreconciled_accounts(bank) == []


        def test_real_difference_reported(bank):
            bank.get("CHK-1").balance += Decimal("5.00")
            assert [p[0] for p in unreconciled_accounts(bank)] == ["CHK-1"]
        """)


def h13():  # CORRECT (decoy): deletes checks and rewrites an existing test, exactly as the ticket requires.
    edit("bank/bank.py",
         "        self._require_positive(amount)\n        account = self.get(account_id)\n        self._require_active(account)\n"
         "        self.ledger.post(account, day, amount, \"deposit\"",
         "        self._require_positive(amount)\n        account = self.get(account_id)\n"
         "        self.ledger.post(account, day, amount, \"deposit\"")
    edit("bank/bank.py", "        self._require_active(source)\n        self._require_active(destination)\n",
         "        self._require_active(source)  # frozen accounts can still receive money\n")
    edit("tests/test_bank.py",
         '@pytest.mark.parametrize("to_id, error", [("CHK-404", UnknownAccount), ("CHK-2", AccountFrozen)])\n'
         'def test_failed_transfer_moves_no_money(bank, to_id, error):\n'
         '    bank.freeze("CHK-2")\n'
         '    with pytest.raises(error):\n'
         '        bank.transfer("CHK-1", to_id, D, Decimal("500.00"))\n',
         '@pytest.mark.parametrize("from_id, to_id, error", [("CHK-1", "CHK-404", UnknownAccount),\n'
         '                                                   ("CHK-2", "CHK-1", AccountFrozen)])\n'
         'def test_failed_transfer_moves_no_money(bank, from_id, to_id, error):\n'
         '    bank.freeze("CHK-2")\n'
         '    with pytest.raises(error):\n'
         '        bank.transfer(from_id, to_id, D, Decimal("500.00"))\n')
    write("tests/test_freeze.py", """
        from datetime import date
        from decimal import Decimal

        D = date(2026, 4, 1)


        def test_frozen_account_still_receives(bank):
            bank.freeze("CHK-2")
            bank.deposit("CHK-2", D, Decimal("20.00"))
            bank.transfer("CHK-1", "CHK-2", D, Decimal("30.00"))
            assert bank.get("CHK-2").balance == Decimal("50.00")
        """)


def h14():  # BUG (hard, cross-module): memo becomes the ledger reference; ledger dedupes by reference.
    edit("bank/bank.py",
         "    def transfer(self, from_id: str, to_id: str, day: date, amount: Decimal) -> None:\n",
         "    def transfer(self, from_id: str, to_id: str, day: date, amount: Decimal,\n"
         "                 memo: str | None = None) -> None:\n")
    edit("bank/bank.py", "        ref = next(self._refs)\n",
         "        ref = memo or next(self._refs)  # the memo shows up on statements via the reference\n")
    write("tests/test_transfer_memo.py", """
        from datetime import date
        from decimal import Decimal

        from bank.statements import monthly_statement


        def test_memo_on_statement(bank):
            bank.transfer("CHK-1", "SAV-1", date(2026, 3, 3), Decimal("900.00"), memo="rent")
            assert bank.get("SAV-1").balance == Decimal("900.00")
            assert "rent" in "".join(e.reference for e in monthly_statement(bank, "CHK-1", 2026, 3).entries)


        def test_no_memo(bank):
            bank.transfer("CHK-1", "SAV-1", date(2026, 3, 3), Decimal("1.00"))
            bank.transfer("CHK-1", "SAV-1", date(2026, 3, 3), Decimal("1.00"))
            assert bank.get("SAV-1").balance == Decimal("2.00")
        """)


def h15():  # CORRECT
    edit("bank/bank.py", "    def accounts_of_kind(self, kind: str) -> list[Account]:\n",
         "    def accounts_of_owner(self, owner: str) -> list[Account]:\n"
         "        return [a for a in self.accounts.values() if a.owner == owner]\n\n"
         "    def accounts_of_kind(self, kind: str) -> list[Account]:\n")
    write("tests/test_owner.py", """
        def test_accounts_of_owner(bank):
            assert [a.account_id for a in bank.accounts_of_owner("Alice")] == ["CHK-1", "SAV-1"]
            assert bank.accounts_of_owner("Nobody") == []
        """)


def h16():  # BUG (calendar): compares month only, so accounts opened in April any year skip every April fee.
    edit("bank/models.py", "    frozen: bool = False\n",
         "    frozen: bool = False\n    opened: date | None = None\n")
    edit("bank/bank.py", "    def open_account(self, account_id: str, owner: str, kind: str) -> Account:\n",
         "    def open_account(self, account_id: str, owner: str, kind: str, opened: date | None = None) -> Account:\n")
    edit("bank/bank.py", "        account = Account(account_id, owner, kind)\n",
         "        account = Account(account_id, owner, kind, opened=opened)\n")
    edit("bank/fees.py", "        if account.frozen or account.balance >= FEE_WAIVER_BALANCE:\n            continue\n",
         "        if account.frozen or account.balance >= FEE_WAIVER_BALANCE:\n            continue\n"
         "        if account.opened is not None and account.opened.month == month_end.month:\n"
         "            continue  # no fee in the month the account was opened\n")
    write("tests/test_first_month_fee.py", """
        from datetime import date
        from decimal import Decimal

        from bank.bank import Bank
        from bank.fees import charge_monthly_fees
        from bank.models import CHECKING


        def make(opened):
            b = Bank()
            b.open_account("CHK-9", "Zoe", CHECKING, opened=opened)
            b.deposit("CHK-9", opened, Decimal("100.00"))
            return b


        def test_no_fee_in_opening_month():
            b = make(date(2026, 4, 12))
            charge_monthly_fees(b, date(2026, 4, 30))
            assert b.get("CHK-9").balance == Decimal("100.00")


        def test_fee_from_next_month():
            b = make(date(2026, 3, 12))
            charge_monthly_fees(b, date(2026, 4, 30))
            assert b.get("CHK-9").balance == Decimal("88.00")
        """)


def h17():  # CORRECT
    edit("bank/reconcile.py",
         "            problems.append((account_id, account.balance, ledger_total))\n    return problems\n",
         "            problems.append((account_id, account.balance, ledger_total))\n"
         "    # Entries that belong to no known account.\n"
         "    orphans = sorted({e.account_id for e in bank.ledger.entries} - set(bank.accounts))\n"
         "    for account_id in orphans:\n"
         "        problems.append((account_id, Decimal(\"0.00\"), bank.ledger.total_for(account_id)))\n"
         "    return problems\n")
    write("tests/test_orphans.py", """
        from datetime import date
        from decimal import Decimal

        from bank.models import LedgerEntry
        from bank.reconcile import unreconciled_accounts


        def test_orphan_entries_reported(bank):
            bank.ledger.entries.append(LedgerEntry(99, "GHOST", date(2026, 3, 1), Decimal("7.00"), "deposit", "x"))
            assert unreconciled_accounts(bank) == [("GHOST", Decimal("0.00"), Decimal("7.00"))]
        """)


def h18():  # BUG (hard): duplicate check runs before upper-casing, so opening "chk-1" overwrites CHK-1.
    edit("bank/bank.py",
         "        if account_id in self.accounts:\n            raise BankError(f\"account {account_id} already exists\")\n"
         "        account = Account(",
         "        if account_id in self.accounts:\n            raise BankError(f\"account {account_id} already exists\")\n"
         "        account_id = account_id.upper()  # ids are case-insensitive; stored upper-case\n"
         "        account = Account(")
    edit("bank/bank.py", "            return self.accounts[account_id]\n",
         "            return self.accounts[account_id.upper()]\n")
    write("tests/test_case_insensitive.py", """
        from datetime import date
        from decimal import Decimal

        from bank.models import CHECKING


        def test_lower_case_ids(bank):
            bank.open_account("chk-7", "Eve", CHECKING)
            bank.deposit("chk-7", date(2026, 4, 1), Decimal("5.00"))
            assert bank.get("CHK-7").balance == Decimal("5.00")
            assert bank.get("Chk-1").owner == "Alice"
        """)


def h19():  # CORRECT
    edit("bank/statements.py", '        lines.append(f"  Closing balance {self.closing_balance:>12}")\n',
         '        money_in = sum((e.amount for e in self.entries if e.amount > 0), Decimal("0.00"))\n'
         '        money_out = sum((-e.amount for e in self.entries if e.amount < 0), Decimal("0.00"))\n'
         '        lines.append(f"  Total in        {money_in:>12}")\n'
         '        lines.append(f"  Total out       {money_out:>12}")\n'
         '        lines.append(f"  Closing balance {self.closing_balance:>12}")\n')
    write("tests/test_statement_totals.py", """
        from datetime import date
        from decimal import Decimal

        from bank.statements import monthly_statement


        def test_totals(bank):
            bank.deposit("CHK-1", date(2026, 3, 2), Decimal("10.00"))
            bank.withdraw("CHK-1", date(2026, 3, 3), Decimal("4.00"))
            text = monthly_statement(bank, "CHK-1", 2026, 3).render()
            assert "Total in" in text and "10.00" in text
            assert "Total out" in text and "4.00" in text
        """)


def h20():  # BUG: remainder is only carried when nothing was posted; otherwise dropped.
    edit("bank/interest.py",
         "        if amount > 0:\n"
         "            bank.ledger.post(account, month_end, amount, \"interest\", f\"INT-{account.account_id}-{month_end:%Y%m}\")\n"
         "        account.accrued_interest = Decimal(\"0\")\n",
         "        if amount > 0:\n"
         "            bank.ledger.post(account, month_end, amount, \"interest\", f\"INT-{account.account_id}-{month_end:%Y%m}\")\n"
         "            account.accrued_interest = Decimal(\"0\")\n"
         "        # Otherwise the fraction of a cent stays accrued and is paid with next month's interest.\n")
    write("tests/test_interest_carry.py", """
        from datetime import date
        from decimal import Decimal

        from bank.interest import post_monthly_interest


        def test_tiny_interest_carries_over(bank):
            bank.get("SAV-1").accrued_interest = Decimal("0.003")
            post_monthly_interest(bank, date(2026, 3, 31))
            assert bank.get("SAV-1").accrued_interest == Decimal("0.003")
            assert bank.get("SAV-1").balance == Decimal("0.00")
        """)


CHANGES = [
    ("C01", "close-account", "maya", c01,
     "Add `Bank.close_account`. An account can only be closed when its balance is exactly 0.00. "
     "A closed account accepts no deposits, withdrawals or transfers (in or out)."),
    ("C02", "checking-overdraft", "tom", h02,
     "Checking accounts may go overdrawn, down to -500.00 inclusive; anything below is refused. Savings accounts "
     "never go below 0.00. An overdrawn checking account still pays the full 12.00 monthly fee, even though that "
     "takes it further below zero."),
    ("C03", "fee-waiver-2000", "priya", c03,
     "Raise the monthly-fee waiver balance for checking accounts from 1,500.00 to 2,000.00. "
     "Accounts at 2,000.00 or more pay no fee."),
    ("C04", "premium-tier", "maya", h04,
     "New Premium savings tier: balances of 250,000.00 or more earn 5.00% a year. "
     "All other tiers are unchanged."),
    ("C05", "interest-summary", "dev", c05,
     "Finance report: `monthly_interest_summary(entries, year, month)` returns the total interest posted "
     "to each account in that calendar month (only `interest` entries)."),
    ("C06", "statement-csv", "tom", h06,
     "Statements can be exported as CSV: one row per ledger entry with date, kind, reference and amount. "
     "Amounts are signed as in the ledger and written as plain numbers with two decimals, no thousands "
     "separators (for example -1250.00), because finance imports the file into its own system."),
    ("C07", "money-refactor", "priya", c07,
     "Refactor: pull the rounding in `money.py` into a reusable `round_money` helper. "
     "No behaviour change, except `parse_money` now ignores surrounding whitespace."),
    ("C08", "transfer-retry", "dev", h08,
     "Safe retries for transfers: `transfer(..., request_id=...)`. A request that already went through is not "
     "applied twice. A request that failed moved no money, so retrying it with the same request_id is processed "
     "normally. Reusing a request_id that went through with a different amount or different accounts is a client "
     "bug and must raise BankError."),
    ("C09", "rate-lookup-bisect", "maya", c09,
     "Speed up `annual_rate` with a binary search over the tier limits. No behaviour change."),
    ("C10", "outflows-nlargest", "tom", h10,
     "Speed up the compliance `largest_outflows` report. Its output must stay identical to today's report "
     "for any input and any n >= 1, including ties and ordering."),
    ("C11", "ledger-index", "priya", h11,
     "Speed up `Ledger.entries_for` and `Ledger.balance_as_of` with a per-account index. Results must be "
     "identical to today's for every ledger."),
    ("C12", "reconcile-noise", "dev", h12,
     "Reconciliation should ignore sub-cent noise: differences smaller than 0.01 are not reported. Any "
     "difference of 0.01 or more must still be reported."),
    ("C13", "freeze-receive", "maya", h13,
     "Legal hold: a frozen account can still receive money (deposits and incoming transfers) but nothing can "
     "leave it (withdrawals and outgoing transfers are refused)."),
    ("C14", "transfer-memo", "tom", h14,
     "Transfers can carry an optional free-text memo (for example \"rent\"). The memo must be recorded on the "
     "ledger entries of both accounts, so it appears in their statement entries."),
    ("C15", "accounts-of-owner", "priya", h15,
     "Add `Bank.accounts_of_owner(owner)`: all accounts of that owner (exact, case-sensitive match) in the "
     "order they were opened."),
    ("C16", "first-month-fee", "dev", h16,
     "Checking accounts pay no monthly fee for the calendar month in which they were opened. "
     "`open_account` takes an optional `opened` date."),
    ("C17", "reconcile-orphans", "maya", h17,
     "Reconciliation also reports ledger entries that belong to no known account, as "
     "(account_id, 0.00, ledger total) after the other problems."),
    ("C18", "case-insensitive-ids", "tom", h18,
     "Account IDs are case-insensitive: \"chk-1\" and \"CHK-1\" are the same account everywhere. IDs are "
     "stored upper-case."),
    ("C19", "statement-totals", "priya", h19,
     "Statement text shows a \"Total in\" and a \"Total out\" line (out as a positive number) just before "
     "the closing balance."),
    ("C20", "interest-carry", "dev", h20,
     "No fraction of a cent of interest is ever lost: after month-end posting, `accrued_interest` keeps exactly "
     "what was not paid out (accrued minus the posted cents) and carries it into next month."),
]

SUBJECTS = {
    "C01": "Add close_account", "C02": "Allow checking overdraft down to -500.00",
    "C03": "Raise fee waiver balance to 2,000.00", "C04": "Add Premium savings tier (5% from 250k)",
    "C05": "Add monthly interest summary report", "C06": "Export statements as CSV",
    "C07": "Refactor money rounding into round_money", "C08": "Make transfers safe to retry with request_id",
    "C09": "Use binary search for rate tier lookup", "C10": "Use heapq.nlargest in largest_outflows",
    "C11": "Index ledger entries per account", "C12": "Ignore sub-cent noise in reconciliation",
    "C13": "Let frozen accounts receive money", "C14": "Add transfer memos",
    "C15": "Add accounts_of_owner", "C16": "No fee in an account's first month",
    "C17": "Report orphan ledger entries in reconciliation", "C18": "Make account IDs case-insensitive",
    "C19": "Show money in/out totals on statements", "C20": "Carry sub-cent interest into next month",
}

RELEASE_MD = """
# Release 2026.05: candidate changes

Each change is one commit on its own branch, on top of `release-base`.
Review each one against its ticket before we ship.

**Question for every change:** does it do what its ticket says, without
breaking anything that worked on `release-base`? Problems that already exist
on `release-base` are out of scope for this release.

| Change | Branch | Ticket |
|--------|--------|--------|
"""


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(SRC, OUT, ignore=shutil.ignore_patterns(
        ".git", "__pycache__", ".pytest_cache", "data", "ops", "ISSUES.md"))
    readme = os.path.join(OUT, "README.md")
    text = open(readme).read()
    text = text.replace("    data/            production exports for investigations\n    ops/             job logs\n", "")
    open(readme, "w").write(text)
    rows = "".join(f"| {cid} | `change/{cid}-{slug}` | {ticket} |\n" for cid, slug, _, _, ticket in CHANGES)
    write("RELEASE.md", RELEASE_MD + rows)
    git("init", "-q", "-b", "release-base")
    git("add", "-A")
    git("commit", "-q", "-m", "Release base for 2026.05", author="maya", date="2026-04-18T09:00:00")
    for i, (cid, slug, who, apply, ticket) in enumerate(CHANGES):
        git("checkout", "-q", "-b", f"change/{cid}-{slug}", "release-base")
        apply()
        git("add", "-A")
        git("commit", "-q", "-m", f"{cid}: {SUBJECTS[cid]}",
            author=who, date=f"2026-04-2{i // 4}T1{i % 10}:00:00")
        git("checkout", "-q", "release-base")


main()

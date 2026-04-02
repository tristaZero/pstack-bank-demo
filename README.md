# bank-v2

Core banking backend: accounts, ledger, tiered savings interest, monthly
fees, a nightly end-of-day scheduler, statements and reconciliation.

    bank/
      bank.py        accounts, deposits, withdrawals, transfers
      ledger.py      append-only ledger, idempotent posting
      rates.py       savings rate sheet (tiers)
      interest.py    daily accrual and month-end posting
      fees.py        monthly checking fees
      scheduler.py   nightly end-of-day job
      statements.py  monthly statements
      reconcile.py   ledger vs. balance checks
      reports.py     compliance reports
    data/            production exports for investigations
    ops/             job logs

Run the tests:

    python3 -m pytest -q
